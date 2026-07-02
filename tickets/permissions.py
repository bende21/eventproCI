from rest_framework import permissions

class IsOrganizerOfCategoryOrReadOnly(permissions.BasePermission):
    """
    Seuls l'organisateur de l'événement lié et l'administrateur
    peuvent créer, modifier ou supprimer des catégories de billets.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and (request.user.is_organizer_role() or request.user.is_admin_role())

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and (obj.event.organizer == request.user or request.user.is_admin_role())
