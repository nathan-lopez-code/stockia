# inventory/models.py
from datetime import date

from django.db import models
from django.utils import timezone # Importez ce module pour la date

from customers_suppliers.models import Client


class Categorie(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nom


class Produit(models.Model):
    image = models.ImageField(upload_to='media/product/', null=True, blank=True)
    sku = models.CharField(max_length=50, unique=True)
    nom = models.CharField(max_length=200)
    description = models.TextField(blank=True, null=True)
    prix = models.DecimalField(max_digits=10, decimal_places=2)
    categorie = models.ForeignKey(Categorie, on_delete=models.SET_NULL, blank=True, null=True)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_mise_a_jour = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.nom

    def save(self, *args, **kwargs):

        if not self.sku:

            super().save(*args, **kwargs)  # Call the "real" save() method.

            first_letters = self.nom[:2].upper() if self.nom else "XX"

            hire_year_short = str(self.date_creation.year)[-2:] if self.date_creation else str(date.today().year)[-2:]

            sequential_id = str(self.pk).zfill(3)

            self.sku = f"{first_letters}-{hire_year_short}-{sequential_id}"
            super().save(update_fields=['sku'])
        else:
            super().save(*args, **kwargs)

class Emplacement(models.Model):
    nom = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)

    def __str__(self):
        return self.nom


class ArticleStock(models.Model):
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    emplacement = models.ForeignKey(Emplacement, on_delete=models.CASCADE)
    quantite = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('produit', 'emplacement')
        verbose_name = "Article en stock"
        verbose_name_plural = "Articles en stock"

    def __str__(self):
        return f"{self.produit.nom} - {self.quantite} dans {self.emplacement.nom}"


class Vente(models.Model):
    produit = models.ForeignKey(Produit, on_delete=models.SET_NULL, null=True)
    quantite = models.PositiveIntegerField(default=1)
    prix_total = models.DecimalField(max_digits=10, decimal_places=2)
    date_vente = models.DateTimeField(default=timezone.now)
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True, related_name='client')

    def save(self, *args, **kwargs):
        # Calcule le prix_total si le produit et la quantité sont définis
        if self.produit and self.quantite:
            self.prix_total = self.quantite * self.produit.prix
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.produit.nom} - {self.quantite} unités vendues"


class MouvementStock(models.Model):
    """
    Modèle général pour enregistrer tous les mouvements de stock (entrée ou sortie).
    """
    TYPES_MOUVEMENT = [
        ('ENTREE', 'Entrée de stock'),
        ('SORTIE', 'Sortie de stock'),
    ]

    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)
    emplacement = models.ForeignKey(Emplacement, on_delete=models.CASCADE)
    quantite = models.IntegerField()
    type_mouvement = models.CharField(max_length=10, choices=TYPES_MOUVEMENT)
    motif = models.CharField(max_length=200, blank=True, null=True)
    date_mouvement = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.type_mouvement} de {self.quantite}x {self.produit.nom}"