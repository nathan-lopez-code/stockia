from django.urls import path
from .views import (dashboard_gestionaire, create_produit,
                    liste_produit, update_stock_full,
                    sortie_stock, mouvement_stock_history, entree_stock,
                    produit_detail, update_produit, create_product_ajax, get_product_stock
                    )

app_name = 'inventory'


urlpatterns = [
    path('dashboard/', dashboard_gestionaire, name='dashboard'),
    path('article/ajout', create_produit, name='create_produit'),
    path('article/liste', liste_produit, name='liste_produit'),
    path('update_stock/', update_stock_full, name='update_stock_full'),
    path('mouvement/sortie', sortie_stock, name='sortie_stock'),
    path('mouvement/entree', entree_stock, name='entree_stock'),
    path('mouvement/historique', mouvement_stock_history, name='mouvement_stock_history'),
    path('article/<int:pk>/detail', produit_detail, name='produit_detail'),
    path('article/<int:pk>/modifier', update_produit, name='update_produit'),
    path('ajax/create-product/', create_product_ajax, name='create_product_ajax'),
path('sortie-stock/get-stock/<int:produit_id>/', get_product_stock, name='get_product_stock'),
]