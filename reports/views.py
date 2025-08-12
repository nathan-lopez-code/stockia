import os
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.conf import settings
from django.template.loader import render_to_string
from django.http import HttpResponse
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, F, Q
from django.db.models.functions import Coalesce, Abs
from django.db.models import DecimalField, ExpressionWrapper
from django.core.files.base import ContentFile
from weasyprint import HTML  
from io import BytesIO

from ai_core.models import AlerteRuptureStock
from .models import Rapport
from .forms import RapportGenerationForm
from inventory.models import Produit, MouvementStock, ArticleStock


# Fonctions de calcul (inchangées)
def get_total_stock_value():
    total_value = Produit.objects.annotate(
        total_quantity=Coalesce(Sum('articlestock__quantite'), 0, output_field=DecimalField())
    ).annotate(
        value=ExpressionWrapper(F('total_quantity') * F('prix'), output_field=DecimalField())
    ).aggregate(
        total_value=Sum('value')
    )['total_value']
    return total_value if total_value is not None else 0


def get_stock_turnover_rate(period_days=30):
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=period_days)

    cogs_data = MouvementStock.objects.filter(
        type_mouvement='SORTIE',
        date_mouvement__range=(start_date, end_date)
    ).annotate(
        cost=F('quantite') * F('produit__prix')
    ).aggregate(
        total_cogs=Sum('cost')
    )

    total_cogs = Abs(cogs_data['total_cogs'] if cogs_data['total_cogs'] else 0)
    average_stock_value = get_total_stock_value()

    if average_stock_value == 0:
        return 0
    return total_cogs / average_stock_value


