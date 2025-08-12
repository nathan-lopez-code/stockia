from django import forms
from .models import Rapport

class RapportGenerationForm(forms.Form):
    nom_rapport = forms.CharField(
        label='Nom du rapport',
        max_length=200,
        required=True,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    type_rapport = forms.ChoiceField(
        label='Type de rapport',
        choices=Rapport.TYPE_RAPPORT_CHOIX,
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    # Champ de période optionnel si besoin
    periode = forms.ChoiceField(
        label='Période d\'analyse',
        choices=[
            ('30', '30 derniers jours'),
            ('60', '60 derniers jours'),
            ('90', '90 derniers jours'),
            ('all', 'Depuis le début')
        ],
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial='30',
        required=False
    )