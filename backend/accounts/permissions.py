from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import UserProfile
from .rbac import is_admin, is_investigator, is_viewer, can_access_case, can_modify_case


class HasTraceVaultRole(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class AdminOnly(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and is_admin(request.user))


class CaseScopedPermission(BasePermission):
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        if is_admin(request.user):
            return True
        if is_investigator(request.user):
            return view.action in {"create", "update", "partial_update"}
        return False

    def has_object_permission(self, request, view, obj):
        case = getattr(obj, "case", obj)
        if is_admin(request.user):
            return True
        if request.method in SAFE_METHODS:
            return can_access_case(request.user, case)
        return can_modify_case(request.user, case)


class EvidencePermission(CaseScopedPermission):
    def has_permission(self, request, view):
        if getattr(view, "action", None) == "backfill_hash":
            return bool(request.user and request.user.is_authenticated) and (
                is_admin(request.user) or is_investigator(request.user)
            )
        if getattr(view, "action", None) in {"download", "verify"}:
            return bool(request.user and request.user.is_authenticated) and (
                is_admin(request.user) or is_investigator(request.user)
            )
        return super().has_permission(request, view)

    def has_object_permission(self, request, view, obj):
        if getattr(view, "action", None) == "backfill_hash":
            if not (is_admin(request.user) or is_investigator(request.user)):
                return False
        if getattr(view, "action", None) in {"download", "verify"}:
            if not (is_admin(request.user) or is_investigator(request.user)):
                return False
        return super().has_object_permission(request, view, obj)
