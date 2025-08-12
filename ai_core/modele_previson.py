import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from datetime import timedelta
import joblib  # Pour sauvegarder et charger le modèle
from django.utils import timezone
from inventory.models import MouvementStock


def preparer_donnees_pour_ia(produit_id, jours_historique=365):
    """
    Prépare les données de ventes passées sous forme de série temporelle pour l'IA.
    """
    end_date = timezone.now()
    start_date = end_date - timedelta(days=jours_historique)

    # Récupérer les données de ventes
    mouvements = MouvementStock.objects.filter(
        produit_id=produit_id,
        type_mouvement='SORTIE',
        date_mouvement__range=(start_date, end_date)
    ).order_by('date_mouvement')

    # Créer un DataFrame Pandas pour la manipulation
    df = pd.DataFrame(list(mouvements.values('date_mouvement', 'quantite')))

    # Agrégation par jour pour avoir une série temporelle
    df['date'] = df['date_mouvement'].dt.date
    df_daily = df.groupby('date')['quantite'].agg(lambda x: abs(x.sum())).reset_index()
    df_daily.columns = ['ds', 'y']

    # Création de nouvelles colonnes (features) pour l'apprentissage
    df_daily['day_of_week'] = df_daily['ds'].apply(lambda x: x.weekday())
    df_daily['month'] = df_daily['ds'].apply(lambda x: x.month)
    df_daily['day_of_month'] = df_daily['ds'].apply(lambda x: x.day)

    return df_daily


def entrainer_modele(produit_id, jours_historique=365):
    """
    Entraîne un modèle de Random Forest pour un produit donné.
    """
    df = preparer_donnees_pour_ia(produit_id, jours_historique)

    if df.shape[0] < 30:  # Nécessite au moins un mois de données pour être pertinent
        return None, "Données insuffisantes pour l'entraînement du modèle."

    X = df[['day_of_week', 'month', 'day_of_month']]
    y = df['y']

    # Création et entraînement du modèle
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(X, y)

    # Sauvegarde du modèle entraîné pour une utilisation ultérieure
    model_filename = f'ia/models/modele_produit_{produit_id}.pkl'
    joblib.dump(model, model_filename)

    return model, "Modèle entraîné avec succès."


def predire_demande_ia(produit_id, jours_futur=30):
    """
    Utilise le modèle entraîné pour prédire la demande future.
    """
    model_filename = f'ia/models/modele_produit_{produit_id}.pkl'

    # Charger le modèle s'il existe
    try:
        model = joblib.load(model_filename)
    except FileNotFoundError:
        return None, "Modèle non trouvé. Veuillez d'abord l'entraîner."

    # Préparer les données futures pour la prédiction
    start_date_futur = timezone.now().date() + timedelta(days=1)
    dates_futur = [start_date_futur + timedelta(days=i) for i in range(jours_futur)]

    df_futur = pd.DataFrame(dates_futur, columns=['ds'])
    df_futur['day_of_week'] = df_futur['ds'].apply(lambda x: x.weekday())
    df_futur['month'] = df_futur['ds'].apply(lambda x: x.month)
    df_futur['day_of_month'] = df_futur['ds'].apply(lambda x: x.day)

    X_futur = df_futur[['day_of_week', 'month', 'day_of_month']]

    # Faire la prédiction
    predictions = model.predict(X_futur)
    quantite_estimee = int(predictions.sum())

    return quantite_estimee, "Prédiction réussie."