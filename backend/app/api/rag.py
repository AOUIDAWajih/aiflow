from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.ai.rag import pipeline
from app.api.deps import DB, CurrentUser
from app.core.metrics import LLM_COST, RAG_LATENCY, RAG_QUESTIONS
from app.models import QueryLog

router = APIRouter(prefix="/rag", tags=["rag"])


class AskIn(BaseModel):
    question: str = Field(min_length=3, max_length=2000)


class CitationOut(BaseModel):
    n: int
    document_id: int
    filename: str
    chunk_index: int
    score: float
    text: str


class AskOut(BaseModel):
    answer: str
    answered: bool
    citations: list[CitationOut]
    latency_ms: float
    cost_usd: float


@router.post("/ask", response_model=AskOut)
def ask(data: AskIn, db: DB, user: CurrentUser) -> AskOut:
    res = pipeline.ask(user.id, data.question)
    RAG_QUESTIONS.labels(str(res.answered).lower()).inc()
    RAG_LATENCY.observe(res.latency_ms / 1000)
    LLM_COST.inc(res.generation.cost_usd)
    db.add(
        QueryLog(
            owner_id=user.id,
            question=data.question,
            answered=res.answered,
            top_score=res.citations[0].score if res.citations else 0.0,
            latency_ms=res.latency_ms,
            cost_usd=res.generation.cost_usd,
        )
    )
    db.commit()
    return AskOut(
        answer=res.answer,
        answered=res.answered,
        citations=[
            CitationOut(
                n=i,
                document_id=h.document_id,
                filename=h.filename,
                chunk_index=h.chunk_index,
                score=h.score,
                text=h.text,
            )
            for i, h in enumerate(res.citations, start=1)
        ],
        latency_ms=round(res.latency_ms, 1),
        cost_usd=res.generation.cost_usd,
    )
