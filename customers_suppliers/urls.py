from django.urls import path
from .views import  fournisseur_list, fournisseur_create, fournisseur_detail, fournisseur_update


app_name = 'customer_fournisseur'

urlpatterns = [
    # Vue pour lister tous les fournisseurs
    path('fournisseurs/', fournisseur_list, name='fournisseur_list'),

    # Vue pour créer un nouveau fournisseur
    path('fournisseurs/ajouter/', fournisseur_create, name='fournisseur_create'),

    # Vue pour afficher les détails d'un fournisseur spécifique
    path('fournisseurs/<int:pk>/', fournisseur_detail, name='fournisseur_detail'),

    # Vue pour modifier un fournisseur existant
    path('fournisseurs/<int:pk>/modifier/', fournisseur_update, name='fournisseur_update'),
]