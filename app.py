"""
app.py
------
Bot WhatsApp d'orientation professionnelle.

Architecture :
    - Flask expose un webhook que Twilio appelle a chaque message recu.
    - L'etat de chaque conversation est conserve en memoire (dictionnaire
      Python, pas de base de donnees) : voir SESSIONS.
    - La langue (fr / en / ar) est detectee automatiquement au premier message.
    - Apres 5 reponses, OpenAI (gpt-4o-mini) genere une recommandation
      d'orientation sur mesure.

Flux d'une conversation :
    1. L'utilisateur envoie un message  -> accueil + question 1.
    2. Chaque reponse declenche la question suivante (questions 2 a 5).
    3. La 5e reponse declenche la generation de la recommandation, puis la
       session est reinitialisee.

Lancement local :
    python app.py
    (puis exposer le port 5000 avec ngrok et configurer le webhook Twilio)
"""

import os
import re

from dotenv import load_dotenv
from flask import Flask, Response, request
from openai import OpenAI
from twilio.request_validator import RequestValidator
from twilio.twiml.messaging_response import MessagingResponse

import prompts

# Charge les variables d'environnement depuis le fichier .env (si present).
load_dotenv()

# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #

# Modele OpenAI utilise pour generer les recommandations.
OPENAI_MODEL = "gpt-4o-mini"

# Limite de longueur d'un message WhatsApp (Twilio coupe au-dela de ~1600).
# On garde une marge pour eviter toute troncature.
WHATSAPP_CHAR_LIMIT = 1500

# Mots-cles qui (re)demarrent une conversation depuis le debut.
RESET_KEYWORDS = {
    # francais
    "recommencer", "recommence", "reset", "menu", "annuler", "stop",
    # anglais
    "restart", "start", "begin", "again",
    # arabe
    "إعادة", "اعادة", "ابدأ", "البداية",
}

# Detection de l'arabe : presence de caracteres dans la plage Unicode arabe.
ARABIC_PATTERN = re.compile(r"[؀-ۿ]")

# Caracteres accentues typiques du francais (indice fort pour fr vs en).
FRENCH_ACCENTS = re.compile(r"[àâäçéèêëîïôöùûüÿœ]", re.IGNORECASE)

# Mots frequents servant a departager francais et anglais sur les messages
# courts ou sans accent.
FRENCH_HINTS = {
    "bonjour", "salut", "oui", "non", "je", "tu", "vous", "merci", "formation",
    "etudes", "travail", "metier", "reconversion", "commencer", "demarrer",
    "aime", "experience", "niveau", "domaine", "cherche", "voudrais", "quoi",
    "emploi", "bac", "licence", "master", "stage", "orientation",
}
ENGLISH_HINTS = {
    "hello", "hi", "hey", "yes", "no", "the", "please", "thanks", "thank",
    "work", "job", "career", "study", "studies", "want", "looking", "help",
    "experience", "level", "field", "degree", "what", "change", "advice",
}

# --------------------------------------------------------------------------- #
# Initialisation des clients externes
# --------------------------------------------------------------------------- #

app = Flask(__name__)

# Client OpenAI : lit automatiquement OPENAI_API_KEY dans l'environnement.
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Validateur de signature Twilio (securite) : actif uniquement si
# TWILIO_AUTH_TOKEN est defini ET VALIDATE_TWILIO_SIGNATURE=true.
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
VALIDATE_SIGNATURE = os.getenv("VALIDATE_TWILIO_SIGNATURE", "false").lower() == "true"
twilio_validator = RequestValidator(TWILIO_AUTH_TOKEN) if TWILIO_AUTH_TOKEN else None

# --------------------------------------------------------------------------- #
# Etat des conversations (en memoire)
# --------------------------------------------------------------------------- #
# Cle   : numero WhatsApp de l'expediteur (ex. "whatsapp:+33612345678").
# Valeur: {"lang": "fr", "answers": ["...", ...]}
SESSIONS: dict[str, dict] = {}


# --------------------------------------------------------------------------- #
# Detection de langue
# --------------------------------------------------------------------------- #

def detect_language(text: str) -> str:
    """
    Detecte la langue d'un message : "ar", "en" ou "fr".

    Heuristique volontairement simple et robuste sur les messages courts :
        1. Presence de caracteres arabes  -> "ar".
        2. Presence d'accents francais     -> "fr".
        3. Comparaison de mots-cles fr/en  -> langue majoritaire.
        4. Par defaut                      -> "fr" (public cible francophone).
    """
    if ARABIC_PATTERN.search(text):
        return "ar"

    if FRENCH_ACCENTS.search(text):
        return "fr"

    words = set(re.findall(r"[a-z']+", text.lower()))
    fr_score = len(words & FRENCH_HINTS)
    en_score = len(words & ENGLISH_HINTS)

    if en_score > fr_score:
        return "en"
    if fr_score > en_score:
        return "fr"

    # Egalite ou message neutre : on retombe sur le francais par defaut.
    return "fr"


