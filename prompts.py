"""
prompts.py
----------
Contenus textuels multilingues du bot d'orientation professionnelle.

Tout ce qui est « langage naturel » destiné à l'utilisateur (questions,
messages d'accueil, prompts envoyés à OpenAI) est centralisé ici pour
garder app.py concentré sur la logique applicative.

Langues prises en charge : français (fr), anglais (en), arabe (ar).
"""

# Langues supportées par le bot.
SUPPORTED_LANGUAGES = ("fr", "en", "ar")

# Nom lisible de chaque langue (utilisé dans le prompt système OpenAI).
LANGUAGE_NAMES = {
    "fr": "français",
    "en": "English",
    "ar": "Arabic (العربية)",
}

# Message d'accueil affiché au démarrage d'une session.
GREETINGS = {
    "fr": (
        "Bonjour. Je suis votre assistant d'orientation professionnelle.\n"
        "Je vais vous poser 5 questions pour vous proposer des pistes de "
        "métier ou de reconversion adaptées à votre profil.\n"
        "Vous pouvez taper « recommencer » à tout moment pour repartir de zéro."
    ),
    "en": (
        "Hello. I am your career guidance assistant.\n"
        "I will ask you 5 questions to suggest career or career-change paths "
        "tailored to your profile.\n"
        "You can type \"restart\" at any time to start over."
    ),
    "ar": (
        "مرحبا. أنا مساعدك للتوجيه المهني.\n"
        "سأطرح عليك 5 أسئلة لاقتراح مسارات مهنية أو مسارات لإعادة التوجيه تناسب ملفك.\n"
        "يمكنك كتابة « إعادة » في أي وقت للبدء من جديد."
    ),
}

# Les 5 questions, dans l'ordre, pour chaque langue.
QUESTIONS = {
    "fr": [
        "Question 1/5 : Quel est votre niveau d'études et votre domaine de formation ?",
        "Question 2/5 : Quelles sont vos principales expériences professionnelles ?",
        "Question 3/5 : Qu'aimez-vous faire ? (vos compétences et centres d'intérêt)",
        "Question 4/5 : Quelles sont vos contraintes ? (mobilité, salaire minimum, "
        "temps partiel, etc.)",
        "Question 5/5 : Qu'est-ce que vous voulez absolument éviter ?",
    ],
    "en": [
        "Question 1/5: What is your education level and field of study?",
        "Question 2/5: What are your main professional experiences?",
        "Question 3/5: What do you enjoy doing? (your skills and interests)",
        "Question 4/5: What are your constraints? (mobility, minimum salary, "
        "part-time, etc.)",
        "Question 5/5: What do you absolutely want to avoid?",
    ],
    "ar": [
        "السؤال 1/5: ما هو مستواك الدراسي ومجال تكوينك؟",
        "السؤال 2/5: ما هي أبرز خبراتك المهنية؟",
        "السؤال 3/5: ما الذي تحب القيام به؟ (مهاراتك واهتماماتك)",
        "السؤال 4/5: ما هي قيودك؟ (التنقل، الحد الأدنى للراتب، العمل بدوام جزئي، إلخ.)",
        "السؤال 5/5: ما الذي تريد تجنبه تماما؟",
    ],
}

# Libellés courts des 5 axes, utilisés pour formater le profil envoyé à OpenAI.
QUESTION_LABELS = {
    "fr": [
        "Niveau d'études et domaine de formation",
        "Expériences professionnelles principales",
        "Compétences et centres d'intérêt",
        "Contraintes",
        "À éviter absolument",
    ],
    "en": [
        "Education level and field of study",
        "Main professional experiences",
        "Skills and interests",
        "Constraints",
        "To absolutely avoid",
    ],
    "ar": [
        "المستوى الدراسي ومجال التكوين",
        "الخبرات المهنية الرئيسية",
        "المهارات والاهتمامات",
        "القيود",
        "ما يجب تجنبه تماما",
    ],
}

# Message renvoyé si l'appel à OpenAI échoue.
ERROR_MESSAGES = {
    "fr": (
        "Désolé, une erreur est survenue lors de la génération de votre "
        "recommandation. Merci de réessayer dans un instant en tapant "
        "« recommencer »."
    ),
    "en": (
        "Sorry, an error occurred while generating your recommendation. "
        "Please try again shortly by typing \"restart\"."
    ),
    "ar": (
        "عذرا، حدث خطأ أثناء إنشاء توصيتك. يرجى المحاولة مرة أخرى بعد لحظات "
        "بكتابة « إعادة »."
    ),
}

