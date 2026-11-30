from rest_framework import permissions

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
        profile = getattr(request.user, 'manufacturer_profile', None)
        if profile is not None and getattr(profile, 'is_deleted', False):
            return False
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
        profile = getattr(request.user, 'manufacturer_profile', None)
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
