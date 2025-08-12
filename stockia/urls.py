
from django.contrib import admin
from django.urls import include,path
from django.conf.urls.static import static
from django.conf import settings

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('users.urls', namespace='users')),
    path('administration/', include('administrateur.urls', namespace='administrateur')),
    path('inventory/', include('inventory.urls', namespace='inventory')),
    path('personnels/', include('customers_suppliers.urls', namespace='customer_fournisseur')),
    path('ai_core/', include('ai_core.urls', namespace='ai_core')),
    path('approvisionnement/', include('reapprovisionnement.urls', namespace='reapprovisionnement')),
    path('rapports/', include('reports.urls', namespace='reports')),
] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) # configuration de fichier static pour l'hebergment
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)