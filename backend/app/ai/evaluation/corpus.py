"""Corpus d'évaluation du RAG : documents fictifs d'une boutique en ligne + questions annotées.

Chaque question porte `span` : un extrait que doit contenir le passage pertinent.
Les questions sont reformulées (peu de mots communs avec la source) pour ne pas être triviales.
"""

DOCUMENTS: dict[str, str] = {
    "livraison.txt": (
        "Livraison standard : les commandes sont expédiées sous 24 heures et livrées en 3 jours "
        "ouvrés en France métropolitaine. La livraison express en 24 heures coûte 9,90 euros. "
        "Les frais de port sont offerts à partir de 50 euros d'achat. "
        "Nous livrons aussi en Belgique, au Luxembourg et en Suisse avec un délai de 5 à 7 jours. "
        "En cas d'absence, le transporteur dépose un avis et le colis reste 10 jours au point relais. "
        "Le numéro de suivi est envoyé par e-mail dès l'expédition de la commande."
    ),
    "retours.txt": (
        "Retours : vous disposez de 30 jours après réception pour retourner un article non porté et "
        "dans son emballage d'origine. L'étiquette de retour est gratuite et téléchargeable depuis "
        "votre espace client. Le remboursement est effectué sous 5 jours ouvrés après réception du "
        "colis, sur le moyen de paiement utilisé. Les articles personnalisés ne sont ni repris ni "
        "échangés. Pour un échange de taille, créez une nouvelle commande et demandez le "
        "remboursement de la première."
    ),
    "paiement.txt": (
        "Paiement : nous acceptons les cartes Visa, Mastercard, le paiement via PayPal et le virement "
        "bancaire. Le paiement en trois fois sans frais est possible pour un panier de plus de "
        "100 euros. Chaque transaction est sécurisée par authentification 3D Secure. La facture est "
        "disponible au format PDF dans votre espace client dès l'expédition. En cas de double "
        "débit, le doublon est annulé automatiquement sous 7 jours. Les codes promotionnels ne sont "
        "pas cumulables entre eux."
    ),
    "garantie_et_support.txt": (
        "Garantie : tous nos appareils électriques bénéficient d'une garantie de 24 mois pièces et "
        "main-d'oeuvre. Elle ne couvre pas les dommages liés à une chute ou à l'humidité. "
        "Support client : notre équipe répond du lundi au vendredi de 9 heures à 18 heures, par "
        "e-mail et par chat, avec une réponse sous 24 heures. Le service technique est joignable par "
        "téléphone le samedi matin uniquement. Pour réinitialiser votre mot de passe, cliquez sur "
        "le lien « mot de passe oublié » ; le lien reçu par e-mail expire au bout de 30 minutes."
    ),
    "fidelite.txt": (
        "Programme de fidélité : vous gagnez 1 point par euro dépensé. Chaque tranche de 100 points "
        "donne droit à un bon d'achat de 5 euros. Les points sont valables 12 mois à compter de leur "
        "obtention. Les clients Premium gagnent le double de points et bénéficient de la livraison "
        "express gratuite. L'abonnement Premium coûte 29 euros par an. Les points ne sont pas "
        "attribués sur les frais de port ni sur les cartes cadeaux."
    ),
}

# (question, extrait attendu dans le passage pertinent)
QUESTIONS: list[tuple[str, str]] = [
    ("En combien de temps vais-je recevoir mon colis en métropole ?", "3 jours ouvrés"),
    ("Combien coûte l'envoi le plus rapide ?", "9,90 euros"),
    ("À partir de quel montant ne paie-t-on plus l'expédition ?", "50 euros d'achat"),
    ("Expédiez-vous vers la Suisse ?", "Belgique, au Luxembourg et en Suisse"),
    ("Je n'étais pas là à la réception, combien de temps mon paquet est-il conservé ?", "10 jours au point relais"),
    ("Comment suivre mon envoi ?", "numéro de suivi"),
    ("Jusqu'à quand puis-je renvoyer un vêtement ?", "30 jours après réception"),
    ("Dois-je payer pour renvoyer ma commande ?", "étiquette de retour est gratuite"),
    ("Sous quel délai suis-je recrédité après un retour ?", "5 jours ouvrés après réception"),
    ("Puis-je échanger un produit gravé à mon nom ?", "personnalisés ne sont ni repris"),
    ("Comment changer de pointure ?", "nouvelle commande"),
    ("Quels moyens de règlement acceptez-vous ?", "Visa, Mastercard"),
    ("Peut-on régler en plusieurs fois ?", "trois fois sans frais"),
    ("Où trouver mon justificatif d'achat ?", "format PDF"),
    ("J'ai été débité deux fois, que se passe-t-il ?", "doublon est annulé"),
    ("Peut-on utiliser deux coupons de réduction ensemble ?", "pas cumulables"),
    ("Quelle est la durée de couverture de mon aspirateur ?", "garantie de 24 mois"),
    ("Ma tablette est tombée, est-elle prise en charge ?", "chute ou à l'humidité"),
    ("Quels sont les horaires pour vous joindre ?", "lundi au vendredi"),
    ("Puis-je téléphoner au service technique ?", "samedi matin"),
    ("Le lien pour changer de mot de passe ne marche plus", "expire au bout de 30 minutes"),
    ("Combien de points gagne-t-on pour chaque euro dépensé ?", "1 point par euro"),
    ("Quelle est la valeur d'un bon de fidélité ?", "bon d'achat de 5 euros"),
    ("Mes points ont-ils une date limite ?", "12 mois"),
]

# Questions sans réponse dans le corpus : le système doit s'abstenir.
OFF_TOPIC: list[str] = [
    "Quelle est la capitale du Japon ?",
    "Comment cuire un risotto aux champignons ?",
    "Qui a gagné la coupe du monde en 2018 ?",
    "Expliquez-moi la théorie de la relativité.",
    "Quel temps fera-t-il demain à Lyon ?",
    "Pouvez-vous me recommander un bon film de science-fiction ?",
]
