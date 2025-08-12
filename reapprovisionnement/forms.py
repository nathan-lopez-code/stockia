# reapprovisionnement/forms.py

from django import forms
from .models import CommandeFournisseur, LigneCommande
from customers_suppliers.models import Fournisseur
from inventory.models import Produit, Emplacement

class CommandeFournisseurForm(forms.ModelForm):
    class Meta:
        model = CommandeFournisseur
        fields = ['fournisseur', 'date_livraison_prevue', 'notes']
        widgets = {
            'fournisseur': forms.Select(attrs={'class': 'form-select'}),
            'date_livraison_prevue': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['fournisseur'].queryset = Fournisseur.objects.all().order_by('nom')


class LigneCommandeForm(forms.ModelForm):
    class Meta:
        model = LigneCommande
        fields = ['produit', 'quantite_commandee', 'prix_unitaire_achat']
        widgets = {
            'produit': forms.Select(attrs={'class': 'form-control'}),
            'quantite_commandee': forms.NumberInput(attrs={'class': 'form-control'}),
            'prix_unitaire_achat': forms.NumberInput(attrs={'class': 'form-control'}),
        }

# Créez un formset pour gérer plusieurs formulaires de LigneCommande
LigneCommandeFormSet = forms.formset_factory(LigneCommandeForm, extra=1, can_delete=True)