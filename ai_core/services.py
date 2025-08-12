import pandas as pd
from django.db.models import Sum, F, Avg, ExpressionWrapper, DurationField, Max
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta
from .models import PredictionDemande, SuggestionReapprovisionnement, AlerteRuptureStock
from inventory.models import Produit, MouvementStock, ArticleStock
from customers_suppliers.models import Fournisseur
from reapprovisionnement.models import CommandeFournisseur, LigneCommande
from administrateur.models import SettingsStockIA
from sklearn.ensemble import RandomForestRegressor
import joblib
import os
from django.conf import settings

# --- Configuration et Préparation du Dossier des Modèles ---
MODEL_FOLDER_PATH = os.path.join(settings.BASE_DIR, 'ai_core', 'ai_models_folder')
os.makedirs(MODEL_FOLDER_PATH, exist_ok=True)


# --- Fonction utilitaire pour récupérer les paramètres ---
def get_ia_settings():
    """
    Récupère la seule instance des paramètres de l'IA.
    Crée une instance par défaut si elle n'existe pas.
    """
    settings, created = SettingsStockIA.objects.get_or_create()
    return settings


# --- Fonctions pour le Modèle d'IA : Entraînement et Prédiction ---

def preparer_donnees_pour_ia(produit_id, jours_historique):
    """
    Prépare les données historiques de ventes pour l'entraînement du modèle IA.
    """
    end_date = timezone.now()
    start_date = end_date - timedelta(days=jours_historique)

    mouvements = MouvementStock.objects.filter(
        produit_id=produit_id,
        type_mouvement='SORTIE',
        date_mouvement__range=(start_date, end_date)
    ).order_by('date_mouvement')

    df = pd.DataFrame(list(mouvements.values('date_mouvement', 'quantite')))

    if df.empty:
        return None

    df['date'] = df['date_mouvement'].dt.date
    df_daily = df.groupby('date')['quantite'].agg(lambda x: abs(x.sum())).reset_index()
    df_daily.columns = ['ds', 'y']

    df_daily['day_of_week'] = df_daily['ds'].apply(lambda x: x.weekday())
    df_daily['month'] = df_daily['ds'].apply(lambda x: x.month)
    df_daily['day_of_month'] = df_daily['ds'].apply(lambda x: x.day)

    return df_daily


def entrainer_modele(produit_id):
    """
    Entraîne un modèle RandomForestRegressor sur les données historiques.
    """
    settings = get_ia_settings()
    df = preparer_donnees_pour_ia(produit_id, settings.jours_historique)

    if df is None or df.shape[0] < 2:
        return None, "Données insuffisantes pour l'entraînement du modèle (moins de 2 jours d'historique)."

    X = df[['day_of_week', 'month', 'day_of_month']]
    y = df['y']

    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)

    model_filename = os.path.join(MODEL_FOLDER_PATH, f'modele_produit_{produit_id}.pkl')
    joblib.dump(model, model_filename)

    return model, "Modèle entraîné avec succès."


def predire_demande_ia(produit_id):
    """
    Charge un modèle d'IA entraîné et prédit la demande future pour un produit.
    """
    settings = get_ia_settings()
    model_filename = os.path.join(MODEL_FOLDER_PATH, f'modele_produit_{produit_id}.pkl')

    try:
        model = joblib.load(model_filename)
    except FileNotFoundError:
        return None, "Modèle non trouvé. Veuillez d'abord l'entraîner."

    start_date_futur = timezone.now().date() + timedelta(days=1)
    dates_futur = [start_date_futur + timedelta(days=i) for i in range(settings.jours_futur)]
    df_futur = pd.DataFrame(dates_futur, columns=['ds'])

    df_futur['day_of_week'] = df_futur['ds'].apply(lambda x: x.weekday())
    df_futur['month'] = df_futur['ds'].apply(lambda x: x.month)
    df_futur['day_of_month'] = df_futur['ds'].apply(lambda x: x.day)
    X_futur = df_futur[['day_of_week', 'month', 'day_of_month']]

    predictions = model.predict(X_futur)
    quantite_estimee = int(predictions.sum())

    return quantite_estimee, "Prédiction réussie."


