from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Utilisateur


class LoginForm(forms.Form):
    email = forms.EmailField()
    password = forms.CharField(
        widget=forms.PasswordInput()
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].widget.attrs.update(
            {
                'class': 'form-control form-icon-input',
                'id': 'email',
                'placeholder': 'exemple@stockia.cd',
            }
        )
        self.fields['password'].widget.attrs.update(
            {
                'class': 'form-control form-icon-input pe-6',
                'id': "password",
                'type': 'password',
                'placeholder': 'mot de passe',
                'data-password-input': 'data-password-input',
            })



