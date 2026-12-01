from rest_framework import permissions
from django.db.models import Q


def get_active_manufacturer_profile(user):
    """
    Resolve the active (non-deleted) ManufacturerProfile for an authenticated user.
    If the user owns a profile directly, return it. Otherwise, if the user is
    authorized to sell and shares a verified email with an active ManufacturerProfile
    (e.g. duplicate user accounts with the same email), return that profile.
    """
    if not (user and user.is_authenticated):
        return None
    from .models import ManufacturerProfile
    profile = ManufacturerProfile.objects.filter(user=user, is_deleted=False).first()
    if profile:
        return profile
    email = (getattr(user, 'email', '') or '').strip()
    if email and hasattr(user, 'is_authorized_to_sell') and user.is_authorized_to_sell():
        return (
            ManufacturerProfile.objects.filter(is_deleted=False)
            .filter(Q(user__email__iexact=email) | Q(contact_email__iexact=email))
            .order_by('-status', '-id')
            .first()
        )
    return None

class IsAdminUserRole(permissions.BasePermission):
    """
    Allows access only to platform administrators.
    """
    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and (request.user.role == 'ADMIN' or request.user.is_superuser or getattr(request.user, 'is_staff', False))
        )


class IsManufacturerUser(permissions.BasePermission):
    """
    Allows access to authenticated manufacturers (or authorized admins/sellers with an active ManufacturerProfile).
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        direct_profile = getattr(request.user, 'manufacturer_profile', None)
        if direct_profile is not None and getattr(direct_profile, 'is_deleted', False):
            return False
        profile = get_active_manufacturer_profile(request.user)
        if request.user.role == 'MANUFACTURER':
            return True
        return bool(
            profile is not None
            and (getattr(request.user, 'can_sell', False) or request.user.role == 'ADMIN' or request.user.is_superuser)
        )


class IsApprovedManufacturer(permissions.BasePermission):
    """
    Allows access only to approved manufacturers.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        profile = get_active_manufacturer_profile(request.user)
        if not profile or getattr(profile, 'is_deleted', False) or profile.status != 'APPROVED':
            return False
        return bool(
            request.user.role == 'MANUFACTURER'
            or getattr(request.user, 'can_sell', False)
            or request.user.role == 'ADMIN'
            or request.user.is_superuser
        )


class IsApprovedCourierUser(permissions.BasePermission):
    """
    Allows access only to authenticated couriers whose profile is APPROVED and active.
    Platform administrators also have permission.
    """
    def has_permission(self, request, view):
        if not (request.user and request.user.is_authenticated):
            return False
        if request.user.role == 'ADMIN' or request.user.is_superuser or getattr(request.user, 'is_staff', False):
            return True
        if request.user.role != 'COURIER':
            return False
        if getattr(request.user, 'is_banned', False) or not request.user.is_active:
            return False
        profile = getattr(request.user, 'courier_profile', None)
        return bool(profile and profile.status == 'APPROVED' and profile.is_active)
