import spacy
import json
import os
import torch
from django.db.models import F
from django.utils import timezone
from transformers import BertTokenizer, BertForSequenceClassification, Trainer, TrainingArguments
from transformers.trainer_utils import EvaluationStrategy, SaveStrategy
from sklearn.model_selection import train_test_split
from torch.utils.data import Dataset
from inventory.models import Produit, ArticleStock, Emplacement, MouvementStock
from thefuzz import fuzz

# --- Configuration et chemins des fichiers ---
AI_CORE_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'ai_core')
MODEL_DIR = os.path.join(AI_CORE_DIR, 'chatbot_model_bert')
INTENTS_FILE = os.path.join(AI_CORE_DIR, 'intents_training.json')
SPACY_MODEL = "fr_core_news_sm"
HUGGINGFACE_MODEL = "bert-base-multilingual-cased"

# --- Variables globales pour le modèle ---
tokenizer = None
model = None
id_to_tag = None


# --- Fonctions pour l'entraînement du modèle (lancé une seule fois) ---

def train_and_save_model():
    """
    Lance le fine-tuning du modèle sur les intentions si le modèle n'existe pas.
    """
    print("Modèle d'IA non trouvé. Lancement de l'entraînement avec BERT...")

    try:
        with open(INTENTS_FILE, 'r', encoding='utf-8') as f:
            intents_data = json.load(f)['intents']
    except FileNotFoundError:
        print(f"Erreur : Le fichier d'intentions '{INTENTS_FILE}' est introuvable.")
        return False

    tag_to_id = {intent['tag']: i for i, intent in enumerate(intents_data)}
    id_to_tag_dict = {i: intent['tag'] for i, intent in enumerate(intents_data)}

    all_patterns = []
    all_labels = []
    for intent in intents_data:
        tag_id = tag_to_id[intent['tag']]
        for pattern in intent['patterns']:
            all_patterns.append(pattern)
            all_labels.append(tag_id)

    train_texts, val_texts, train_labels, val_labels = train_test_split(
        all_patterns, all_labels, test_size=0.2, random_state=42
    )

    class IntentDataset(Dataset):
        def __init__(self, texts, labels, tokenizer, max_len=128):
            self.texts = texts
            self.labels = labels
            self.tokenizer = tokenizer
            self.max_len = max_len

        def __len__(self):
            return len(self.texts)

        def __getitem__(self, idx):
            text = str(self.texts[idx])
            label = self.labels[idx]

            encoding = self.tokenizer.encode_plus(
                text,
                add_special_tokens=True,
                max_length=self.max_len,
                padding='max_length',
                return_token_type_ids=False,
                return_attention_mask=True,
                return_tensors='pt',
                truncation=True
            )

            return {
                'input_ids': encoding['input_ids'].flatten(),
                'attention_mask': encoding['attention_mask'].flatten(),
                'labels': torch.tensor(label, dtype=torch.long)
            }

    try:
        local_tokenizer = BertTokenizer.from_pretrained(HUGGINGFACE_MODEL)
        local_model = BertForSequenceClassification.from_pretrained(
            HUGGINGFACE_MODEL, num_labels=len(tag_to_id)
        )

        train_dataset = IntentDataset(train_texts, train_labels, local_tokenizer)
        val_dataset = IntentDataset(val_texts, val_labels, local_tokenizer)

        training_args = TrainingArguments(
            output_dir=os.path.join(AI_CORE_DIR, 'results'),
            num_train_epochs=3,
            per_device_train_batch_size=8,
            per_device_eval_batch_size=8,
            warmup_steps=500,
            weight_decay=0.01,
            logging_dir=os.path.join(AI_CORE_DIR, 'logs'),
            logging_steps=10,
            load_best_model_at_end=True,
            metric_for_best_model="accuracy",
            evaluation_strategy=EvaluationStrategy.EPOCH,
            save_strategy=SaveStrategy.EPOCH,
            report_to="none"
        )

        trainer = Trainer(
            model=local_model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=val_dataset,
        )

        trainer.train()

        os.makedirs(MODEL_DIR, exist_ok=True)
        local_model.save_pretrained(MODEL_DIR)
        local_tokenizer.save_pretrained(MODEL_DIR)
        with open(f"{MODEL_DIR}/id_to_tag.json", 'w') as f:
            json.dump(id_to_tag_dict, f)

        print(f"Entraînement terminé. Modèle sauvegardé dans {MODEL_DIR}.")
        return True
    except Exception as e:
        print(f"Une erreur est survenue pendant l'entraînement : {e}")
        return False


