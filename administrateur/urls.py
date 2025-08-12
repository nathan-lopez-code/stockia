from django.urls import path

from .views import dashboard, utilisateur_liste, ajout_utilisateur, modifier_utilisateur, settings_ia

app_name = 'administrateur'

urlpatterns = [
    path('', dashboard, name='dashboard'),
    path('utilisateurs/', utilisateur_liste, name='utilisateur_liste'),
    path('ajout_utilisateur/', ajout_utilisateur, name='ajout_utilisateur'),
    path('modifier/<int:pk>/utilisateur', modifier_utilisateur, name='modifier_utilisateur'),
    path('settings-ia/', settings_ia, name='settings_ia'),
]