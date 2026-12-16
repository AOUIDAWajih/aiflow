"""Jeux de données de classification.

- `generate_training_set` : tickets SYNTHÉTIQUES générés par gabarits (entraînement uniquement).
- `EVAL_SET` : 40 messages écrits à la main, vocabulaire distinct des gabarits (évaluation).
"""

import random
from typing import TypedDict

CATEGORIES = ["facturation", "livraison", "reclamation", "technique", "information"]


class Sample(TypedDict):
    text: str
    category: str
    sentiment: str  # negatif | neutre | positif
    priority: str  # urgent | normal


CORE: dict[str, list[str]] = {
    "facturation": [
        "Je constate un prélèvement en double sur ma facture",
        "Le montant de ma facture ne correspond pas à mon abonnement",
        "Je n'ai pas reçu ma facture du mois dernier",
        "Pouvez-vous m'envoyer un justificatif de paiement",
        "Mon remboursement n'est toujours pas arrivé sur mon compte",
        "On m'a facturé des frais que je ne comprends pas",
        "Le code promo n'a pas été déduit du total payé",
        "Je souhaite changer le moyen de paiement de mon abonnement",
    ],
    "livraison": [
        "Mon colis n'est toujours pas arrivé",
        "Le suivi de ma commande n'a pas bougé depuis plusieurs jours",
        "Le livreur est passé sans sonner et a repartis avec mon colis",
        "Je voudrais modifier l'adresse de livraison de ma commande",
        "Ma commande est indiquée comme livrée mais je n'ai rien reçu",
        "Quand ma commande sera-t-elle expédiée",
        "Le transporteur a laissé le colis chez un voisin que je ne connais pas",
        "Il manque un article dans mon colis",
    ],
    "reclamation": [
        "Le produit reçu est cassé",
        "L'article ne correspond pas à la description du site",
        "Le service client ne répond jamais à mes messages",
        "Je veux déposer une réclamation officielle",
        "La qualité du produit est très en dessous de ce qui était annoncé",
        "J'ai été mal reçu par votre conseiller au téléphone",
        "Je demande le retour et l'échange de cet article défectueux",
        "Le produit est arrivé abîmé et incomplet",
    ],
    "technique": [
        "Je n'arrive pas à me connecter à mon compte",
        "L'application plante dès que j'ouvre la page de paiement",
        "Le mot de passe réinitialisé ne fonctionne pas",
        "Le site affiche une erreur 500 à chaque tentative",
        "Je ne reçois pas le code de vérification par SMS",
        "L'export de mes données ne se télécharge pas",
        "La synchronisation avec mon téléphone ne marche plus",
        "Le bouton de validation ne répond pas sur mon navigateur",
    ],
    "information": [
        "Quels sont vos horaires d'ouverture",
        "Proposez-vous la livraison à l'étranger",
        "Quelle est la durée de la garantie sur vos produits",
        "Comment fonctionne votre programme de fidélité",
        "Avez-vous ce modèle en stock dans une autre couleur",
        "Pouvez-vous me renseigner sur la procédure de retour",
        "Est-ce que le produit est compatible avec mon ancien modèle",
        "Où se trouve votre magasin le plus proche",
    ],
}
OPEN = ["Bonjour,", "Bonsoir,", "Salut,", "", "Madame, Monsieur,", "Bonjour l'équipe,"]
NEG = [
    "C'est inadmissible.",
    "Je suis très déçu du service.",
    "Je suis vraiment mécontent.",
    "C'est la deuxième fois que ça arrive.",
    "Cela commence à m'agacer sérieusement.",
]
POS = [
    "Merci beaucoup pour votre aide.",
    "Je suis par ailleurs ravi de mes précédents achats.",
    "Votre équipe est toujours très sympathique.",
    "Merci d'avance, bonne journée.",
]
NEUTRAL = ["Merci de me répondre.", "Cordialement.", "Dans l'attente de votre retour.", ""]
URGENT = [
    "C'est urgent.",
    "J'ai besoin d'une réponse aujourd'hui.",
    "Merci de traiter ma demande en priorité.",
    "C'est très urgent, l'événement est demain.",
    "Réponse immédiate demandée.",
]


def generate_training_set(n: int = 1600, seed: int = 7) -> list[Sample]:
    rng = random.Random(seed)
    out: list[Sample] = []
    for _ in range(n):
        category = rng.choice(CATEGORIES)
        core = rng.choice(CORE[category])
        sentiment = rng.choices(["negatif", "neutre", "positif"], [0.4, 0.4, 0.2])[0]
        tail = rng.choice({"negatif": NEG, "neutre": NEUTRAL, "positif": POS}[sentiment])
        urgent = rng.random() < 0.25
        parts = [rng.choice(OPEN), core + ".", tail]
        if urgent:
            parts.insert(rng.randint(1, 3), rng.choice(URGENT))
        text = " ".join(p for p in parts if p)
        out.append(
            {
                "text": text,
                "category": category,
                "sentiment": sentiment,
                "priority": "urgent" if urgent else "normal",
            }
        )
    return out