# Phrase de clôture ajoutée après la recommandation.
CLOSING_NOTES = {
    "fr": "Pour relancer une nouvelle analyse, tapez « recommencer ».",
    "en": "To run a new analysis, type \"restart\".",
    "ar": "لبدء تحليل جديد، اكتب « إعادة ».",
}


def get_system_prompt(lang: str) -> str:
    """Retourne le prompt système (persona du conseiller) pour la langue donnée."""
    language_name = LANGUAGE_NAMES.get(lang, LANGUAGE_NAMES["fr"])
    return (
        "Tu es un conseiller d'orientation professionnelle bienveillant, "
        "concret et à jour sur le marché de l'emploi. "
        "Tu aides la personne à y voir clair sur son avenir professionnel "
        "ou une reconversion. "
        "Tes conseils sont réalistes, actionnables et adaptés au profil décrit. "
        f"Tu réponds exclusivement en {language_name}, sur un ton chaleureux et "
        "professionnel, sans utiliser d'emojis."
    )


def build_recommendation_prompt(answers: list[str], lang: str) -> str:
    """
    Construit le message utilisateur envoyé à OpenAI à partir des 5 réponses.

    On reconstitue un profil structuré (libellé : réponse) puis on demande
    une recommandation au format imposé.
    """
    labels = QUESTION_LABELS.get(lang, QUESTION_LABELS["fr"])

    # Profil structuré : chaque axe associé à la réponse de l'utilisateur.
    profile_lines = []
    for label, answer in zip(labels, answers):
        profile_lines.append(f"- {label} : {answer}")
    profile = "\n".join(profile_lines)

    # Consignes de format, déclinées par langue.
    instructions = {
        "fr": (
            "Voici le profil de la personne :\n"
            f"{profile}\n\n"
            "Rédige une recommandation d'orientation sur mesure, structurée "
            "exactement ainsi :\n\n"
            "1. TROIS PISTES MÉTIER : pour chacune, le nom du métier puis une "
            "justification courte expliquant en quoi elle correspond au profil "
            "(compétences, contraintes, ce qui est à éviter).\n"
            "2. RESSOURCES POUR SE FORMER : formations, certifications ou "
            "plateformes concrètes adaptées aux pistes proposées.\n"
            "3. PREMIER PAS CONCRET : une seule action simple à réaliser cette "
            "semaine pour avancer.\n\n"
            "Sois concret et concis (adapté à une lecture sur WhatsApp). "
            "Évite le jargon et les emojis."
        ),
        "en": (
            "Here is the person's profile:\n"
            f"{profile}\n\n"
            "Write a tailored career recommendation, structured exactly as "
            "follows:\n\n"
            "1. THREE CAREER PATHS: for each one, the job title then a short "
            "justification explaining why it fits the profile (skills, "
            "constraints, things to avoid).\n"
            "2. RESOURCES TO TRAIN: concrete courses, certifications or "
            "platforms relevant to the suggested paths.\n"
            "3. ONE CONCRETE FIRST STEP: a single simple action to take this "
            "week to move forward.\n\n"
            "Be concrete and concise (suitable for reading on WhatsApp). "
            "Avoid jargon and emojis."
        ),
        "ar": (
            "هذا هو ملف الشخص:\n"
            f"{profile}\n\n"
            "اكتب توصية توجيه مهني مخصصة، منظمة تماما على النحو التالي:\n\n"
            "1. ثلاثة مسارات مهنية: لكل مسار، اسم المهنة ثم تبرير قصير يوضح "
            "سبب ملاءمته للملف (المهارات، القيود، ما يجب تجنبه).\n"
            "2. موارد للتكوين: دورات أو شهادات أو منصات ملموسة مناسبة للمسارات "
            "المقترحة.\n"
            "3. خطوة أولى ملموسة: إجراء بسيط واحد يمكن القيام به هذا الأسبوع "
            "للمضي قدما.\n\n"
            "كن ملموسا وموجزا (مناسبا للقراءة على واتساب). تجنب المصطلحات "
            "المعقدة والرموز التعبيرية."
        ),
    }

    return instructions.get(lang, instructions["fr"])
