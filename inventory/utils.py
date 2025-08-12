from django.db.models import Sum, F, ExpressionWrapper, DecimalField
from datetime import date, timedelta
from .models import ArticleStock, Produit, Vente, MouvementStock


def get_total_products_count():
    """
    Calcule le nombre total de produits uniques en stock.
    Un produit est considéré "en stock" s'il a une quantité > 0.
    """
    # Compte le nombre de produits uniques qui ont au moins un article en stock
    return ArticleStock.objects.filter(quantite__gt=0).values('produit').distinct().count()


def get_total_stock_value():
    """
    Calcule la valeur monétaire totale de tout le stock actuel.
    """
    # Utilise l'agrégation de Django pour calculer la somme de (quantité * prix du produit)
    # C'est une méthode plus performante que de boucler en Python.
    total_value = ArticleStock.objects.annotate(
        item_value=ExpressionWrapper(F('quantite') * F('produit__prix'), output_field=DecimalField())
    ).aggregate(total_value=Sum('item_value'))

    return total_value['total_value'] if total_value['total_value'] else 0


def get_total_produits_en_stock():
    """
    Calcule la quantité totale d'unités de produits en stock.
    Retourne un entier.
    """
    total_stock = ArticleStock.objects.aggregate(total=Sum('quantite'))['total']

    # Si aucun article n'est en stock, la somme sera None. On la remplace par 0.
    return total_stock if total_stock is not None else 0

def get_total_number_mouvements():
    number = MouvementStock.objects.aggregate(total=Sum('quantite'))['total']

    return number if number else 0


def get_total_sorties():

    total_stock = MouvementStock.objects.filter(type_mouvement="SORTIE").aggregate(total=Sum('quantite'))['total']
    return total_stock if total_stock is not None else 0

def get_total_entree_nombre():
    total_stock = MouvementStock.objects.filter(type_mouvement="ENTREE").aggregate(total=Sum('quantite'))['total']
    return total_stock if total_stock is not None else 0


def get_stock_turnover_rate(period_days=30):
    """
    Calcule le taux de rotation des stocks sur une période donnée en utilisant
    les sorties de stock enregistrées dans le modèle MouvementStock.

    Formule : (Coût des marchandises vendues) / (Valeur moyenne du stock)

    Args:
        period_days (int): La période en jours pour le calcul (par défaut, 30 jours).
    """
    end_date = date.today()
    start_date = end_date - timedelta(days=period_days)

    # 1. Calcul du Coût des Marchandises Vendues (COGS) sur la période
    # COGS = prix d'achat du produit * quantité sortie
    cogs_data = MouvementStock.objects.filter(
        type_mouvement='SORTIE',
        date_mouvement__range=(start_date, end_date)
    ).annotate(
        cost=F('quantite') * F('produit__prix')  # prix d'achat à adapter si un champ existe
    ).aggregate(
        total_cogs=Sum('cost')
    )

    # La quantité est enregistrée en valeur négative, donc le total est aussi négatif.
    # On prend la valeur absolue.
    total_cogs = abs(cogs_data['total_cogs'] if cogs_data['total_cogs'] else 0)

    # 2. Calcul de la valeur moyenne du stock (simplifié)
    # Pour l'instant, on utilise la valeur totale actuelle du stock.
    average_stock_value = get_total_stock_value()

    if average_stock_value == 0:
        return 0  # Évite la division par zéro

    # 3. Calcul du taux de rotation
    return total_cogs / average_stock_value