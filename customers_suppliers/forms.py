
from django import forms
from .models import Client, Fournisseur

from django import forms
from .models import Fournisseur


# Formulaire pour le modèle Client
class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['nom', 'email', 'telephone', 'adresse', 'profile']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'adresse': forms.Textarea(attrs={'class': 'form-control'}),
            'profile': forms.FileInput(attrs={'class': 'form-control-file'}),
        }



class FournisseurForm(forms.ModelForm):
    class Meta:
        model = Fournisseur
        fields = [
            'logo',
            'nom',
            'nom_contact',
            'email',
            'telephone',
            'adresse',
            'conditions_paiement',

        ]
        labels = {
            'logo': 'Logo du fournisseur',
            'nom': 'Nom du fournisseur',
            'nom_contact': 'Nom de la personne de contact',
            'email': 'Adresse e-mail',
            'telephone': 'Numéro de téléphone',
            'adresse': 'Adresse',
            'conditions_paiement': 'Conditions de paiement',
        }
        widgets = {
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'nom_contact': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'telephone': forms.TextInput(attrs={'class': 'form-control'}),
            'adresse': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'conditions_paiement': forms.TextInput(attrs={'class': 'form-control'}),
        }