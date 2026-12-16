from collections import Counter

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DB, CurrentUser
from app.models import Document, QueryLog, Ticket

router = APIRouter(prefix="/stats", tags=["stats"])


def _p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return round(ordered[min(len(ordered) - 1, int(0.95 * (len(ordered) - 1) + 0.5))], 1)


@router.get("")
def stats(db: DB, user: CurrentUser) -> dict[str, object]:
    tickets = list(db.scalars(select(Ticket).where(Ticket.owner_id == user.id)))
    docs = list(db.scalars(select(Document).where(Document.owner_id == user.id)))
    logs = list(db.scalars(select(QueryLog).where(QueryLog.owner_id == user.id)))
    n = len(tickets)
    escalated = sum(1 for t in tickets if t.status == "escalated")
    answered = sum(1 for q in logs if q.answered)
    return {
        "tickets": {
            "total": n,
            "by_category": dict(Counter(t.category or "inconnu" for t in tickets)),
            "by_status": dict(Counter(t.status for t in tickets)),
            "by_sentiment": dict(Counter(t.sentiment or "inconnu" for t in tickets)),
            "by_priority": dict(Counter(t.priority or "inconnu" for t in tickets)),
            "escalation_rate": round(escalated / n, 3) if n else 0.0,
        },
        "documents": {"total": len(docs), "chunks": sum(d.chunks for d in docs)},
        "rag": {
            "questions": len(logs),
            "answer_rate": round(answered / len(logs), 3) if logs else 0.0,
            "latency_ms_p95": _p95([q.latency_ms for q in logs]),
            "cost_usd_total": round(sum(q.cost_usd for q in logs), 6),
            "cost_usd_per_question": round(sum(q.cost_usd for q in logs) / len(logs), 6)
            if logs
            else 0.0,
        },
    }
