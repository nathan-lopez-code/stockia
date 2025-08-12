# customer_fournisseur/views.py
from django.db.models import Sum, Avg
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages

from ai_core.models import SuggestionReapprovisionnement
from inventory.models import Produit
from reapprovisionnement.models import LigneCommande, CommandeFournisseur, Approvisionnement
from .models import Fournisseur
from .forms import FournisseurForm


def fournisseur_list(request):
    """
    Affiche la liste de tous les fournisseurs.
    """
    fournisseurs = Fournisseur.objects.all()
    context = {'fournisseurs': fournisseurs}
    return render(request, 'fournisseur_list.html', context)


def fournisseur_detail(request, pk):
    """
    Affiche les détails d'un fournisseur, les produits qu'il a déjà livrés,
    les commandes en cours, et les suggestions de réapprovisionnement de l'IA.
    """
    fournisseur = get_object_or_404(Fournisseur, pk=pk)

    # 1. Récupère les produits livrés par ce fournisseur en se basant sur les approvisionnements
    produits_livres_ids = Approvisionnement.objects.filter(
        ligne_commande__commande__fournisseur=fournisseur
    ).values_list('ligne_commande__produit', flat=True).distinct()

    produits_fournis = []
    if produits_livres_ids:
        for produit_id in produits_livres_ids:
            produit = Produit.objects.get(pk=produit_id)

            approvisionnements = Approvisionnement.objects.filter(
                ligne_commande__commande__fournisseur=fournisseur,
                ligne_commande__produit=produit
            )
            quantite_totale_livree = approvisionnements.aggregate(total=Sum('quantite_recue'))['total']

            prix_unitaire_moyen = LigneCommande.objects.filter(
                commande__fournisseur=fournisseur,
                produit=produit
            ).aggregate(avg=Avg('prix_unitaire_achat'))['avg']

            if quantite_totale_livree is not None and prix_unitaire_moyen is not None:
                produits_fournis.append({
                    'produit': produit,
                    'quantite_totale_livree': quantite_totale_livree,
                    'prix_unitaire_moyen': prix_unitaire_moyen
                })

    # 2. Récupère les commandes en cours (non livrées et non annulées)
    commandes_en_cours = CommandeFournisseur.objects.filter(
        fournisseur=fournisseur
    ).exclude(
        statut__in=['DELIVERED', 'CANCELLED']
    ).order_by('-date_commande').prefetch_related('lignes__produit')

    # 3. Récupère les suggestions de réapprovisionnement de l'IA pour ce fournisseur
    suggestions_ia = SuggestionReapprovisionnement.objects.filter(
        fournisseur_suggere=fournisseur,
        produit__in=produits_livres_ids
    ).order_by('-date_suggestion').select_related('produit')

    context = {
        'fournisseur': fournisseur,
        'produits_fournis': produits_fournis,
        'commandes_en_cours': commandes_en_cours,
        'suggestions_ia': suggestions_ia,
    }
    return render(request, 'fournisseur_detail.html', context)


def fournisseur_create(request):
    """
    Gère la création d'un nouveau fournisseur.
    """
    if request.method == 'POST':
        form = FournisseurForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Le fournisseur a été ajouté avec succès !")
            return redirect('customer_fournisseur:fournisseur_list')
    else:
        form = FournisseurForm()

    context = {'form': form, 'page_title': 'Créer un fournisseur'}
    return render(request, 'fournisseur_form.html', context)


def fournisseur_update(request, pk):
    """
    Gère la modification d'un fournisseur existant.
    """
    fournisseur = get_object_or_404(Fournisseur, pk=pk)
    if request.method == 'POST':
        form = FournisseurForm(request.POST, request.FILES, instance=fournisseur)
        if form.is_valid():
            form.save()
            messages.success(request, "Le fournisseur a été mis à jour avec succès !")
            return redirect('customer_fournisseur:fournisseur_detail', pk=fournisseur.pk)
    else:
        form = FournisseurForm(instance=fournisseur)

    context = {'form': form, 'page_title': 'Modifier le fournisseur'}
    return render(request, 'fournisseur_form.html', context)