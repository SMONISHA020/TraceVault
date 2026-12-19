from accounts.models import UserProfile


def get_role(user):
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser or user.is_staff:
        return UserProfile.ROLE_ADMIN
    profile = getattr(user, "tracevault_profile", None)
    return profile.role if profile else UserProfile.ROLE_VIEWER


def is_admin(user):
    return get_role(user) == UserProfile.ROLE_ADMIN


def is_investigator(user):
    return get_role(user) == UserProfile.ROLE_INVESTIGATOR


def is_viewer(user):
    return get_role(user) == UserProfile.ROLE_VIEWER


def assigned_case_ids(user):
    if is_admin(user):
        return None
    if not user or not user.is_authenticated:
        return []
    from cases.models import Case
    return Case.objects.filter(
        investigator_users=user
    ).values_list("pk", flat=True).union(
        Case.objects.filter(viewer_users=user).values_list("pk", flat=True)
    )


def can_access_case(user, case):
    if is_admin(user):
        return True
    if not user or not user.is_authenticated or case is None:
        return False
    if is_investigator(user):
        return case.investigator_users.filter(pk=user.pk).exists()
    if is_viewer(user):
        return (
            case.viewer_users.filter(pk=user.pk).exists()
            or case.investigator_users.filter(pk=user.pk).exists()
        )
    return False


def can_modify_case(user, case):
    if is_admin(user):
        return True
    return is_investigator(user) and case.investigator_users.filter(pk=user.pk).exists()
