from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    # URL pour afficher le formulaire de génération de rapport et lister les rapports existants
    path('generate/', views.generate_report, name='generate_report'),

    # URL pour afficher un rapport PDF spécifique
    path('detail/<int:pk>/', views.rapport_detail, name='rapport_detail'),
]