# Bot WhatsApp d'orientation professionnelle

Un assistant conversationnel WhatsApp qui aide une personne à y voir clair sur
son avenir professionnel ou une reconversion. Le bot pose 5 questions, détecte
automatiquement la langue (français, anglais ou arabe), puis génère une
recommandation sur mesure grâce à OpenAI : trois pistes métier justifiées, des
ressources pour se former et un premier pas concret à réaliser.

## Aperçu

![Démonstration de la conversation WhatsApp](assets/demo.png)

Exemple de parcours :

```
Bot  : Bonjour. Je suis votre assistant d'orientation professionnelle.
       Je vais vous poser 5 questions...
Bot  : Question 1/5 : Quel est votre niveau d'études et votre domaine de formation ?
Vous : Master en marketing digital
Bot  : Question 2/5 : Quelles sont vos principales expériences professionnelles ?
Vous : 3 ans en agence, gestion de campagnes publicitaires
Bot  : Question 3/5 : Qu'aimez-vous faire ?
Vous : Analyser des données, écrire, comprendre les comportements
Bot  : Question 4/5 : Quelles sont vos contraintes ?
Vous : Télétravail souhaité, salaire minimum 35k
Bot  : Question 5/5 : Qu'est-ce que vous voulez absolument éviter ?
Vous : La prospection commerciale par téléphone
Bot  : 1. TROIS PISTES MÉTIER
       - Data Analyst marketing : ...
       2. RESSOURCES POUR SE FORMER : ...
       3. PREMIER PAS CONCRET : ...
```

## Fonctionnalités

- Conversation guidée en 5 questions séquentielles.
- Détection automatique de la langue : français, anglais, arabe.
- Recommandation générée par OpenAI `gpt-4o-mini`, structurée et actionnable.
- Gestion d'état en mémoire (dictionnaire Python, sans base de données).
- Découpage automatique des réponses longues selon la limite WhatsApp.
- Vérification optionnelle de la signature des requêtes Twilio.

## Pile technique

| Composant      | Rôle                                             |
| -------------- | ------------------------------------------------ |
| Flask          | Serveur web exposant le webhook                  |
| Twilio         | Passerelle WhatsApp (sandbox)                    |
| OpenAI         | Génération des recommandations (`gpt-4o-mini`)   |
| ngrok          | Exposition du serveur local sur une URL publique |
| python-dotenv  | Chargement des variables d'environnement         |

## Architecture

```
Utilisateur WhatsApp
        |
        v
Twilio (sandbox WhatsApp)  --- POST --->  ngrok  --->  Flask /webhook (app.py)
                                                              |
                                          détection langue + gestion d'état
                                                              |
                                                       OpenAI gpt-4o-mini
                                                              |
        <----------------------- réponse TwiML <--------------+
```

- `app.py` : serveur Flask, webhook, détection de langue, état des sessions,
  appel OpenAI.
- `prompts.py` : questions, messages d'accueil et prompts (fr / en / ar).
- `requirements.txt` : dépendances Python.

## Prérequis

- Python 3.10 ou supérieur.
- Un compte [OpenAI](https://platform.openai.com) avec une clé API.
- Un compte [Twilio](https://www.twilio.com) (la sandbox WhatsApp est gratuite).
- [ngrok](https://ngrok.com/download) installé.

## Installation

```bash
# 1. Cloner le dépôt puis se placer dans le dossier
git clone https://github.com/<utilisateur>/whatsapp-orientation-bot.git
cd whatsapp-orientation-bot

# 2. Créer et activer un environnement virtuel
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer les variables d'environnement
cp .env.example .env   # puis renseigner les clés dans .env
```

Contenu attendu du fichier `.env` :

```env
OPENAI_API_KEY=sk-...
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
VALIDATE_TWILIO_SIGNATURE=false
```

## Lancement

### 1. Démarrer le serveur Flask

```bash
python app.py
```

Le serveur écoute sur `http://localhost:5000`. La page d'accueil (`/`) renvoie
un message de vérification ; le webhook est sur `/webhook`.

### 2. Exposer le serveur avec ngrok

Dans un second terminal :

```bash
ngrok http 5000
```

ngrok affiche une URL publique du type `https://xxxx-xx-xx.ngrok-free.app`.

### 3. Configurer la sandbox WhatsApp de Twilio

1. Console Twilio : **Messaging > Try it out > Send a WhatsApp message**.
2. Rejoindre la sandbox en envoyant le code `join <mot-clé>` au numéro Twilio
   depuis WhatsApp.
3. Dans **Sandbox settings**, renseigner le champ
   *When a message comes in* avec l'URL ngrok suivie de `/webhook` :
   `https://xxxx-xx-xx.ngrok-free.app/webhook` (méthode **HTTP POST**).
4. Enregistrer.

### 4. Tester

Depuis WhatsApp, envoyez n'importe quel message au numéro de la sandbox. Le bot
répond par son message d'accueil puis enchaîne les 5 questions.

Pour relancer une analyse à tout moment, envoyez `recommencer` (ou `restart`).

## Détection de langue

La langue est déterminée au premier message :

- Présence de caractères arabes -> arabe.
- Présence d'accents français -> français.
- Sinon, comparaison de mots-clés fréquents français / anglais.
- Par défaut : français.

La langue choisie est conservée pour toute la durée de la session.

## Sécurité

- Le fichier `.env` est ignoré par Git (voir `.gitignore`) : ne jamais
  commiter de clés.
- En production, mettre `VALIDATE_TWILIO_SIGNATURE=true` pour vérifier que les
  requêtes proviennent bien de Twilio (signature `X-Twilio-Signature`).
- Désactiver `debug=True` dans `app.py` hors développement local.

## Limites connues

- L'état des sessions est en mémoire : il est perdu au redémarrage du serveur.
  Pour la production, prévoir un stockage persistant (Redis, base de données).
- La sandbox Twilio impose de rejoindre via le mot-clé `join` et expire après
  quelques jours d'inactivité.

## Licence

Distribué sous licence MIT. Voir le fichier [LICENSE](LICENSE).
