from django.db import models
from django.utils import timezone
from inventory.models import Produit
from customers_suppliers.models import Client, Fournisseur


class Commande(models.Model):
    STATUT_CHOIX = [
        ('en_attente', 'En attente'),
        ('traitee', 'Traitée'),
        ('expediee', 'Expédiée'),
        ('livree', 'Livrée'),
        ('annulee', 'Annulée'),
    ]

    type_commande = models.CharField(max_length=10, choices=[('vente', 'Vente'), ('achat', 'Achat')])
    client = models.ForeignKey(Client, on_delete=models.SET_NULL, null=True, blank=True)
    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.SET_NULL, null=True, blank=True)
    date_commande = models.DateTimeField(default=timezone.now)
    statut = models.CharField(max_length=20, choices=STATUT_CHOIX, default='en_attente')
    montant_total = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    def __str__(self):
        return f"Commande #{self.id} ({self.type_commande}) - {self.statut}"


class ArticleCommande(models.Model):
    commande = models.ForeignKey(Commande, on_delete=models.CASCADE, related_name='articles')
    produit = models.ForeignKey(Produit, on_delete=models.SET_NULL, null=True)
    quantite = models.PositiveIntegerField()
    prix_au_moment_de_la_commande = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.produit.nom} x {self.quantite}"