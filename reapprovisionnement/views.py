from django.contrib.auth.decorators import login_required
from django.forms import formset_factory
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.db import transaction
from django.utils import timezone
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from ai_core.models import AlerteRuptureStock
from inventory.forms import ProduitForm
from .forms import CommandeFournisseurForm, LigneCommandeFormSet, LigneCommandeForm
from customers_suppliers.forms import FournisseurForm
from .models import CommandeFournisseur, LigneCommande, Approvisionnement
from inventory.models import ArticleStock, Emplacement, MouvementStock
from .forms import CommandeFournisseurForm, LigneCommandeFormSet


@login_required(login_url='users:login_user')
def commande_list(request):
    commandes = CommandeFournisseur.objects.all().order_by('-date_commande')
    context = {
        'commandes': commandes,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    }
    return render(request, 'commande_list.html', context)


@csrf_exempt
def create_fournisseur_ajax(request):
    if request.method == 'POST':
        form = FournisseurForm(request.POST, request.FILES)
        if form.is_valid():
            fournisseur = form.save()
            return JsonResponse({'success': True, 'id': fournisseur.pk, 'nom': fournisseur.nom})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})


@csrf_exempt
def create_product_ajax(request):
    if request.method == 'POST':
        form = ProduitForm(request.POST, request.FILES)
        if form.is_valid():
            produit = form.save()
            return JsonResponse({'success': True, 'id': produit.pk, 'nom': produit.nom})
        else:
            return JsonResponse({'success': False, 'errors': form.errors})
    return JsonResponse({'success': False, 'error': 'Méthode non autorisée'})


@login_required(login_url='users:login_user')
def create_commande_fournisseur(request):
    commande_form = CommandeFournisseurForm()
    ligne_formset = LigneCommandeFormSet()
    fournisseur_ajax_form = FournisseurForm()
    produit_ajax_form = ProduitForm()  # Nouveau formulaire pour le produit

    if request.method == 'POST':
        commande_form = CommandeFournisseurForm(request.POST)
        ligne_formset = LigneCommandeFormSet(request.POST)

        if commande_form.is_valid() and ligne_formset.is_valid():
            try:
                with transaction.atomic():
                    commande = commande_form.save()

                    for form in ligne_formset:
                        if form.cleaned_data and not form.cleaned_data.get('DELETE'):
                            ligne = form.save(commit=False)
                            ligne.commande = commande
                            ligne.save()

                messages.success(request, 'Commande fournisseur créée avec succès.')
                return redirect('reapprovisionnement:commande_list')
            except Exception as e:
                messages.error(request, f'Une erreur est survenue lors de la création de la commande : {e}')
        else:
            messages.error(request, 'Veuillez corriger les erreurs dans le formulaire.')

    context = {
        'commande_form': commande_form,
        'ligne_formset': ligne_formset,
        'fournisseur_ajax_form': fournisseur_ajax_form,
        'produit_ajax_form': produit_ajax_form,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],
            }
    return render(request, 'create_commande.html', context)


@login_required(login_url='users:login_user')
def reception_commande(request, commande_id):
    commande = get_object_or_404(CommandeFournisseur, pk=commande_id)
    lignes = commande.lignes.all()
    emplacements_existants = Emplacement.objects.all()

    if request.method == 'POST':
        with transaction.atomic():
            for ligne in lignes:
                quantite_recue = int(request.POST.get(f'quantite_recue_{ligne.pk}', 0))
                emplacement_id = request.POST.get(f'emplacement_{ligne.pk}')

                if quantite_recue > 0 and emplacement_id:
                    # Création de l'Approvisionnement
                    Approvisionnement.objects.create(
                        ligne_commande=ligne,
                        quantite_recue=quantite_recue,
                        emplacement_id=emplacement_id
                    )

                    # Mise à jour de l'ArticleStock
                    article_stock, created = ArticleStock.objects.get_or_create(
                        produit=ligne.produit,
                        emplacement_id=emplacement_id,
                        defaults={'quantite': 0}
                    )
                    article_stock.quantite += quantite_recue
                    article_stock.save()

                    # Création du MouvementStock
                    MouvementStock.objects.create(
                        produit=ligne.produit,
                        emplacement_id=emplacement_id,
                        quantite=quantite_recue,
                        type_mouvement='ENTREE',
                        motif='Réception de commande'
                    )

            commande.statut = 'DELIVERED'
            commande.date_livraison_reelle = timezone.now()
            commande.save()

        messages.success(request, f'Commande #{commande.pk} marquée comme livrée et le stock a été mis à jour.')
        return redirect('reapprovisionnement:commande_list')

    context = {
        'commande': commande,
        'lignes': lignes,
        'emplacements_existants': emplacements_existants,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    }
    return render(request, 'reception_commande.html', context)