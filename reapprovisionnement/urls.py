from django.urls import path
from . import views

app_name = 'reapprovisionnement'

urlpatterns = [
    # Vue pour lister toutes les commandes
    path('commandes/', views.commande_list, name='commande_list'),

    # Vue pour créer une nouvelle commande fournisseur
    path('commandes/creer/', views.create_commande_fournisseur, name='create_commande'),
    # Vue pour la réception d'une commande spécifique
    path('commandes/<int:commande_id>/reception/', views.reception_commande, name='reception_commande'),
    path('ajax/create-fournisseur/', views.create_fournisseur_ajax, name='create_fournisseur_ajax'),
    path('ajax/create-product/', views.create_product_ajax, name='create_product_ajax'),
]