from django.db import models
from django.core.exceptions import ValidationError

class SettingsStockIA(models.Model):
    """
    Modèle singleton pour stocker les paramètres de configuration de l'IA.
    Une seule instance de ce modèle peut être créée.
    """
    jours_historique = models.IntegerField(
        default=365,
        verbose_name="Jours d'historique pour l'IA",
        help_text="Nombre de jours de données de ventes passées utilisés pour entraîner le modèle IA."
    )
    jours_futur = models.IntegerField(
        default=30,
        verbose_name="Jours de prévision",
        help_text="Nombre de jours dans le futur pour lesquels l'IA doit prédire la demande."
    )
    stock_securite = models.IntegerField(
        default=10,
        verbose_name="Stock de sécurité",
        help_text="Quantité de produits en plus du besoin de la demande pour éviter la rupture."
    )
    seuil_quantite_risque = models.IntegerField(
        default=50,
        verbose_name="Seuil de quantité pour alerte",
        help_text="Quantité de stock en dessous de laquelle une alerte de rupture est déclenchée."
    )
    seuil_jours_restants_risque = models.IntegerField(
        default=7,
        verbose_name="Seuil de jours restants pour alerte",
        help_text="Nombre de jours estimés avant la rupture en dessous duquel une alerte est déclenchée."
    )
    confiance_ia_rupture = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=95.00,
        verbose_name="Score de confiance par défaut pour les alertes"
    )
    periode_prevision_validite = models.PositiveIntegerField(
        default=30,
        help_text="Durée en jours pendant laquelle une prévision est considérée comme valide."
    )

    def save(self, *args, **kwargs):
        """
        Assure qu'une seule instance de ce modèle existe.
        """
        if SettingsStockIA.objects.exists() and not self.pk:
            raise ValidationError("Il ne peut y avoir qu'une seule instance de SettingsStockIA.")
        return super().save(*args, **kwargs)

    def __str__(self):
        return "Paramètres de l'IA pour la gestion des stocks"

    class Meta:
        verbose_name = "Paramètres de l'IA"
        verbose_name_plural = "Paramètres de l'IA"