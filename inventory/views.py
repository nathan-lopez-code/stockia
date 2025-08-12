from datetime import date, datetime
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.forms import formset_factory
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
import json
from django.views.decorators.http import require_POST
from django.contrib import messages

from ai_core.models import AlerteRuptureStock
from ai_core.services import alerte_rupture_stock_ia
from customers_suppliers.models import Fournisseur
from reapprovisionnement.models import LigneCommande, CommandeFournisseur
from .forms import ProduitForm, CategorieForm, EmplacementForm, ArticleStockForm, SortieStockForm, EntreeStockForm, \
    ProduitFormEdit
from .models import Categorie, Emplacement, ArticleStock, Produit, MouvementStock
from .utils import get_total_stock_value, get_stock_turnover_rate, get_total_products_count, \
    get_total_produits_en_stock, get_total_number_mouvements, get_total_entree_nombre, get_total_sorties


@login_required(login_url='users:login_user')
def dashboard_gestionaire(request):

    total_historique = get_total_stock_value() + get_total_number_mouvements()
    pourcentage_sortie = 0
    pourcentage_entree = 0
    pourcentage_stock_encours = 0

    if get_total_sorties() > 0 and total_historique > 0 :
        pourcentage_sortie = get_total_sorties() * -100 / total_historique
    if get_total_entree_nombre() > 0 and total_historique > 0 :
        pourcentage_entree = total_historique * 100 / total_historique

    if get_total_produits_en_stock() > 0 and total_historique > 0 :
        pourcentage_stock_encours = total_historique * 100 / total_historique

    produits = Produit.objects.all()
    for produit in produits:
        # L'alerte ne retourne pas un objet mais une chaîne de caractères.
        # Vous devrez donc stocker le résultat de l'exécution.
        alerte_rupture_stock_ia(produit.pk)

    # Récupération des alertes qui ont été créées
    alertes_stock_ia = AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5]

    mouvement = {
        'entree_nombre': get_total_entree_nombre(),
        'sortie_nombre': get_total_sorties() * -1,
        'mouvement_query_5': MouvementStock.objects.all().order_by('-date_mouvement')[:5]
    }

    context = {
        'total_stock': get_total_stock_value(),
        'alertes_stock': alertes_stock_ia,
        'stock_turnover_rate': get_stock_turnover_rate(),
        'total_products_count': get_total_products_count(),
        'today_date': date.today(),
        'total_stock_nomber': get_total_produits_en_stock(),
        'stock_historique_total': total_historique,
        'pourcentage_sortie': pourcentage_sortie,
        'pourcentage_entree': pourcentage_entree,
        'pourcentage_stock_encours': pourcentage_stock_encours,
        'mouvement': mouvement,
        'fournisseurs' : Fournisseur.objects.all()[:10],
        'commandes': LigneCommande.objects.filter(commande__statut='PENDING')[:5]
    }

    return render(request, 'base.html', context)


@login_required(login_url='users:login_user')
def liste_produit(request):

    context = {
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],
        'list_article': ArticleStock.objects.all(),
    }

    return render(request, 'liste_produit.html', context)


@login_required(login_url='users:login_user')
def create_produit(request):
    produit_form = ProduitForm()
    categorie_form = CategorieForm()

    if request.method == 'POST':
        produit_form = ProduitForm(request.POST, request.FILES)
        creer_nouvelle_categorie = 'creer_nouvelle_categorie' in request.POST

        if creer_nouvelle_categorie:
            categorie_form = CategorieForm(request.POST)

        categorie_valide = True
        if creer_nouvelle_categorie:
            if not categorie_form.is_valid():
                categorie_valide = False

        if produit_form.is_valid() and categorie_valide:
            try:
                with transaction.atomic():
                    # Création de la catégorie si demandée
                    if creer_nouvelle_categorie:
                        categorie = categorie_form.save()
                    else:
                        categorie_id = request.POST.get('categorie_existante')
                        categorie = Categorie.objects.get(pk=categorie_id) if categorie_id else None

                    produit = produit_form.save(commit=False)
                    produit.categorie = categorie
                    produit.save()

                    action = request.POST.get('action')
                    if action == 'add_and_continue':
                        messages.success(request, "Produit ajouté avec succès. Vous pouvez en ajouter un autre.")
                        return redirect('inventory:create_produit')
                    elif action == 'add_and_stock':
                        messages.success(request, "Produit ajouté avec succès. Redirection vers la mise en stock.")
                        # Assurez-vous que cette URL existe dans votre urls.py
                        return redirect('inventory:entree_stock')

                    messages.success(request, "Produit ajouté avec succès.")
                    return redirect('inventory:produit_list')
            except Exception as e:
                messages.error(request, f"Une erreur est survenue lors de l'enregistrement du produit : {e}")
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")

    context = {
        'produit_form': produit_form,
        'categorie_form': categorie_form,
        'categories_existantes': Categorie.objects.all(),
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    }
    return render(request, 'creer_produit.html', context)