@login_required(login_url="users:login_user")
def generate_report(request):
    if request.method == 'POST':
        form = RapportGenerationForm(request.POST)
        if form.is_valid():
            nom_rapport = form.cleaned_data['nom_rapport']
            type_rapport = form.cleaned_data['type_rapport']
            periode = form.cleaned_data['periode']

            if periode == 'all':
                start_date = None
                period_days = None
            else:
                period_days = int(periode)
                start_date = timezone.now() - timedelta(days=period_days)

            end_date = timezone.now()

            context_data = {
                'nom_rapport': nom_rapport,
                'date_generation': end_date,
                'type_rapport_display': dict(Rapport.TYPE_RAPPORT_CHOIX)[type_rapport],
                'genere_par': request.user.username,
                'logo_path': os.path.join(settings.STATIC_ROOT, 'img', 'logo.png'),
            }

            template_name = None

            # Logique pour chaque type de rapport
            if type_rapport == 'ventes_mensuelles':
                mouvements_vente = MouvementStock.objects.filter(
                    type_mouvement='SORTIE',
                    date_mouvement__range=(start_date, end_date) if start_date else (None, end_date)
                ).values('produit').annotate(
                    total_revenu=Abs(Sum('quantite') * F('produit__prix')),
                    total_quantite=Abs(Sum('quantite'))
                ).order_by('-total_revenu')

                # Récupérer les objets Produit pour les images
                for mouvement in mouvements_vente:
                    mouvement['produit_obj'] = Produit.objects.get(pk=mouvement['produit'])

                context_data.update({
                    'titre_rapport': 'Rapport de ventes mensuelles',
                    'mouvements': mouvements_vente,
                    'periode': f"les {period_days} derniers jours" if period_days else "depuis le début",
                })
                template_name = 'ventes_mensuelles_pdf.html'

            elif type_rapport == 'stock_faible':
                seuil_stock_faible = 5
                faible_stock_items = Produit.objects.annotate(
                    quantite_totale=Coalesce(Sum('articlestock__quantite'), 0)
                ).filter(quantite_totale__lt=seuil_stock_faible)

                context_data.update({
                    'titre_rapport': 'Rapport d\'articles en stock faible',
                    'faible_stock_items': faible_stock_items,
                    'seuil_stock_faible': seuil_stock_faible
                })
                template_name = 'stock_faible_pdf.html'

            elif type_rapport == 'produits_obsoletes':
                produits_avec_mouvement = MouvementStock.objects.filter(
                    type_mouvement='SORTIE',
                    date_mouvement__range=(start_date, end_date) if start_date else (None, end_date)
                ).values_list('produit__id', flat=True)

                produits_obsoletes = Produit.objects.exclude(id__in=produits_avec_mouvement).annotate(
                    quantite_totale=Coalesce(Sum('articlestock__quantite'), 0)
                ).filter(quantite_totale__gt=0)

                context_data.update({
                    'titre_rapport': 'Rapport des produits obsolètes',
                    'produits_obsoletes': produits_obsoletes,
                    'periode': f"les {period_days} derniers jours" if period_days else "depuis le début",
                })
                template_name = 'produits_obsoletes_pdf.html'

            elif type_rapport == 'previsions_demande':
                top_vendu_ids = MouvementStock.objects.filter(
                    type_mouvement='SORTIE',
                    date_mouvement__range=(start_date, end_date) if start_date else (None, end_date)
                ).values('produit').annotate(total_sorties=Abs(Sum('quantite'))).order_by('-total_sorties')[:10]

                # Récupérer les objets Produit pour les images
                top_vendu_objs = [
                    {'produit': Produit.objects.get(pk=item['produit']), 'total_sorties': item['total_sorties']}
                    for item in top_vendu_ids
                ]

                context_data.update({
                    'titre_rapport': 'Prévisions de demande (Top 10 Ventes)',
                    'top_vendu': top_vendu_objs,
                    'periode': f"les {period_days} derniers jours" if period_days else "depuis le début",
                })
                template_name = 'previsions_demande_pdf.html'

            if template_name:
                try:
                    # 2. Génération du PDF
                    # Ici, vous devez utiliser une librairie comme WeasyPrint ou ReportLab
                    # pour convertir le HTML en PDF.
                    # Pour l'instant, on simule la création

                    html_string = render_to_string(template_name, context_data)
                    html = HTML(string=html_string, base_url=request.build_absolute_uri())
                    pdf_file = html.write_pdf()

                    report_instance = Rapport.objects.create(
                        nom=nom_rapport,
                        type_rapport=type_rapport,
                        genere_par=request.user,
                    )
                    report_instance.fichier_pdf.save(f'{nom_rapport}.pdf', ContentFile(pdf_file), save=True)

                    messages.success(request, f"Le rapport '{nom_rapport}' a été généré avec succès.")
                    return redirect('reports:generate_report')

                except Exception as e:
                    return HttpResponse(e)
            else:
                form = RapportGenerationForm()
                rapports_existants = Rapport.objects.all().order_by('-date_generation')

                context = {
                    'form': form,
                    'rapports_existants': rapports_existants,
                    'error': "type de rapport inconnu",
                    'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

                }
                return render(request, 'generate_report.html', context)

        else:
            form = RapportGenerationForm()
            rapports_existants = Rapport.objects.all().order_by('-date_generation')

            context = {
                'form': form,
                'rapports_existants': rapports_existants,
                'error': "Formulaire non valide",
                'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],

            }
            return render(request, 'generate_report.html', context)

    form = RapportGenerationForm()
    rapports_existants = Rapport.objects.all().order_by('-date_generation')

    context = {
        'form': form,
        'rapports_existants': rapports_existants,
        'alertes_stock': AlerteRuptureStock.objects.filter(statut='PENDING').order_by('-date_alerte')[:5],
    }
    return render(request, 'generate_report.html', context)


@login_required(login_url="users:login_url")
def rapport_detail(request, pk):
    rapport = get_object_or_404(Rapport, pk=pk)

    if rapport.fichier_pdf:
        response = HttpResponse(rapport.fichier_pdf.read(), content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="{rapport.fichier_pdf.name}"'
        return response

    messages.error(request, "Le fichier PDF de ce rapport n'a pas été trouvé.")
    return redirect('reports:generate_report')