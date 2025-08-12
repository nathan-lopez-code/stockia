from django.db import models
from django.conf import settings  # Importe les paramètres de Django
from django.utils import timezone


class Rapport(models.Model):
    TYPE_RAPPORT_CHOIX = [
        ('ventes_mensuelles', 'Ventes Mensuelles'),
        ('stock_faible', 'Articles en stock faible'),
        ('produits_obsoletes', 'Produits obsolètes'),
        ('previsions_demande', 'Prévisions de demande'),
    ]

    nom = models.CharField(max_length=200)
    type_rapport = models.CharField(max_length=50, choices=TYPE_RAPPORT_CHOIX)
    date_generation = models.DateTimeField(default=timezone.now)
    fichier_pdf = models.FileField(upload_to='media/pdfs/')
    genere_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    class Meta:
        verbose_name = "Rapport"
        verbose_name_plural = "Rapports"

    def __str__(self):
        return f"{self.nom} ({self.date_generation.strftime('%Y-%m-%d')})"