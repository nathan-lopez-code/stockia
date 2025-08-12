from django.db import models
from django.utils import timezone
from inventory.models import Produit
from django.conf import settings

class PredictionDemande(models.Model):
    """
    Modèle pour stocker les prévisions de la demande générées par l'IA.
    """
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, verbose_name="Produit")
    date_prediction = models.DateTimeField(default=timezone.now, verbose_name="Date de prédiction")
    periode_prediction = models.CharField(max_length=50, verbose_name="Période de prédiction")
    quantite_estimee = models.IntegerField(verbose_name="Quantité estimée")
    raisonnement_ia = models.CharField(max_length=10000, default="Aucun")

    class Meta:
        verbose_name = "Prédiction de la demande"
        verbose_name_plural = "Prédictions de la demande"
        ordering = ['-date_prediction']

    def __str__(self):
        return f"Prévision pour {self.produit.nom} ({self.quantite_estimee} unités) - {self.periode_prediction}"


class SuggestionReapprovisionnement(models.Model):
    """
    Modèle pour stocker les suggestions de réapprovisionnement de l'IA,
    incluant désormais une recommandation de fournisseur.
    """
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, verbose_name="Produit")
    date_suggestion = models.DateTimeField(default=timezone.now, verbose_name="Date de suggestion")
    quantite_suggeree = models.IntegerField(verbose_name="Quantité suggérée")

    # Nouveau champ pour le fournisseur recommandé
    fournisseur_suggere = models.ForeignKey(
        'customers_suppliers.Fournisseur',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Fournisseur suggéré"
    )

    # Nouveaux champs pour justifier la suggestion du fournisseur
    prix_moyen_compare = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Prix moyen chez ce fournisseur (€)"
    )
    delai_livraison_moyen = models.IntegerField(
        null=True,
        blank=True,
        verbose_name="Délai de livraison moyen (jours)"
    )
    raison = models.TextField(blank=True, verbose_name="Raison de la suggestion")

    statut_suggerer = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'En attente'),
            ('ACCEPTED', 'Acceptée'),
            ('REJECTED', 'Rejetée'),
            ('PROCESSED', 'Traitée'),
        ],
        default='PENDING',
        verbose_name="Statut de la suggestion"
    )
    suggerer_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
                                     verbose_name="Suggérée par")

    class Meta:
        verbose_name = "Suggestion de réapprovisionnement"
        verbose_name_plural = "Suggestions de réapprovisionnement"
        ordering = ['-date_suggestion']

    def __str__(self):
        return f"Suggestion pour {self.produit.nom} ({self.quantite_suggeree} unités)"




class AlerteRuptureStock(models.Model):
    """
    Modèle pour stocker les alertes de risque de rupture de stock générées par l'IA.
    """
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE, verbose_name="Produit")
    date_alerte = models.DateTimeField(default=timezone.now, verbose_name="Date de l'alerte")
    risque_rupture = models.BooleanField(default=False, verbose_name="Risque de rupture imminent")
    score_confiance = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Score de confiance (%)"
    )
    raison = models.TextField(blank=True, verbose_name="Raison de l'alerte")
    statut = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'En attente'),
            ('RESOLVED', 'Résolue'),
        ],
        default='PENDING',
        verbose_name="Statut de l'alerte"
    )

    class Meta:
        verbose_name = "Alerte de rupture de stock"
        verbose_name_plural = "Alertes de rupture de stock"
        ordering = ['-date_alerte']

    def __str__(self):
        return f"Alerte de rupture pour {self.produit.nom} ({self.score_confiance}% de confiance)"