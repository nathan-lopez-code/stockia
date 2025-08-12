# reapprovisionnement/models.py

from django.db import models
from inventory.models import Produit, Emplacement
from django.utils import timezone
from customers_suppliers.models import Fournisseur


class CommandeFournisseur(models.Model):
    """
    Modèle de la commande passée à un fournisseur.
    """
    # Clé étrangère vers le fournisseur
    fournisseur = models.ForeignKey(Fournisseur, on_delete=models.SET_NULL, null=True)

    # Date et heure de la commande
    date_commande = models.DateTimeField(auto_now_add=True)

    # Statut de la commande (ex: En cours, Expédiée, Livrée)
    statut = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'En attente'),
            ('SHIPPED', 'Expédiée'),
            ('DELIVERED', 'Livrée'),
            ('CANCELLED', 'Annulée')
        ],
        default='PENDING'
    )

    # Date de réception de la commande
    date_livraison_prevue = models.DateField(blank=True, null=True)
    date_livraison_reelle = models.DateTimeField(blank=True, null=True)

    # Remarques supplémentaires sur la commande
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Commande de {self.fournisseur.nom} le {self.date_commande.strftime('%Y-%m-%d')}"


class LigneCommande(models.Model):
    """
    Modèle pour un article individuel dans une commande fournisseur.
    """
    # Clé étrangère vers la commande fournisseur
    commande = models.ForeignKey(CommandeFournisseur, on_delete=models.CASCADE, related_name='lignes')

    # Clé étrangère vers le produit de l'inventaire
    produit = models.ForeignKey(Produit, on_delete=models.CASCADE)

    # Quantité commandée
    quantite_commandee = models.PositiveIntegerField(default=1)

    # Prix unitaire à l'achat
    prix_unitaire_achat = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.quantite_commandee} x {self.produit.nom} pour la commande #{self.commande.id}"


class Approvisionnement(models.Model):
    """
    Modèle pour enregistrer la réception effective des articles en stock.
    """
    # Clé étrangère vers la ligne de commande associée
    ligne_commande = models.ForeignKey(LigneCommande, on_delete=models.CASCADE, related_name='approvisionnements')

    # L'emplacement où le stock est ajouté
    emplacement = models.ForeignKey(Emplacement, on_delete=models.SET_NULL, null=True)

    # Quantité reçue (peut être inférieure à la quantité commandée)
    quantite_recue = models.PositiveIntegerField()

    # Date de réception
    date_reception = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"Réception de {self.quantite_recue} unités de {self.ligne_commande.produit.nom}"