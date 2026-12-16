"""Compte de démonstration : permet de tester l'application sans s'inscrire.

Créé au démarrage seulement si DEMO_EMAIL et DEMO_PASSWORD sont définis et que
l'environnement n'est pas « prod ». Idempotent : ne recrée rien s'il existe déjà.
"""

import logging

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.ai.evaluation.corpus import DOCUMENTS
from app.core.config import Settings
from app.core.security import hash_password
from app.models import Document, Ticket, User
from app.services.indexing import index_document
from app.services.triage import classify_ticket, draft_reply

log = logging.getLogger("aiflow.seed")

DEMO_TICKETS = [
    (
        "Où est mon colis ?",
        "Bonjour, ma commande est partie il y a 5 jours et je n'ai toujours rien reçu.",
    ),
    ("Remboursement", "Je voudrais retourner mon article, comment obtenir l'étiquette de retour ?"),
    (
        "Double débit",
        "Mon compte a été débité deux fois pour la même commande, c'est inadmissible !",
    ),
    ("Mot de passe", "Je n'arrive plus à me connecter, le lien de réinitialisation ne marche pas."),
    ("Question de garantie", "Mon appareil ne s'allume plus après 14 mois, est-il couvert ?"),
]


def seed_demo(db: Session, s: Settings) -> bool:
    """Retourne True si le compte a été créé ou complété."""
    if not (s.demo_email and s.demo_password) or s.environment == "prod":
        return False
    email = s.demo_email.lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, password_hash=hash_password(s.demo_password))
        db.add(user)
        db.commit()
    has_docs = db.scalar(
        select(func.count()).select_from(Document).where(Document.owner_id == user.id)
    )
    if has_docs:
        return False
    for name, text in DOCUMENTS.items():
        kind = "txt"
        doc = Document(owner_id=user.id, filename=name, kind=kind)
        db.add(doc)
        db.commit()
        index_document(db, doc, text.encode())
    for subject, body in DEMO_TICKETS:
        t = Ticket(owner_id=user.id, subject=subject, body=body)
        classify_ticket(t)
        db.add(t)
        db.commit()
        draft_reply(t, user.id)
        db.commit()
    log.info("Compte de démonstration prêt : %s", email)
    return True