def load_model_components():
    """
    Charge le modèle et le tokenizer à partir du dossier de sauvegarde.
    """
    global tokenizer, model, id_to_tag
    try:
        tokenizer = BertTokenizer.from_pretrained(MODEL_DIR)
        model = BertForSequenceClassification.from_pretrained(MODEL_DIR)
        with open(f"{MODEL_DIR}/id_to_tag.json", 'r') as f:
            id_to_tag = json.load(f)
        print("Modèle d'IA et tokenizer chargés avec succès.")
    except Exception as e:
        print(f"Erreur lors du chargement du modèle : {e}")
        tokenizer = None
        model = None
        id_to_tag = None


# --- Initialisation au démarrage du service ---
if not os.path.exists(MODEL_DIR):
    if train_and_save_model():
        load_model_components()
else:
    load_model_components()

# Charger le modèle spaCy (sera toujours utilisé pour l'extraction d'entités)
try:
    nlp_spacy = spacy.load(SPACY_MODEL)
except OSError:
    print("Modèle spaCy 'fr_core_news_sm' non trouvé. Veuillez le télécharger.")
    nlp_spacy = None


# --- Fonctions principales du service NLP ---

def extraire_entites(doc):
    """
    Extrait les entités (produit, quantité, emplacement) de la phrase avec fuzzy matching.
    """
    if nlp_spacy is None:
        return {}

    entities = {}
    for token in doc:
        if token.like_num:
            try:
                entities["quantite"] = int(token.text)
                break
            except ValueError:
                continue

    all_produits = Produit.objects.values_list('nom', flat=True)
    best_match_score = 0
    best_match_produit = None

    print("\n--- Débogage de la correspondance des produits ---")
    for nom_produit in all_produits:
        score = fuzz.partial_ratio(nom_produit.lower(), doc.text.lower())
        print(f"  - Produit: '{nom_produit}' | Score: {score}")
        if score > best_match_score and score > 70:
            best_match_score = score
            best_match_produit = nom_produit
    print("-------------------------------------------\n")

    if best_match_produit:
        entities["produit"] = Produit.objects.get(nom=best_match_produit)

    all_emplacements = Emplacement.objects.values_list('nom', flat=True)
    best_match_score_loc = 0
    best_match_emplacement = None
    print("--- Débogage de la correspondance des emplacements ---")
    for nom_emplacement in all_emplacements:
        score = fuzz.partial_ratio(nom_emplacement.lower(), doc.text.lower())
        print(f"  - Emplacement: '{nom_emplacement}' | Score: {score}")
        if score > best_match_score_loc and score > 70:
            best_match_score_loc = score
            best_match_emplacement = nom_emplacement
    print("-----------------------------------------------\n")

    if best_match_emplacement:
        entities["emplacement"] = Emplacement.objects.get(nom=best_match_emplacement)

    return entities


def predict_intent(message):
    """
    Utilise le modèle fine-tuné pour prédire l'intention du message.
    """
    if tokenizer is None or model is None:
        return "inconnu"

    inputs = tokenizer.encode_plus(
        message,
        return_tensors='pt',
        truncation=True,
        padding=True
    )

    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits
        predicted_class_id = torch.argmax(logits, dim=1).item()

    return id_to_tag.get(str(predicted_class_id), "inconnu")


def debug_predictions(message):
    """
    Affiche les probabilités de chaque intention pour un message donné.
    """
    if tokenizer is None or model is None:
        return "Modèle non chargé."

    inputs = tokenizer.encode_plus(
        message,
        return_tensors='pt',
        truncation=True,
        padding=True
    )

    with torch.no_grad():
        outputs = model(**inputs)
        logits = outputs.logits
        probabilities = torch.softmax(logits, dim=1)[0].tolist()

    predictions = {tag: prob for tag, prob in zip(id_to_tag.values(), probabilities)}
    sorted_predictions = sorted(predictions.items(), key=lambda item: item[1], reverse=True)

    print("\n--- Prédictions du modèle ---")
    for tag, prob in sorted_predictions:
        print(f"  - {tag:<25}: {prob:.4f}")
    print("-----------------------------\n")


