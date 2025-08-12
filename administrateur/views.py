"""
    C'est ici que nous allons gerer toute la logique lier a l'administrateur
    - la visualisation des utilisateurs
    - la suppressions des utilisateurs
    - ajout des utilisateurs
    utilisateur ici fait reference au gestionnaire .
"""

from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from .forms import EnregistrerUtilisateur, ModifierUtilisateur, SettingsStockIAForm
from users.models import Utilisateur
from .models import SettingsStockIA


@login_required(login_url='users:login_user')
def dashboard(request):
    list_users = Utilisateur.objects.all()
    list_users = list_users.exclude(role='administrateur').exclude(is_superuser=True)
    context = {
        'list_users': list_users[:5],
        'nombre_users': list_users.count(),
    }

    return render(request, 'dashboard_administrateur.html', context)

@login_required(login_url='users:login_user')
def utilisateur_liste(request):

    list_users = Utilisateur.objects.all()
    list_users = list_users.exclude(role='administrateur')
    context = {
        'list_users': list_users.exclude(is_superuser=True),
        'nombre_users': list_users.count(),
    }

    return render(request, 'liste_utilisateur.html', context)

@login_required(login_url='users:login_user')
def ajout_utilisateur(request):
    """
    AJout d'un nouvel utilisateur du systeme , un gestion de stock
    """
    if request.method == "POST":
        form = EnregistrerUtilisateur(request.POST, request.FILES)
        if form.is_valid():
            username = form.cleaned_data['username']
            email = form.cleaned_data['email']

            if Utilisateur.objects.filter(username=username).exists() or Utilisateur.objects.filter(email=email).exists():
                context = {
                    'error' : "il existe deja un utilisateur avec ces coordonnees",
                    'form' : EnregistrerUtilisateur()
                }
                return render(request, 'ajout_utilisateur.html', context)
            else :
                new_utilisateur = form.save()
                return redirect('users:detail_user', new_utilisateur.id)

        else:
            context = {
                'error_message': 'impossible de creer un utilisateur',
                'form' : EnregistrerUtilisateur(),
                'error_form': form.errors
            }
            return render(request, 'ajout_utilisateur.html', context)

    context = {
        'form': EnregistrerUtilisateur(),
    }
    return render(request, 'ajout_utilisateur.html', context)


@login_required(login_url='users:login_user')
def modifier_utilisateur(request, pk):
    """
    modifier utilisateur du systeme , un gestion de stock
    """

    user = get_object_or_404(Utilisateur, pk=pk)
    if request.method == "POST":
        form = ModifierUtilisateur(request.POST, request.FILES, instance=user)
        if form.is_valid():
            new_utilisateur = form.save()
            return redirect('users:detail_user', new_utilisateur.id)
        else:
            context = {
                'error_message': 'impossible de creer un utilisateur',
                'form' : EnregistrerUtilisateur(),
                'error_form': form.errors,
                'instance': user,
            }
            return render(request, 'ajout_utilisateur.html', context)

    context = {
        'form': ModifierUtilisateur(instance=user),
        'instance': user
    }
    return render(request, 'ajout_utilisateur.html', context)




def settings_ia(request):
    # Récupérer l'unique instance des paramètres, ou la créer si elle n'existe pas
    settings, created = SettingsStockIA.objects.get_or_create()

    if request.method == 'POST':
        # Si le formulaire est soumis, le lier aux données de la requête
        form = SettingsStockIAForm(request.POST, instance=settings)
        if form.is_valid():
            form.save()
            # Rediriger vers la même page pour afficher les modifications
            return redirect('administrateur:settings_ia')
    else:
        # Si c'est une requête GET, pré-remplir le formulaire avec l'instance existante
        form = SettingsStockIAForm(instance=settings)

    context = {
        'form': form,
        'is_new': created,
    }
    return render(request, 'settings_ia.html', context)
