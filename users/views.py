from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404

from ai_core.models import AlerteRuptureStock
from stockia.settings import AUTH_USER_MODEL
from .forms import LoginForm
from .models import Utilisateur


def login_user(request):
    """
        Vue de connexion pour tous les utilisateurs, en fonction du role et du poste (administrateur ou gestionnaire)
        elle redirige vers la page ideal.
    """
    form = LoginForm()
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            user = Utilisateur.objects.filter(email=email, password__exact=password).exists()
            if user:
                user = Utilisateur.objects.get(email=email, password__exact=password)
                login(request, user)
                if user.role == 'administrateur':
                    return redirect('administrateur:dashboard')
                return redirect('users:home')
            else:

                context = {
                    'form': form,
                    'error': 'Mot de passe ou email incorrect',
                }
                return render(request, 'login.html', context)
        else:
            context = {
                'form': form,
                'error': 'formulaire non valide',
            }
            return render(request, 'login.html', context)

    return render(request, 'login.html', {'form': form})


@login_required(login_url='users:login_user')
def logout_user(request):

    logout(request)
    return redirect('users:login_user')



def acces_denied(request):
    return render(request, 'acces_denied.html')


@login_required(login_url='users:login_user')
def home(request):
    if request.user.role == 'administrateur':
        return redirect('administrateur:dashboard')
    elif request.user.role == 'gestionnaire':
        return redirect('inventory:dashboard')
    return redirect('users:acces_denied')

@login_required(login_url='users:login_user')
def detail_user(request, pk):
    user = get_object_or_404(Utilisateur, pk=pk)
    return render(request, 'profile.html', {
        'utilisateur': user,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    })


@login_required(login_url='users:login_user')
def detail_user_gestionnaire(request, pk):
    user = get_object_or_404(Utilisateur, pk=pk)
    return render(request, 'profile.html', {
        'utilisateur': user,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

    })


@login_required(login_url='users:login_user')
def delete_user(request, pk):
    user = get_object_or_404(Utilisateur, pk=pk)
    user.delete()
    return redirect('users:home')