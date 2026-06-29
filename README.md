# Bot WhatsApp d'orientation professionnelle

Un assistant conversationnel WhatsApp qui aide une personne a y voir clair sur
son avenir professionnel ou une reconversion. Le bot pose 5 questions, detecte
automatiquement la langue (francais, anglais ou arabe), puis genere une
recommandation sur mesure grace a OpenAI : trois pistes metier justifiees, des
ressources pour se former et un premier pas concret a realiser.

## Apercu

![Demonstration de la conversation WhatsApp](assets/demo.png)

Exemple de parcours :

```
Bot  : Bonjour. Je suis votre assistant d'orientation professionnelle.
       Je vais vous poser 5 questions...
Bot  : Question 1/5 : Quel est votre niveau d'etudes et votre domaine de formation ?
Vous : Master en marketing digital
Bot  : Question 2/5 : Quelles sont vos principales experiences professionnelles ?
Vous : 3 ans en agence, gestion de campagnes publicitaires
Bot  : Question 3/5 : Qu'aimez-vous faire ?
Vous : Analyser des donnees, ecrire, comprendre les comportements
Bot  : Question 4/5 : Quelles sont vos contraintes ?
Vous : Teletravail souhaite, salaire minimum 35k
Bot  : Question 5/5 : Qu'est-ce que vous voulez absolument eviter ?
Vous : La prospection commerciale par telephone
Bot  : 1. TROIS PISTES METIER
       - Data Analyst marketing : ...
       2. RESSOURCES POUR SE FORMER : ...
       3. PREMIER PAS CONCRET : ...
```

## Fonctionnalites

- Conversation guidee en 5 questions sequentielles.
- Detection automatique de la langue : francais, anglais, arabe.
- Recommandation generee par OpenAI `gpt-4o-mini`, structuree et actionnable.
- Gestion d'etat en memoire (dictionnaire Python, sans base de donnees).
- Decoupage automatique des reponses longues selon la limite WhatsApp.
- Verification optionnelle de la signature des requetes Twilio.

## Pile technique

| Composant      | Role                                            |
| -------------- | ----------------------------------------------- |
| Flask          | Serveur web exposant le webhook                 |
| Twilio         | Passerelle WhatsApp (sandbox)                   |
| OpenAI         | Generation des recommandations (`gpt-4o-mini`)  |
| ngrok          | Exposition du serveur local sur une URL publique |
| python-dotenv  | Chargement des variables d'environnement        |

## Architecture

```
Utilisateur WhatsApp
        |
        v
Twilio (sandbox WhatsApp)  --- POST --->  ngrok  --->  Flask /webhook (app.py)
                                                              |
                                          detection langue + gestion d'etat
                                                              |
                                                       OpenAI gpt-4o-mini
                                                              |
        <----------------------- reponse TwiML <--------------+
```

- `app.py` : serveur Flask, webhook, detection de langue, etat des sessions,
  appel OpenAI.
- `prompts.py` : questions, messages d'accueil et prompts (fr / en / ar).
- `requirements.txt` : dependances Python.

## Prerequis

- Python 3.10 ou superieur.
- Un compte [OpenAI](https://platform.openai.com) avec une cle API.
- Un compte [Twilio](https://www.twilio.com) (la sandbox WhatsApp est gratuite).
- [ngrok](https://ngrok.com/download) installe.

## Installation

```bash
# 1. Cloner le depot puis se placer dans le dossier
git clone https://github.com/<utilisateur>/whatsapp-orientation-bot.git
cd whatsapp-orientation-bot

# 2. Creer et activer un environnement virtuel
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# 3. Installer les dependances
pip install -r requirements.txt

# 4. Configurer les variables d'environnement
cp .env.example .env   # puis renseigner les cles dans .env
```

Contenu attendu du fichier `.env` :

```env
OPENAI_API_KEY=sk-...
TWILIO_ACCOUNT_SID=AC...
TWILIO_AUTH_TOKEN=...
VALIDATE_TWILIO_SIGNATURE=false
```

## Lancement

### 1. Demarrer le serveur Flask

```bash
python app.py
```

Le serveur ecoute sur `http://localhost:5000`. La page d'accueil (`/`) renvoie
un message de verification ; le webhook est sur `/webhook`.

### 2. Exposer le serveur avec ngrok

Dans un second terminal :

```bash
ngrok http 5000
```

ngrok affiche une URL publique du type `https://xxxx-xx-xx.ngrok-free.app`.

### 3. Configurer la sandbox WhatsApp de Twilio

1. Console Twilio : **Messaging > Try it out > Send a WhatsApp message**.
2. Rejoindre la sandbox en envoyant le code `join <mot-cle>` au numero Twilio
   depuis WhatsApp.
3. Dans **Sandbox settings**, renseigner le champ
   *When a message comes in* avec l'URL ngrok suivie de `/webhook` :
   `https://xxxx-xx-xx.ngrok-free.app/webhook` (methode **HTTP POST**).
4. Enregistrer.

### 4. Tester

Depuis WhatsApp, envoyez n'importe quel message au numero de la sandbox. Le bot
repond par son message d'accueil puis enchaine les 5 questions.

Pour relancer une analyse a tout moment, envoyez `recommencer` (ou `restart`).

## Detection de langue

La langue est determinee au premier message :

- Presence de caracteres arabes -> arabe.
- Presence d'accents francais -> francais.
- Sinon, comparaison de mots-cles frequents francais / anglais.
- Par defaut : francais.

La langue choisie est conservee pour toute la duree de la session.

## Securite

- Le fichier `.env` est ignore par Git (voir `.gitignore`) : ne jamais
  commiter de cles.
- En production, mettre `VALIDATE_TWILIO_SIGNATURE=true` pour verifier que les
  requetes proviennent bien de Twilio (signature `X-Twilio-Signature`).
- Desactiver `debug=True` dans `app.py` hors developpement local.

## Limites connues

- L'etat des sessions est en memoire : il est perdu au redemarrage du serveur.
  Pour la production, prevoir un stockage persistant (Redis, base de donnees).
- La sandbox Twilio impose de rejoindre via le mot-cle `join` et expire apres
  quelques jours d'inactivite.

## Licence

Distribue sous licence MIT. Voir le fichier [LICENSE](LICENSE).
