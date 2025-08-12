from django import forms
from unicodedata import category
from .models import Categorie, Produit, Emplacement, ArticleStock, MouvementStock


class CategorieForm(forms.ModelForm):
    class Meta:
        model = Categorie
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control', 'required': False})

class ProduitForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = [
            'image', 'nom', 'description', 'prix', 'categorie'
        ]
        exclude = ['date_creation', 'date_mise_a_jour']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name == 'image':
                field.widget.attrs.update({'class': 'form-control-file'})
            else:
                field.widget.attrs.update({'class': 'form-control'})

class ProduitFormEdit(forms.ModelForm):
    class Meta:
        model = Produit
        fields = [
            'image', 'nom', 'description', 'prix', 'categorie'
        ]
        exclude = ['date_creation', 'date_mise_a_jour']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field_name == 'image':
                field.widget.attrs.update({'class': 'form-control-file'})

            if field_name == 'categorie':
                field.widget.attrs.update({'class': 'form-control', 'readonly':True})

            else:
                field.widget.attrs.update({'class': 'form-control'})

class EmplacementForm(forms.ModelForm):
    class Meta:
        model = Emplacement
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control', 'required': False})


class ArticleStockForm(forms.ModelForm):
    class Meta:
        model = ArticleStock
        fields = [
            'quantite'
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})




class SortieStockForm(forms.ModelForm):
    class Meta:
        model = MouvementStock
        fields = ['produit', 'quantite', 'emplacement', 'motif']
        labels = {
            'produit': 'Produit',
            'quantite': 'Quantité',
            'emplacement': 'Emplacement de sortie',
            'motif': 'Motif de la sortie',
        }
        widgets = {
            'produit': forms.Select(attrs={'class': 'form-select'}),
            'quantite': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'emplacement': forms.Select(attrs={'class': 'form-select'}),
            'motif': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['produit'].queryset = Produit.objects.all().order_by('nom')
        self.fields['emplacement'].queryset = Emplacement.objects.all().order_by('nom')


class EntreeStockForm(forms.ModelForm):
    class Meta:
        model = MouvementStock
        fields = ['produit', 'quantite', 'emplacement', 'motif']
        labels = {
            'produit': 'Produit',
            'quantite': 'Quantité',
            'emplacement': 'Emplacement de réception',
            'motif': 'Source de l\'entrée',
        }
        widgets = {
            'produit': forms.Select(attrs={'class': 'form-select'}),
            'quantite': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'emplacement': forms.Select(attrs={'class': 'form-select'}),
            'motif': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['produit'].queryset = Produit.objects.all().order_by('nom')
        self.fields['emplacement'].queryset = Emplacement.objects.all().order_by('nom')


# Nous gardons le ProduitAjaxForm déjà créé pour la modale
class ProduitAjaxForm(forms.ModelForm):
    class Meta:
        model = Produit
        fields = ['nom', 'prix', 'description', 'categorie']
        labels = {
            'nom': 'Nom du produit',
            'prix': 'Prix de vente',
            'description': 'Description',
            'categorie': 'Catégorie',
        }
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'prix': forms.NumberInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'categorie': forms.Select(attrs={'class': 'form-select'}),
        }
