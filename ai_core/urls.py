from django.urls import path

from ai_core.views import chatbot_api, previsions_demande, lancer_previsions_demande, alertes_rupture, resoudre_alerte, \
    suggestions_reapprovisionnement, lancer_suggestions

app_name = 'ai_core'

urlpatterns = [
    path('API/chatbot/', chatbot_api, name='chatbot'),
    path('previsions/', previsions_demande, name='previsions_demande'),
    path('previsions/lancer/', lancer_previsions_demande, name='lancer_previsions_demande'),
    path('alertes/', alertes_rupture, name='alertes_rupture'),
    path('alertes/resoudre/<int:alerte_id>/', resoudre_alerte, name='resoudre_alerte'),
    path('suggestions/', suggestions_reapprovisionnement, name='suggestions_reapprovisionnement'),
    path('suggestions/lancer/', lancer_suggestions, name='lancer_suggestions'),

]