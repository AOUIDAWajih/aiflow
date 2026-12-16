from app.ai.classification.model import predict
from app.ai.rag import pipeline
from app.core.config import settings
from app.core.metrics import TICKETS_ESCALATED
from app.models import Ticket


def classify_ticket(ticket: Ticket) -> None:
    p = predict(f"{ticket.subject}. {ticket.body}")
    ticket.category, ticket.sentiment, ticket.priority = p.category, p.sentiment, p.priority
    ticket.confidence = p.confidence


def needs_human(ticket: Ticket, answered: bool) -> bool:
    """Un humain reprend la main si l'IA n'a pas de réponse sourcée, doute ou si c'est sensible."""
    low_confidence = (ticket.confidence or 0.0) < settings.min_confidence
    angry_urgent = ticket.priority == "urgent" and ticket.sentiment == "negatif"
    return (not answered) or low_confidence or angry_urgent or ticket.category == "reclamation"


def draft_reply(ticket: Ticket, owner_id: int) -> bool:
    """Prépare un brouillon via le RAG. Ne l'envoie jamais : validation humaine obligatoire."""
    res = pipeline.ask(owner_id, f"{ticket.subject}. {ticket.body}")
    if needs_human(ticket, res.answered):
        TICKETS_ESCALATED.inc()
        ticket.status = "escalated"
        ticket.draft_reply = res.answer if res.answered else None
        return False
    ticket.draft_reply = res.answer
    ticket.status = "open"
    return True