def prevision_demande_ia(produit_id):
    """
    Fonction principale pour la prévision de la demande d'un produit.
    """
    settings = get_ia_settings()
    try:
        produit = Produit.objects.get(pk=produit_id)
    except Produit.DoesNotExist:
        return None, f"Erreur: Le produit avec l'ID {produit_id} n'existe pas."

    model, message_entrainement = entrainer_modele(produit_id)
    if model is None:
        return None, f"Échec de l'entraînement pour {produit.nom}: {message_entrainement}"

    quantite_estimee, message_pred = predire_demande_ia(produit_id)
    if quantite_estimee is None:
        return None, f"Échec de la prédiction pour {produit.nom}: {message_pred}"

    raisonnement = (
        f"Prédiction basée sur l'analyse IA de l'historique de ventes de {settings.jours_historique} jours. "
        "Le modèle a identifié des tendances saisonnières et des variations par jour pour estimer la demande."
    )

    prediction_creee = PredictionDemande.objects.create(
        produit=produit,
        periode_prediction=f"{settings.jours_futur} jours",
        quantite_estimee=quantite_estimee,
        raisonnement_ia=raisonnement
    )

    return prediction_creee, f"Prévision IA générée pour le produit {produit.nom}."


def alerte_rupture_stock_ia(produit_id):
    """
    Génère ou met à jour une alerte de rupture de stock en évaluant le stock actuel
    et les prévisions de la demande de l'IA.
    """
    settings = get_ia_settings()

    try:
        produit = Produit.objects.get(pk=produit_id)
    except Produit.DoesNotExist:
        return f"Erreur: Le produit avec l'ID {produit_id} n'existe pas."

    # 1. Vérification du stock actuel et des seuils d'alerte
    stock_actuel = ArticleStock.objects.filter(produit=produit).aggregate(total=Coalesce(Sum('quantite'), 0))['total']

    risque_rupture_imminent = False
    raison_alerte = []

    # Vérification initiale basée sur le stock actuel
    if stock_actuel <= 0:
        risque_rupture_imminent = True
        raison_alerte.append("Le stock est déjà épuisé.")
    elif stock_actuel < settings.seuil_quantite_risque:
        risque_rupture_imminent = True
        raison_alerte.append(
            f"Le stock actuel ({stock_actuel}) est inférieur au seuil d'alerte de {settings.seuil_quantite_risque} unités.")

    # 2. Vérification des prévisions de la demande et du risque basé sur la consommation
    derniere_prevision = PredictionDemande.objects.filter(produit=produit).order_by('-date_prediction').first()
    date_limite_prevision = timezone.now() - timedelta(days=settings.periode_prevision_validite)

    if not derniere_prevision or derniere_prevision.date_prediction < date_limite_prevision:
        print(f"Aucune prévision récente trouvée pour {produit.nom}. Lancement de la prévision...")
        prevision_creee, message_prevision = prevision_demande_ia(produit.pk)
        if prevision_creee is None:
            # L'alerte est déjà déclenchée par le stock bas, pas de raison de retourner ici
            if not risque_rupture_imminent:
                return f"Échec de la génération de prévision pour l'alerte de {produit.nom}: {message_prevision}"
        derniere_prevision = prevision_creee

    # Évaluation du risque basé sur le nombre de jours restants
    if derniere_prevision:
        prevision_quantite = derniere_prevision.quantite_estimee
        jours_prevus = settings.jours_futur
        if jours_prevus > 0 and prevision_quantite > 0 and stock_actuel > 0:
            moyenne_journaliere_prevue = prevision_quantite / jours_prevus
            if moyenne_journaliere_prevue > 0:
                jours_restants_estimes = stock_actuel / moyenne_journaliere_prevue
                if jours_restants_estimes < settings.seuil_jours_restants_risque:
                    risque_rupture_imminent = True
                    raison_alerte.append(
                        f"Basé sur la demande prévue, le stock ne durera que {jours_restants_estimes:.2f} jours.")

    # 3. Création ou mise à jour de l'alerte si le risque est avéré
    alerte_existante = AlerteRuptureStock.objects.filter(produit=produit, statut='PENDING').first()

    if risque_rupture_imminent:
        raison_alerte_texte = " ".join(raison_alerte)
        score_confiance = settings.confiance_ia_rupture if "Basé sur la demande prévue" in raison_alerte_texte else 100.00

        if alerte_existante:
            # Mettre à jour l'alerte existante
            alerte_existante.raison = raison_alerte_texte
            alerte_existante.score_confiance = score_confiance
            alerte_existante.date_alerte = timezone.now()
            alerte_existante.save()
            return f"Alerte de rupture de stock mise à jour pour {produit.nom}."
        else:
            # Créer une nouvelle alerte
            AlerteRuptureStock.objects.create(
                produit=produit,
                risque_rupture=True,
                score_confiance=score_confiance,
                raison=raison_alerte_texte,
                statut='PENDING'
            )
            return f"Alerte de rupture de stock générée pour {produit.nom}."

    # Si le risque n'est plus imminent, on clôture les anciennes alertes
    if alerte_existante:
        alerte_existante.statut = 'RESOLVED'
        alerte_existante.save()
        return f"Alerte de rupture de stock résolue pour {produit.nom}."

    return f"Aucun risque de rupture de stock détecté pour {produit.nom}."


