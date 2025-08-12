from django.contrib.auth.decorators import login_required
from django.db.models import Max
from django.http import JsonResponse, HttpResponseRedirect, HttpResponse
from django.shortcuts import redirect, render, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
import json
from django.contrib import messages

from inventory.models import Produit
from .models import PredictionDemande, AlerteRuptureStock, SuggestionReapprovisionnement
from .nlp_service import analyser_et_repondre
from .services import lancer_previsions_pour_tous_produits_ia, lancer_suggestions_pour_tous_produits_ia


@csrf_exempt
def chatbot_api(request):
    """
    API endpoint pour le chatbot.
    """
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            message_utilisateur = data.get('message', '')
            reponse = analyser_et_repondre(message_utilisateur)
            return JsonResponse({'reponse': reponse})
        except json.JSONDecodeError:
            return JsonResponse({'error': 'JSON invalide.'}, status=400)
    return JsonResponse({'error': 'Méthode non autorisée. Utilisez POST.'}, status=405)


@login_required(login_url='users:login_user')
def previsions_demande(request):
    """
    Affiche la liste des dernières prévisions de la demande par produit.
    """
    derniers_ids_par_produit = PredictionDemande.objects.values('produit_id').annotate(
        max_id=Max('id')
    ).values_list('max_id', flat=True)

    derniers_previsions = PredictionDemande.objects.filter(
        id__in=derniers_ids_par_produit
    ).order_by('-date_prediction').select_related('produit')

    context = {
        'previsions': derniers_previsions,
        'produits': Produit.objects.all(),
    }
    return render(request, 'previsions_demande.html', context)


@login_required(login_url='users:login_user')
def lancer_previsions_demande(request):
    """
    Déclenche le processus de prévision de l'IA pour tous les produits.
    """
    if request.method == 'POST':
        resultat = lancer_previsions_pour_tous_produits_ia()

        if resultat['echecs'] > 0:
            messages.error(request, f"Processus de prévision terminé avec {resultat['echecs']} échecs. 😥")
        else:
            messages.success(request, f"Processus de prévision terminé avec {resultat['reussites']} réussites. ✅")


    return redirect('ai_core:previsions_demande')


@login_required(login_url='users:login_user')
def alertes_rupture(request):
    """
    Affiche la liste des alertes de rupture de stock en attente.
    """
    alertes_en_attente = AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')
    context = {
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],
        'alertes': alertes_en_attente}
    return render(request, 'alertes_rupture.html', context)


@login_required(login_url='users:login_user')
def resoudre_alerte(request, alerte_id):
    """
    Marque une alerte de rupture de stock comme résolue.
    """
    if request.method == 'POST':
        alerte = get_object_or_404(AlerteRuptureStock, pk=alerte_id)
        alerte.statut = 'RESOLVED'
        alerte.save()
        messages.success(request, f"Alerte pour le produit '{alerte.produit.nom}' a été résolue. 👍")
    return redirect('ai_core:alertes_rupture')


@login_required(login_url='users:login_user')
def suggestions_reapprovisionnement(request):
    """
    Affiche la liste des suggestions de réapprovisionnement.
    """
    suggestions = SuggestionReapprovisionnement.objects.all().order_by('-date_suggestion', 'produit__nom')
    context = {
        'suggestions': suggestions,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    }
    return render(request, 'suggestions_reapprovisionnement.html', context)


@login_required(login_url='users:login_user')
def lancer_suggestions(request):
    """
    Vue d'action qui déclenche la fonction de suggestion de l'IA.
    """
    if request.method == 'POST':
        resultat = lancer_suggestions_pour_tous_produits_ia()

        if resultat['echecs'] > 0:
            messages.error(request, f"Processus de suggestion terminé avec {resultat['echecs']} échecs. 😥")
        else:
            messages.success(request,
                             f"Processus de suggestion terminé avec {resultat['suggestions_creees']} suggestions générées. ✅")


    return redirect('ai_core:suggestions_reapprovisionnement')