from django.contrib.auth.forms import UserCreationForm
from django import forms

from administrateur.models import SettingsStockIA
from users.models import Utilisateur


class EnregistrerUtilisateur(forms.ModelForm):
    """
    Formulaire basé sur le modèle Dossier pour créer ou modifier un dossier.
    """
    class Meta:
        model = Utilisateur
        # Spécifiez les champs que vous voulez inclure dans le formulaire
        # Vous pouvez lister tous les champs du modèle ou utiliser '__all__'
        fields = [
            'first_name',
            'last_name',
            'profile_photo',
            'username',
            'email',
            'telephone',
            'password',
            'adresse',
        ]

        # Vous pouvez également ajouter des widgets personnalisés ou des labels ici
        widgets = {
            'adresse': forms.Textarea(attrs={'rows': 4}),

        }
        labels = {
            'first_name': "Le nom du gestionaire",
            'last_name': "prenom du gestionaire",
            'profile_photo': "la photo de profile",
            'username': "Nom d'utilisateur",
            'email': "adresse email du gestionaire",
            'telephone': "Numero de telephone",
            'password': "Mot de passe",
            'adresse': "Address du gestionaire",
        }
        help_texts = {
            # Vous pouvez aussi surcharger le help_text du modèle ici si besoin
            # 'numero_dossier': "Entrez un numéro unique pour le dossier.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ajoutez des classes CSS à tous les champs pour le stylisme (ex: Bootstrap)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Textarea, forms.Select, forms.EmailInput, forms.NumberInput)):
                field.widget.attrs['class'] = 'form-control'
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'



class ModifierUtilisateur(forms.ModelForm):
    """
    Formulaire basé sur le modèle Dossier pour créer ou modifier un dossier.
    """
    class Meta:
        model = Utilisateur
        # Spécifiez les champs que vous voulez inclure dans le formulaire
        # Vous pouvez lister tous les champs du modèle ou utiliser '__all__'
        fields = [
            'first_name',
            'last_name',
            'profile_photo',
            'username',
            'email',
            'telephone',
            'password',
            'adresse',
        ]

        # Vous pouvez également ajouter des widgets personnalisés ou des labels ici
        widgets = {
            'adresse': forms.Textarea(attrs={'rows': 4}),
            'username': forms.TextInput(attrs={'class': 'form-control', 'readonly': 'readonly'}),

        }
        labels = {
            'first_name': "Le nom du gestionaire",
            'last_name': "prenom du gestionaire",
            'profile_photo': "la photo de profile",
            'username': "Nom d'utilisateur",
            'email': "adresse email du gestionaire",
            'telephone': "Numero de telephone",
            'password': "Mot de passe",
            'adresse': "Address du gestionaire",
        }
        help_texts = {
            # Vous pouvez aussi surcharger le help_text du modèle ici si besoin
            # 'numero_dossier': "Entrez un numéro unique pour le dossier.",
            'username': "Vous ne pouvez pas modifier ce champ",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Ajoutez des classes CSS à tous les champs pour le stylisme (ex: Bootstrap)
        for field_name, field in self.fields.items():
            if isinstance(field.widget, (forms.TextInput, forms.Textarea, forms.Select, forms.EmailInput, forms.NumberInput)):
                field.widget.attrs['class'] = 'form-control'
            elif isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs['class'] = 'form-check-input'




class EnregistrerUtilisateur2(forms.Form):
    photo_de_profile = forms.ImageField(
        required=False,
        label="Photo de profil",
        widget=forms.ClearableFileInput(attrs={'class': 'form-control-file'})
    )
    nom = forms.CharField(
        max_length=150,
        label="Nom",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    prenom = forms.CharField(
        max_length=150,
        label="Prénom",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    numero_de_telephone = forms.CharField(
        max_length=20,
        required=False,
        label="Numéro de téléphone",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    adresse = forms.CharField(
        max_length=5000,
        required=False,
        label="Adresse du domicile",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    username = forms.CharField(
        max_length=150,
        label="Nom d'utilisateur",
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    email = forms.EmailField(
        label="Adresse e-mail",
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    password = forms.CharField(
        label="Mot de passe",
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )
    password_confirm = forms.CharField(
        label="Confirmer le mot de passe",
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError("Les mots de passe ne correspondent pas.")
        return cleaned_data


class UtilisateurChangeForm(forms.ModelForm):
    class Meta:
        model = Utilisateur
        fields = ('email', 'first_name', 'last_name', 'is_active', 'is_staff')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})



class SettingsStockIAForm(forms.ModelForm):
    class Meta:
        model = SettingsStockIA
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})