import random
from django.utils import timezone
from inventory.models import Categorie, Produit, Emplacement, ArticleStock, MouvementStock

# --- Création des catégories ---
print("--- Création des catégories ---")
categories_data = ['Ordinateurs', 'Téléphonie', 'Écrans & Télévisions', 'Montres connectées', 'Accessoires audio']
categories = {name: Categorie.objects.get_or_create(nom=name)[0] for name in categories_data}

# --- Création des emplacements ---
print("\n--- Création des emplacements ---")
emplacements_data = ['Entrepôt Central', 'Magasin Principal']
emplacements = {name: Emplacement.objects.get_or_create(nom=name)[0] for name in emplacements_data}

# --- Données de simulation pour les produits ---
produits_electroniques = [
    ('MacBook Pro M3', 'Un ordinateur portable puissant pour les professionnels, avec puce M3 et écran Retina.',
     categories['Ordinateurs']),
    ('iPhone 15 Pro Max',
     'Le dernier-né des smartphones Apple, doté d\'un appareil photo de pointe et d\'une puce A17 Bionic.',
     categories['Téléphonie']),
    ('Téléviseur LG OLED 4K',
     'Une télévision avec une qualité d\'image exceptionnelle grâce à la technologie OLED et un design ultra-fin.',
     categories['Écrans & Télévisions']),
    ('Samsung Galaxy Watch 6',
     'Une montre connectée pour le suivi de la santé et du sport, avec un design élégant et personnalisable.',
     categories['Montres connectées']),
    ('Sony WH-1000XM5',
     'Un casque audio à réduction de bruit active, offrant une qualité sonore haute fidélité et un confort optimal.',
     categories['Accessoires audio']),
    ('Dell XPS 15', 'Un ordinateur portable de haute performance, idéal pour le travail créatif et le développement.',
     categories['Ordinateurs']),
    ('Google Pixel 8 Pro',
     'Le smartphone de Google avec un appareil photo optimisé par l\'IA et une expérience Android pure.',
     categories['Téléphonie']),
    ('Téléviseur Samsung QLED',
     'Une télévision dotée de la technologie Quantum Dot pour des couleurs vives et un contraste élevé.',
     categories['Écrans & Télévisions']),
    ('Apple Watch Series 9',
     'La dernière montre connectée d\'Apple, avec de nouvelles fonctionnalités de santé et de sécurité.',
     categories['Montres connectées']),
    ('Bose QuietComfort Earbuds II',
     'Des écouteurs sans fil avec la meilleure réduction de bruit de leur catégorie et un son immersif.',
     categories['Accessoires audio']),
    ('HP Spectre x360',
     'Un PC portable convertible 2-en-1 avec un design premium, parfait pour la flexibilité et la productivité.',
     categories['Ordinateurs']),
    ('OnePlus 12', 'Un smartphone haut de gamme avec une charge ultra-rapide et un système de caméra Hasselblad.',
     categories['Téléphonie']),
    ('Téléviseur Hisense ULED', 'Une télévision offrant une qualité d\'image 4K HDR à un prix abordable.',
     categories['Écrans & Télévisions']),
    ('Garmin Forerunner 965',
     'Une montre connectée GPS conçue pour les athlètes, avec un suivi avancé de la performance.',
     categories['Montres connectées']),
    ('JBL Flip 6', 'Une enceinte portable Bluetooth, étanche et résistante, pour une utilisation en extérieur.',
     categories['Accessoires audio']),
    ('Microsoft Surface Laptop 5',
     'Un ordinateur portable léger et élégant avec un écran tactile, idéal pour l\'usage quotidien.',
     categories['Ordinateurs']),
    ('Xiaomi 14 Ultra',
     'Un smartphone avec un système de caméra co-développé avec Leica, offrant une qualité photo exceptionnelle.',
     categories['Téléphonie']),
    ('Écran Gaming Asus ROG',
     'Un moniteur de jeu avec un taux de rafraîchissement élevé et un temps de réponse très faible.',
     categories['Écrans & Télévisions']),
    ('Huawei Watch GT 4', 'Une montre connectée avec une grande autonomie et un suivi de la santé très complet.',
     categories['Montres connectées']),
    ('Beats Studio Buds+',
     'Des écouteurs sans fil de la marque Beats, offrant un son équilibré et une bonne isolation phonique.',
     categories['Accessoires audio']),
    ('ASUS ROG Strix Scar 17', 'Un PC portable de jeu ultra-puissant, équipé pour les jeux les plus exigeants.',
     categories['Ordinateurs']),
    ('Motorola Edge 40 Pro', 'Un smartphone au design incurvé avec un grand écran et une performance fluide.',
     categories['Téléphonie']),
    ('Téléviseur TCL Mini LED',
     'Une télévision avec la technologie Mini LED pour un contraste profond et une luminosité intense.',
     categories['Écrans & Télévisions']),
    ('Fitbit Charge 6',
     'Un bracelet d\'activité pour suivre les pas, le sommeil et la fréquence cardiaque au quotidien.',
     categories['Montres connectées']),
    ('Audio-Technica M50xBT2', 'Un casque studio sans fil, apprécié pour sa clarté sonore et son confort.',
     categories['Accessoires audio']),
    ('Lenovo Yoga Slim 7',
     'Un PC portable fin et léger, parfait pour les étudiants et les professionnels en déplacement.',
     categories['Ordinateurs']),
    ('Fairphone 5', 'Un smartphone conçu pour être facilement réparable et durable.', categories['Téléphonie']),
    ('Téléviseur Philips Ambilight',
     'Une télévision avec un éclairage d\'ambiance intelligent qui réagit au contenu à l\'écran.',
     categories['Écrans & Télévisions']),
    ('Samsung Galaxy Fit 3', 'Un bracelet connecté compact et léger, axé sur le suivi du sport et de la santé.',
     categories['Montres connectées']),
    ('Sennheiser Momentum 4',
     'Un casque sans fil haut de gamme avec une autonomie exceptionnelle et une excellente qualité audio.',
     categories['Accessoires audio']),
]

# --- Création des produits et des mouvements de stock ---
print("\n--- Création des produits avec stock initial ---")
for nom_produit, description, categorie_obj in produits_electroniques:
    try:
        # Création du produit
        produit = Produit.objects.create(nom=nom_produit, description=description, prix=random.uniform(50.00, 2500.00),
                                         categorie=categorie_obj)
        print(f"Produit '{produit.nom}' créé. SKU: {produit.sku}")

        # Quantité totale et répartition
        quantite_initiale = random.randint(10, 50)
        quantite_emp1 = random.randint(1, quantite_initiale - 1)
        quantite_emp2 = quantite_initiale - quantite_emp1

        # Mouvements de stock
        MouvementStock.objects.create(produit=produit, emplacement=emplacements['Entrepôt Central'],
                                      quantite=quantite_emp1, type_mouvement='ENTREE', motif='stock initial')
        MouvementStock.objects.create(produit=produit, emplacement=emplacements['Magasin Principal'],
                                      quantite=quantite_emp2, type_mouvement='ENTREE', motif='stock initial')

        # Articles en stock
        ArticleStock.objects.create(produit=produit, emplacement=emplacements['Entrepôt Central'],
                                    quantite=quantite_emp1)
        ArticleStock.objects.create(produit=produit, emplacement=emplacements['Magasin Principal'],
                                    quantite=quantite_emp2)

        print(f"  - {quantite_initiale} unités ajoutées en stock.")

    except Exception as e:
        print(f"Erreur lors de la création du produit {nom_produit}: {e}")

print("\n--- Simulation des données terminée avec succès ! ---")