def analyser_et_repondre(message):
    """
    Analyse un message utilisateur, prédit l'intention et génère une réponse.
    """
    if nlp_spacy is None:
        return "Le service NLP n'est pas disponible. Le modèle spaCy n'a pas été trouvé."

    debug_predictions(message)

    doc = nlp_spacy(message.lower())
    entities = extraire_entites(doc)

    intent = predict_intent(message)
    print(f"Intention prédite : {intent}")

    if intent == "saluer":
        return "Bonjour ! Comment puis-je vous aider aujourd'hui ? 😊"

    elif intent == "verifier_stock":
        produit = entities.get("produit")
        if produit:
            articles_en_stock = ArticleStock.objects.filter(produit=produit)
            if articles_en_stock.exists():
                reponse = f"Voici le stock pour le produit '{produit.nom}' :\n"
                for article in articles_en_stock:
                    reponse += f"- {article.quantite} unités dans l'emplacement '{article.emplacement.nom}'.\n"
                return reponse
            else:
                return f"Le produit '{produit.nom}' est actuellement en rupture de stock. 😟"
        else:
            return "Veuillez spécifier le nom d'un produit pour vérifier son stock. Par exemple : 'Quel est le stock de l'iPhone 15 ?'"

    elif intent == "ajouter_stock":
        produit = entities.get("produit")
        quantite = entities.get("quantite")
        emplacement = entities.get("emplacement")

        if produit and quantite and emplacement:
            article, created = ArticleStock.objects.get_or_create(
                produit=produit, emplacement=emplacement, defaults={'quantite': 0}
            )
            article.quantite = F('quantite') + quantite
            article.save(update_fields=['quantite'])
            article.refresh_from_db()

            MouvementStock.objects.create(
                produit=produit,
                emplacement=emplacement,
                quantite=quantite,
                type_mouvement='ENTREE',
                motif="Ajout de stock via le chatbot"
            )

            return f"✅ J'ai ajouté {quantite} unités du produit '{produit.nom}' à l'emplacement '{emplacement.nom}'. Le nouveau stock est de {article.quantite}."
        else:
            return "Pour ajouter du stock, je dois connaître le produit, la quantité et l'emplacement. Ex: 'Ajoute 5 iPhone 15 dans l'entrepôt principal'."

    elif intent == "supprimer_stock":
        produit = entities.get("produit")
        quantite = entities.get("quantite")
        emplacement = entities.get("emplacement")

        if produit and quantite and emplacement:
            try:
                article = ArticleStock.objects.get(produit=produit, emplacement=emplacement)
                if article.quantite >= quantite:
                    article.quantite = F('quantite') - quantite
                    article.save(update_fields=['quantite'])
                    article.refresh_from_db()

                    MouvementStock.objects.create(
                        produit=produit,
                        emplacement=emplacement,
                        quantite= - quantite,
                        type_mouvement='SORTIE',
                        motif="Retrait de stock via le chatbot"
                    )
                    return f"✅ J'ai retiré {quantite} unités du produit '{produit.nom}' de l'emplacement '{emplacement.nom}'. Le nouveau stock est de {article.quantite}."
                else:
                    return f"❌ Impossible de retirer {quantite} unités. Le stock pour '{produit.nom}' à cet emplacement est seulement de {article.quantite}."
            except ArticleStock.DoesNotExist:
                return f"❌ Le produit '{produit.nom}' n'est pas présent à l'emplacement '{emplacement.nom}'."
        else:
            return "Pour retirer du stock, je dois connaître le produit, la quantité et l'emplacement. Ex: 'Retire 2 iPad de l'entrepôt principal'."


    return "Désolé, je n'ai pas compris votre demande. Pourriez-vous reformuler ? 🤔"