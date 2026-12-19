import json

from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from audit.services import audit_event
from .permissions import AdminOnly
from .models import UserProfile
from django.contrib.auth.models import User
from .rbac import get_role


@require_GET
@ensure_csrf_cookie
def csrf(request):
    return JsonResponse({"detail": "CSRF cookie set"})


@require_POST
@csrf_protect
def login_view(request):
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"detail": "Invalid JSON."}, status=400)
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))
    user = authenticate(request, username=username, password=password)
    if user is None:
        audit_event(request, "login_failure", "failure", "Login attempt failed.")
        return JsonResponse(
            {"detail": "Invalid username or password."},
            status=status.HTTP_401_UNAUTHORIZED,
        )
    if not user.is_active:
        return JsonResponse(
            {"detail": "This account is inactive."},
            status=status.HTTP_403_FORBIDDEN,
        )
    login(request, user)
    audit_event(request, "login_success", "success", "Login successful.")
    return JsonResponse(
        {
            "detail": "Login successful.",
            "user": {"id": user.id, "username": user.username, "role": get_role(user), "is_superuser": user.is_superuser},
        },
    )


@require_POST
@csrf_protect
def logout_view(request):
    if request.user.is_authenticated:
        audit_event(request, "logout", "success", "Logout successful.")
        logout(request)
    return JsonResponse({"detail": "Logout successful."})


@require_GET
def me(request):
    if not request.user.is_authenticated:
        return JsonResponse({"detail": "Authentication credentials were not provided."}, status=401)
    user = request.user
    return JsonResponse({"id": user.id, "username": user.username, "role": get_role(user), "is_superuser": user.is_superuser})


@api_view(["GET", "POST"])
def users(request):
    if not AdminOnly().has_permission(request, None):
        return Response({"detail": "Admin permission required."}, status=403)
    if request.method == "GET":
        data = []
        for user in User.objects.all().order_by("username"):
            profile, _ = UserProfile.objects.get_or_create(user=user)
            data.append({
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "is_active": user.is_active,
                "role": get_role(user),
            })
        return Response(data)
    username = str(request.data.get("username", "")).strip()
    password = str(request.data.get("password", "")).strip()
    role = str(request.data.get("role", UserProfile.ROLE_VIEWER)).strip()
    if not username or not password:
        return Response({"detail": "Username and password are required."}, status=400)
    if role not in {choice[0] for choice in UserProfile.ROLE_CHOICES}:
        return Response({"detail": "Invalid role."}, status=400)
    if role == UserProfile.ROLE_ADMIN and not request.user.is_superuser:
        return Response({"detail": "Only superusers may create an Admin account."}, status=403)
    if User.objects.filter(username=username).exists():
        return Response({"detail": "Username already exists."}, status=400)
    user = User.objects.create_user(
        username=username,
        password=password,
        email=str(request.data.get("email", "")).strip(),
        is_active=bool(request.data.get("is_active", True)),
    )
    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.role = role
    profile.save(update_fields=["role"])
    audit_event(request, "user_created", "success", f"User {user.username} created.", details={"role": role})
    return Response({"id": user.id, "username": user.username, "role": role}, status=201)


@api_view(["PATCH"])
def user_detail(request, user_id):
    if not AdminOnly().has_permission(request, None):
        return Response({"detail": "Admin permission required."}, status=403)
    try:
        user = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return Response({"detail": "User not found."}, status=404)
    if user.pk == request.user.pk:
        if "is_active" in request.data and not bool(request.data["is_active"]):
            return Response({"detail": "You cannot deactivate your own account."}, status=400)
        if "role" in request.data and str(request.data["role"]) != get_role(user):
            return Response({"detail": "You cannot change your own role."}, status=400)
    if "is_active" in request.data:
        user.is_active = bool(request.data["is_active"])
    if "email" in request.data:
        user.email = str(request.data["email"])
    password = request.data.get("password")
    if password:
        user.set_password(str(password))
    user.save()
    if "role" in request.data:
        role = str(request.data["role"])
        if role not in {choice[0] for choice in UserProfile.ROLE_CHOICES}:
            return Response({"detail": "Invalid role."}, status=400)
        if role == UserProfile.ROLE_ADMIN and not request.user.is_superuser:
            return Response({"detail": "Only superusers may assign Admin."}, status=403)
        profile, _ = UserProfile.objects.get_or_create(user=user)
        profile.role = role
        profile.save(update_fields=["role"])
    audit_event(request, "user_updated", "success", f"User {user.username} updated.", details={"role": request.data.get("role")})
    return Response({
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "is_active": user.is_active,
        "role": get_role(user),
    })
