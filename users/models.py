from django.db import models
from django.contrib.auth.models import AbstractUser


class Utilisateur(AbstractUser):
    ROLE_CHOIX = (
        ('administrateur', 'Administrateur Système'),
        ('gestionnaire', 'Gestionnaire de Stock'),
    )

    role = models.CharField(max_length=50, choices=ROLE_CHOIX, default='gestionnaire', verbose_name="Rôle")
    telephone = models.CharField(max_length=15, blank=True, null=True, verbose_name="Numéro de téléphone")
    adresse = models.TextField(blank=True, null=True, verbose_name="Adresse")
    profile_photo = models.ImageField(blank=True, null=True, upload_to="media/profile_photo", verbose_name="Profil photo")

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"

    def __str__(self):
        return self.username