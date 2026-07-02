from rest_framework import permissions

class IsOrganizerOrReadOnly(permissions.BasePermission):
    """
    Permet aux organisateurs et admins de créer/modifier/supprimer,
    et aux autres utilisateurs (participants) de consulter.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and (request.user.is_organizer_role() or request.user.is_admin_role())

    def has_object_permission(self, request, view, obj):
        # Lecture seule
        if request.method in permissions.SAFE_METHODS:
            # Seul l'organisateur de l'événement (ou l'admin) peut voir ses brouillons
            if obj.status == 'brouillon':
                return request.user.is_authenticated and (obj.organizer == request.user or request.user.is_admin_role())
            return True
        # Écriture/Modification/Suppression : seulement l'organisateur ou l'admin
        return request.user.is_authenticated and (obj.organizer == request.user or request.user.is_admin_role())