def _s(text: str, category: str, sentiment: str, priority: str = "normal") -> Sample:
    return {"text": text, "category": category, "sentiment": sentiment, "priority": priority}


# Écrits à la main, indépendamment des gabarits ci-dessus.
EVAL_SET: list[Sample] = [
    _s("Ma carte a été débitée deux fois pour la même commande, rectifiez ça.", "facturation", "negatif"),
    _s("Où puis-je télécharger la facture de mon achat d'avril ?", "facturation", "neutre"),
    _s("Le tarif appliqué est plus élevé que celui affiché lors de ma souscription.", "facturation", "negatif"),
    _s("Je vous remercie pour le remboursement reçu ce matin, tout est en ordre.", "facturation", "positif"),
    _s("Prélèvement injustifié sur mon compte bancaire, j'exige une régularisation immédiate !", "facturation", "negatif", "urgent"),
    _s("Pouvez-vous me confirmer que mon règlement par virement a bien été enregistré ?", "facturation", "neutre"),
    _s("Aucune trace de mon avoir alors qu'on me l'avait promis il y a trois semaines.", "facturation", "negatif"),
    _s("Mon colis est bloqué depuis une semaine au centre de tri.", "livraison", "negatif"),
    _s("À quelle date vais-je recevoir mon canapé ?", "livraison", "neutre"),
    _s("Super, la commande est arrivée en avance, bravo à vos équipes.", "livraison", "positif"),
    _s("Le coursier a déposé mon paquet devant la porte sous la pluie, il est trempé.", "livraison", "negatif"),
    _s("Cadeau d'anniversaire attendu demain matin, le colis n'est pas là, besoin d'aide en urgence.", "livraison", "negatif", "urgent"),
    _s("Puis-je choisir un point relais plutôt qu'une livraison à domicile ?", "livraison", "neutre"),
    _s("Le suivi indique une tentative de livraison alors que j'étais chez moi toute la journée.", "livraison", "negatif"),
    _s("La veste reçue présente une déchirure à la manche, c'est honteux.", "reclamation", "negatif"),
    _s("Je souhaite formuler une plainte concernant le comportement d'un de vos agents.", "reclamation", "negatif"),
    _s("L'écran livré est rayé, merci de me proposer un échange.", "reclamation", "neutre"),
    _s("Votre produit ne tient pas ses promesses, je demande un geste commercial.", "reclamation", "negatif"),
    _s("Malgré trois relances, personne ne m'a rappelé suite à ma plainte.", "reclamation", "negatif"),
    _s("Article non conforme à la photo : la couleur n'a rien à voir.", "reclamation", "negatif"),
    _s("Je suis satisfait du geste commercial proposé, merci d'avoir traité mon problème.", "reclamation", "positif"),
    _s("Impossible de m'identifier, la page tourne indéfiniment.", "technique", "negatif"),
    _s("L'application se ferme toute seule après la mise à jour.", "technique", "negatif"),
    _s("Comment réinitialiser mon mot de passe, le lien reçu est expiré ?", "technique", "neutre"),
    _s("Le service est en panne depuis ce matin, toute mon équipe est bloquée, c'est critique !", "technique", "negatif", "urgent"),
    _s("Ma connexion fonctionne enfin, merci pour le correctif rapide.", "technique", "positif"),
    _s("Je reçois une erreur lors de l'import de mon fichier Excel.", "technique", "neutre"),
    _s("Les notifications push n'arrivent plus sur mon Android.", "technique", "negatif"),
    _s("Quelles sont les différences entre vos formules Standard et Premium ?", "information", "neutre"),
    _s("Vendez-vous des cartes cadeaux et jusqu'à quelle date sont-elles valables ?", "information", "neutre"),
    _s("Merci pour ces explications très claires sur le fonctionnement des points.", "information", "positif"),
    _s("Existe-t-il une version de l'application pour tablette ?", "information", "neutre"),
    _s("Quel est le délai habituel pour un retour de produit ?", "information", "neutre"),
    _s("Pourriez-vous m'indiquer si vous êtes ouverts le dimanche ?", "information", "neutre"),
    _s("Cet article est-il disponible en taille 42 ?", "information", "neutre"),
    _s("Pas de réponse à ma question sur la composition du produit, c'est dommage.", "information", "negatif"),
    _s("Merci pour la livraison rapide, le produit est parfait.", "livraison", "positif"),
    _s("J'ai été facturé après avoir résilié, c'est scandaleux, réglez ça avant demain.", "facturation", "negatif", "urgent"),
    _s("Impossible de payer en ligne, le paiement est refusé à chaque essai.", "technique", "negatif"),
    _s("Pouvez-vous m'expliquer comment fonctionne le parrainage ?", "information", "neutre"),
]