@csrf_exempt
def update_stock_full(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            article_id = data.get('article_id')
            new_quantite = data.get('new_quantite')

            # Validation de la nouvelle quantité
            if new_quantite is None or new_quantite < 0:
                return JsonResponse({'success': False, 'error': "La quantité doit être un nombre positif."}, status=400)

            article = ArticleStock.objects.get(pk=article_id)

            article.quantite = new_quantite
            article.save()

            return JsonResponse({'success': True, 'new_quantite': article.quantite})
        except ArticleStock.DoesNotExist:
            return JsonResponse({'success': False, 'error': 'Article non trouvé.'}, status=404)
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)}, status=400)

    return JsonResponse({'success': False, 'error': 'Méthode non autorisée.'}, status=405)


SortieStockFormSet = formset_factory(SortieStockForm, extra=1, can_delete=True)

# inventory/views.py
@login_required(login_url='users:login_user')
def sortie_stock(request):
    """
    Vue pour enregistrer une sortie de stock de plusieurs produits en une seule fois.
    """
    if request.method == 'POST':
        formset = SortieStockFormSet(request.POST)

        if formset.is_valid():
            try:
                with transaction.atomic():
                    for form in formset:
                        if form.cleaned_data and not form.cleaned_data.get('DELETE'):
                            produit = form.cleaned_data['produit']
                            quantite_sortie = form.cleaned_data['quantite']
                            emplacement = form.cleaned_data['emplacement']
                            motif = form.cleaned_data['motif']

                            # Vérification du stock disponible
                            try:
                                article_stock = ArticleStock.objects.select_for_update().get(
                                    produit=produit,
                                    emplacement=emplacement
                                )
                                if article_stock.quantite < quantite_sortie:
                                    messages.error(request, f"Quantité insuffisante pour le produit '{produit.nom}' à l'emplacement '{emplacement.nom}'. Stock disponible : {article_stock.quantite}")
                                    return redirect('inventory:sortie_stock')
                            except ArticleStock.DoesNotExist:
                                messages.error(request, f"Le produit '{produit.nom}' n'existe pas dans cet emplacement. Impossible d'enregistrer la sortie.")
                                return redirect('inventory:sortie_stock')

                            # Mise à jour du stock physique
                            article_stock.quantite -= quantite_sortie
                            article_stock.save()

                            # Création du MouvementStock
                            MouvementStock.objects.create(
                                produit=produit,
                                emplacement=emplacement,
                                quantite=-quantite_sortie, # La quantité est négative pour une sortie
                                type_mouvement='SORTIE',
                                motif=motif
                            )

                            # --- APPEL DE LA FONCTION D'ALERTE ---
                            # On appelle la fonction d'alerte après la mise à jour du stock
                            resultat_alerte = alerte_rupture_stock_ia(produit.pk)
                            messages.info(request, resultat_alerte)
                            # -------------------------------------

                messages.success(request, "Sortie de stock enregistrée avec succès.")
                return redirect('inventory:mouvement_stock_history')

            except Exception as e:
                messages.error(request, f"Une erreur est survenue lors de l'enregistrement, veuillez réessayer. Détails : {e}")
                return redirect('inventory:sortie_stock')
        else:
            messages.error(request, "Veuillez corriger les erreurs dans le formulaire.")
            formset = SortieStockFormSet(request.POST) # Ré-initialiser le formset pour garder les erreurs
            context = {
                'formset': formset,
                'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

            }
            return render(request, 'sortie_stock.html', context)

    else:
        formset = SortieStockFormSet()

    context = {
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],
        'formset': formset,
    }
    return render(request, 'sortie_stock.html', context)


def get_product_stock(request, produit_id):
    """
    Retourne le stock total et le stock par emplacement d'un produit au format JSON.
    """
    data = {}
    try:
        produit = Produit.objects.get(pk=produit_id)
        articles_stock = ArticleStock.objects.filter(produit=produit).select_related('emplacement')

        stock_par_emplacement = [
            {'emplacement': a.emplacement.nom, 'quantite': a.quantite}
            for a in articles_stock
        ]

        total_stock = sum(item['quantite'] for item in stock_par_emplacement)

        data = {
            'success': True,
            'total_stock': total_stock,
            'stock_par_emplacement': stock_par_emplacement
        }
    except Produit.DoesNotExist:
        data = {'success': False, 'error': 'Produit non trouvé.'}

    return JsonResponse(data)