def suggerer_reapprovisionnement_ia(produit_id):
    """
    Génère des suggestions de réapprovisionnement pour un produit.
    Si aucune prévision récente n'existe, en génère une avant de continuer.
    Si aucun fournisseur n'est trouvé, génère quand même une suggestion sans fournisseur.
    """
    settings = get_ia_settings()
    try:
        produit = Produit.objects.get(pk=produit_id)
    except Produit.DoesNotExist:
        return f"Erreur: Le produit avec l'ID {produit_id} n'existe pas."

    derniere_prevision = PredictionDemande.objects.filter(produit=produit).order_by('-date_prediction').first()
    date_limite_prevision = timezone.now() - timedelta(days=settings.jours_futur)

    if not derniere_prevision or derniere_prevision.date_prediction < date_limite_prevision:
        print(f"Aucune prévision récente trouvée pour {produit.nom}. Lancement de la prévision...")
        prevision_creee, message_prevision = prevision_demande_ia(produit.pk)
        if prevision_creee is None:
            return f"Échec de la génération de prévision pour {produit.nom}: {message_prevision}"
        prevision = prevision_creee
    else:
        prevision = derniere_prevision

    stock_actuel = ArticleStock.objects.filter(produit=produit).aggregate(total=Coalesce(Sum('quantite'), 0))['total']
    stock_securite = settings.stock_securite

    if stock_actuel >= prevision.quantite_estimee + stock_securite:
        return f"Le stock actuel de {produit.nom} est suffisant. Aucune suggestion nécessaire."

    quantite_suggeree = (prevision.quantite_estimee + stock_securite) - stock_actuel

    fournisseurs_potentiels = LigneCommande.objects.filter(produit=produit).values('commande__fournisseur').distinct()

    if not fournisseurs_potentiels:
        # Logique pour générer une suggestion même sans fournisseur
        raison_suggestion = (
            f"Aucun fournisseur historique trouvé pour le produit {produit.nom}. "
            f"Veuillez ajouter un fournisseur manuellement. "
            f"Quantité suggérée : {quantite_suggeree} unités."
        )
        SuggestionReapprovisionnement.objects.create(
            produit=produit, quantite_suggeree=quantite_suggeree, raison=raison_suggestion,
            fournisseur_suggere=None, prix_moyen_compare=0.00, delai_livraison_moyen=0
        )
        return f"Suggestion de réapprovisionnement générée pour le produit {produit.nom} (quantité : {quantite_suggeree}), mais sans fournisseur suggéré."

    suggestions_creees = []
    for fournisseur_data in fournisseurs_potentiels:
        fournisseur = Fournisseur.objects.get(pk=fournisseur_data['commande__fournisseur'])

        prix_moyen = LigneCommande.objects.filter(produit=produit, commande__fournisseur=fournisseur).aggregate(
            avg_prix=Avg('prix_unitaire_achat')
        )['avg_prix']

        commandes_recues = CommandeFournisseur.objects.filter(
            fournisseur=fournisseur,
            statut='DELIVERED',
            date_livraison_reelle__isnull=False,
            lignes__produit=produit
        ).annotate(
            delai=ExpressionWrapper(F('date_livraison_reelle') - F('date_commande'), output_field=DurationField())
        )

        delai_moyen_timedelta = commandes_recues.aggregate(avg_delai=Avg('delai'))['avg_delai']
        delai_moyen_jours = delai_moyen_timedelta.days if delai_moyen_timedelta else 0

        if prix_moyen and delai_moyen_jours is not None:
            raison_suggestion = (
                f"Suggestion pour le fournisseur {fournisseur.nom} : "
                f"prix moyen ({prix_moyen:.2f}€), délai de livraison moyen ({delai_moyen_jours} jours)."
            )

            SuggestionReapprovisionnement.objects.create(
                produit=produit, quantite_suggeree=quantite_suggeree, fournisseur_suggere=fournisseur,
                prix_moyen_compare=prix_moyen, delai_livraison_moyen=delai_moyen_jours, raison=raison_suggestion
            )
            suggestions_creees.append(fournisseur.nom)

    if suggestions_creees:
        message = f"Suggestions de réapprovisionnement générées pour le produit {produit.nom} pour les fournisseurs : {', '.join(suggestions_creees)}."
        return message
    else:
        return f"Aucun fournisseur adéquat n'a été trouvé pour le produit {produit.nom} ou les métriques sont manquantes."


