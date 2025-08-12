from django.contrib import admin
from .models import SettingsStockIA

class SettingsStockIAAdmin(admin.ModelAdmin):
    """
    Admin personnalisé pour le modèle SettingsStockIA.
    """
    def has_add_permission(self, request, obj=None):
        """
        N'autorise pas la création si une instance existe déjà.
        """
        if SettingsStockIA.objects.exists():
            return False
        return super().has_add_permission(request)

# Enregistrer le modèle avec l'admin personnalisé
admin.site.register(SettingsStockIA, SettingsStockIAAdmin)