def mouvement_stock_history(request):
    """
    Affiche l'historique de tous les mouvements de stock avec des options de filtrage.
    """
    mouvements = MouvementStock.objects.all().order_by('-date_mouvement')

    # Récupérer les produits et emplacements pour le formulaire de filtre
    produits = Produit.objects.all().order_by('nom')
    emplacements = Emplacement.objects.all().order_by('nom')

    # Logique de filtrage
    produit_filter = request.GET.get('produit')
    emplacement_filter = request.GET.get('emplacement')
    type_mouvement_filter = request.GET.get('type_mouvement')

    if produit_filter:
        mouvements = mouvements.filter(produit__id=produit_filter)
    if emplacement_filter:
        mouvements = mouvements.filter(emplacement__id=emplacement_filter)
    if type_mouvement_filter:
        mouvements = mouvements.filter(type_mouvement=type_mouvement_filter)

    context = {
        'mouvements': mouvements,
        'produits': produits,
        'emplacements': emplacements,
        'selected_produit': produit_filter,
        'selected_emplacement': emplacement_filter,
        'selected_type_mouvement': type_mouvement_filter,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    }

    return render(request, 'mouvement_stock_history.html', context)


EntreeStockFormSet = formset_factory(EntreeStockForm, extra=1, can_delete=True)

@login_required(login_url='users:login_user')
def entree_stock(request):
    """
    Vue pour enregistrer une entrée en stock de plusieurs produits en une seule fois.
    """
    produit_ajax_form = ProduitForm()

    if request.method == 'POST':
        formset = EntreeStockFormSet(request.POST)

        if formset.is_valid():
            try:
                with transaction.atomic():
                    for form in formset:
                        if form.cleaned_data and not form.cleaned_data.get('DELETE'):
                            produit = form.cleaned_data['produit']
                            quantite_entree = form.cleaned_data['quantite']
                            emplacement = form.cleaned_data['emplacement']
                            motif = form.cleaned_data['motif']

                            # Mise à jour ou création de l'ArticleStock
                            article_stock, created = ArticleStock.objects.get_or_create(
                                produit=produit,
                                emplacement=emplacement,
                                defaults={'quantite': 0}
                            )
                            article_stock.quantite += quantite_entree
                            article_stock.save()

                            # Création du MouvementStock
                            MouvementStock.objects.create(
                                produit=produit,
                                emplacement=emplacement,
                                quantite=quantite_entree,
                                type_mouvement='ENTREE',
                                motif=motif
                            )

                return redirect('inventory:mouvement_stock_history')

            except Exception as e:
                context = {
                    'error': e,
                    'formset': formset,
                    'produit_ajax_form': produit_ajax_form,
                }
                return render(request, 'entree_stock.html', context)
        else:
            context = {
                'error': formset.errors,
                'formset': formset,
                'produit_ajax_form': produit_ajax_form,
                'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

            }
            return render(request, 'entree_stock.html', context)
    else:
        formset = EntreeStockFormSet()

    context = {
        'formset': formset,
        'produit_ajax_form': produit_ajax_form,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    }
    return render(request, 'entree_stock.html', context)


def produit_detail(request, pk):
    """
    Vue pour afficher les détails d'un produit, y compris son stock,
    son historique de mouvement et ses commandes fournisseurs.
    """
    produit = get_object_or_404(Produit, pk=pk)

    # Récupérer les articles en stock pour ce produit
    articles_en_stock = ArticleStock.objects.filter(produit=produit)

    # Récupérer l'historique des mouvements de stock
    historique_mouvements = MouvementStock.objects.filter(produit=produit).order_by('-date_mouvement')

    # Récupérer l'historique des commandes fournisseurs
    historique_commandes = LigneCommande.objects.filter(produit=produit).order_by('-commande__date_commande')

    context = {
        'produit': produit,
        'articles_en_stock': articles_en_stock,
        'historique_mouvements': historique_mouvements,
        'historique_commandes': historique_commandes,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    }

    return render(request, 'produit_detail.html', context)




@login_required(login_url='users:login_user')
def update_produit(request, pk):
    """
    Vue pour modifier les informations d'un produit existant.
    """
    produit = get_object_or_404(Produit, pk=pk)

    if request.method == 'POST':
        # On passe l'instance du produit et les données de la requête au formulaire
        produit_form = ProduitFormEdit(request.POST, request.FILES, instance=produit)

        if produit_form.is_valid():
            produit_form.save()
            return redirect('inventory:produit_detail', pk=produit.pk)
        else:
            context = {
                'produit_form': produit_form,
                'produit': produit,
                'error' : "erreur dans le formulaire, veillez recommencer",
                'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

            }

            return render(request, 'update_produit.html', context)
    else:
        produit_form = ProduitFormEdit(instance=produit)

    context = {
        'produit_form': produit_form,
        'produit': produit,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    }

    return render(request, 'update_produit.html', context)


@require_POST
def create_product_ajax(request):
    """
    Vue pour créer un produit via une requête AJAX.
    Renvoie une réponse JSON.
    """
    form = ProduitForm(request.POST, request.FILES)
    if form.is_valid():
        try:
            produit = form.save()
            return JsonResponse({
                'success': True,
                'id': produit.pk,
                'nom': produit.nom,
            })
        except Exception as e:
            return JsonResponse({'success': False, 'errors': str(e)}, status=500)
    else:
        # Renvoie les erreurs du formulaire en JSON
        return JsonResponse({'success': False, 'errors': form.errors}, status=400)