# --------------------------------------------------------------------------- #
# Generation de la recommandation
# --------------------------------------------------------------------------- #

def generate_recommendation(answers: list[str], lang: str) -> str:
    """
    Appelle OpenAI pour produire la recommandation d'orientation.

    En cas d'erreur (cle absente, reseau, quota...), renvoie un message
    d'erreur localise plutot que de faire planter le webhook.
    """
    try:
        completion = openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[
                {"role": "system", "content": prompts.get_system_prompt(lang)},
                {"role": "user", "content": prompts.build_recommendation_prompt(answers, lang)},
            ],
            temperature=0.7,
            max_tokens=900,
        )
        return completion.choices[0].message.content.strip()
    except Exception:  # noqa: BLE001 - on journalise et on degrade proprement
        app.logger.exception("Echec de l'appel OpenAI")
        return prompts.ERROR_MESSAGES.get(lang, prompts.ERROR_MESSAGES["fr"])


def split_message(text: str, limit: int = WHATSAPP_CHAR_LIMIT) -> list[str]:
    """
    Decoupe un texte long en plusieurs messages sous la limite WhatsApp.

    On coupe en priorite sur les sauts de paragraphe pour preserver la
    lisibilite ; un paragraphe trop long est decoupe brutalement en dernier
    recours.
    """
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    current = ""

    for paragraph in text.split("\n\n"):
        candidate = f"{current}\n\n{paragraph}".strip() if current else paragraph
        if len(candidate) <= limit:
            current = candidate
            continue

        if current:
            chunks.append(current)
            current = ""

        # Paragraphe seul trop long : decoupe en tranches de taille « limit ».
        while len(paragraph) > limit:
            chunks.append(paragraph[:limit])
            paragraph = paragraph[limit:]
        current = paragraph

    if current:
        chunks.append(current)

    return chunks


# --------------------------------------------------------------------------- #
# Logique conversationnelle
# --------------------------------------------------------------------------- #

def handle_message(sender: str, body: str) -> list[str]:
    """
    Traite un message entrant et renvoie la liste des messages a envoyer.

    `sender` identifie la conversation (numero WhatsApp) ; `body` est le texte
    recu. La fonction lit/ecrit l'etat dans SESSIONS.
    """
    text = body.strip()
    session = SESSIONS.get(sender)
    is_reset_keyword = text.lower() in RESET_KEYWORDS

    # (Re)demarrage : pas de session en cours OU mot-cle de redemarrage.
    if session is None or is_reset_keyword:
        lang = detect_language(text)
        SESSIONS[sender] = {"lang": lang, "answers": []}
        return [prompts.GREETINGS[lang], prompts.QUESTIONS[lang][0]]

    lang = session["lang"]

    # On enregistre la reponse a la question courante.
    session["answers"].append(text)
    answered = len(session["answers"])
    total_questions = len(prompts.QUESTIONS[lang])

    # Il reste des questions a poser.
    if answered < total_questions:
        return [prompts.QUESTIONS[lang][answered]]

    # Les 5 reponses sont collectees : on genere la recommandation,
    # puis on reinitialise la session pour permettre un nouveau parcours.
    recommendation = generate_recommendation(session["answers"], lang)
    SESSIONS.pop(sender, None)

    messages = split_message(recommendation)
    messages.append(prompts.CLOSING_NOTES.get(lang, prompts.CLOSING_NOTES["fr"]))
    return messages


# --------------------------------------------------------------------------- #
# Routes Flask
# --------------------------------------------------------------------------- #

@app.route("/", methods=["GET"])
def health_check() -> Response:
    """Endpoint simple pour verifier que le serveur (et ngrok) repond."""
    return Response("Bot d'orientation professionnelle : operationnel.", mimetype="text/plain")


@app.route("/webhook", methods=["POST"])
def webhook() -> Response:
    """
    Webhook appele par Twilio a chaque message WhatsApp entrant.

    Twilio envoie les donnees en `application/x-www-form-urlencoded`. On lit
    l'expediteur (`From`) et le corps (`Body`), puis on repond en TwiML.
    """
    # Verification optionnelle de la signature Twilio (anti-falsification).
    if VALIDATE_SIGNATURE and twilio_validator is not None:
        signature = request.headers.get("X-Twilio-Signature", "")
        if not twilio_validator.validate(request.url, request.form, signature):
            return Response("Signature Twilio invalide.", status=403)

    sender = request.form.get("From", "")
    body = request.form.get("Body", "")

    reply_messages = handle_message(sender, body)

    # Construction de la reponse TwiML : un <Message> par element renvoye.
    twiml = MessagingResponse()
    for message in reply_messages:
        twiml.message(message)

    return Response(str(twiml), mimetype="application/xml")


# --------------------------------------------------------------------------- #
# Point d'entree
# --------------------------------------------------------------------------- #

if __name__ == "__main__":
    # debug=True pour le developpement local ; a desactiver en production.
    app.run(host="0.0.0.0", port=5000, debug=True)