def lancer_previsions_pour_tous_produits_ia():
    """
    Lance le processus de prévision de la demande pour tous les produits existants.
    """
    produits = Produit.objects.all()
    resultats = {'reussites': 0, 'echecs': 0, 'messages': []}

    if not produits.exists():
        resultats['messages'].append("Aucun produit trouvé pour lancer les prévisions.")
        return resultats

    for produit in produits:
        try:
            prediction_creee, message = prevision_demande_ia(produit.pk)
            if prediction_creee is not None:
                resultats['reussites'] += 1
            else:
                resultats['echecs'] += 1
            resultats['messages'].append(message)
        except Exception as e:
            resultats['echecs'] += 1
            resultats['messages'].append(f"Erreur inattendue pour le produit {produit.nom}: {e}")

    return resultats


def lancer_suggestions_pour_tous_produits_ia():
    """
    Déclenche le processus de génération de suggestions de réapprovisionnement pour tous les produits.
    La fonction de suggestion se charge de générer une prévision si nécessaire.
    """
    produits = Produit.objects.all()
    resultats = {'suggestions_creees': 0, 'echecs': 0, 'messages': []}

    if not produits.exists():
        resultats['messages'].append("Aucun produit trouvé pour lancer les suggestions.")
        return resultats

    for produit in produits:
        try:
            message = suggerer_reapprovisionnement_ia(produit.pk)
            if "Suggestion de réapprovisionnement générée" in message:
                resultats['suggestions_creees'] += 1
            else:
                resultats['messages'].append(message)
        except Exception as e:
            resultats['echecs'] += 1
            resultats['messages'].append(f"Erreur inattendue lors de la suggestion pour le produit {produit.nom}: {e}")

    return resultats