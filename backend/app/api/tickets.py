from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import DB, CurrentUser
from app.models import Ticket
from app.schemas import TicketIn, TicketOut, TicketUpdate
from app.services.triage import classify_ticket, draft_reply

router = APIRouter(prefix="/tickets", tags=["tickets"])
STATUSES = {"open", "answered", "escalated", "closed"}


def _own(db: DB, user: CurrentUser, ticket_id: int) -> Ticket:
    t = db.get(Ticket, ticket_id)
    if t is None or t.owner_id != user.id:
        raise HTTPException(404, "Ticket introuvable")
    return t


@router.post("", response_model=TicketOut, status_code=201)
def create(data: TicketIn, db: DB, user: CurrentUser) -> Ticket:
    t = Ticket(owner_id=user.id, subject=data.subject, body=data.body)
    classify_ticket(t)
    db.add(t)
    db.commit()
    return t


@router.post("/{ticket_id}/draft", response_model=TicketOut)
def draft(ticket_id: int, db: DB, user: CurrentUser) -> Ticket:
    """L'IA prépare une réponse sourcée ; si elle ne peut pas, le ticket est escaladé."""
    t = _own(db, user, ticket_id)
    draft_reply(t, user.id)
    db.commit()
    return t


@router.post("/{ticket_id}/approve", response_model=TicketOut)
def approve(ticket_id: int, db: DB, user: CurrentUser) -> Ticket:
    """Validation humaine : seule étape qui marque la réponse comme envoyée."""
    t = _own(db, user, ticket_id)
    if not t.draft_reply:
        raise HTTPException(409, "Aucun brouillon à valider")
    t.status = "answered"
    db.commit()
    return t


@router.get("", response_model=list[TicketOut])
def list_tickets(db: DB, user: CurrentUser) -> list[Ticket]:
    q = select(Ticket).where(Ticket.owner_id == user.id).order_by(Ticket.id.desc())
    return list(db.scalars(q))


@router.get("/{ticket_id}", response_model=TicketOut)
def get(ticket_id: int, db: DB, user: CurrentUser) -> Ticket:
    return _own(db, user, ticket_id)


@router.patch("/{ticket_id}", response_model=TicketOut)
def update(ticket_id: int, data: TicketUpdate, db: DB, user: CurrentUser) -> Ticket:
    t = _own(db, user, ticket_id)
    if data.status is not None:
        if data.status not in STATUSES:
            raise HTTPException(422, "Statut invalide")
        t.status = data.status
    if data.draft_reply is not None:
        t.draft_reply = data.draft_reply
    db.commit()
    return t


@router.delete("/{ticket_id}", status_code=204)
def delete(ticket_id: int, db: DB, user: CurrentUser) -> None:
    db.delete(_own(db, user, ticket_id))
    db.commit()
