from typing import Any

import httpx
import pytest

from app.ai.generation import llm
from app.core.config import settings


class FakeResponse:
    def __init__(self, payload: dict[str, Any]) -> None:
        self._payload = payload

    def raise_for_status(self) -> None: ...

    def json(self) -> dict[str, Any]:
        return self._payload


def _patch(monkeypatch: pytest.MonkeyPatch, payload: dict[str, Any]) -> dict[str, Any]:
    seen: dict[str, Any] = {}

    def fake_post(url: str, **kwargs: Any) -> FakeResponse:
        seen["url"], seen["json"] = url, kwargs["json"]
        return FakeResponse(payload)

    monkeypatch.setattr(httpx, "post", fake_post)
    monkeypatch.setattr(settings, "llm_provider", "openai")
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")
    return seen


def test_openrouter_uses_real_cost_and_requests_usage(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "openai_base_url", "https://openrouter.ai/api/v1")
    seen = _patch(
        monkeypatch,
        {
            "choices": [{"message": {"content": "Livraison en 3 jours [1]."}}],
            "usage": {"prompt_tokens": 120, "completion_tokens": 20, "cost": 0.00042},
        },
    )
    out = llm.generate("Délai ?", ["Livraison en 3 jours."])
    assert out.text == "Livraison en 3 jours [1]."
    assert out.cost_usd == 0.00042
    assert seen["url"].startswith("https://openrouter.ai/api/v1")
    assert seen["json"]["usage"] == {"include": True}


def test_llm_outage_degrades_to_extractive_answer(monkeypatch: pytest.MonkeyPatch) -> None:
    """Crédit épuisé (402) ou panne : pas d'erreur 500, réponse sans LLM."""

    def boom(url: str, **kwargs: Any) -> None:
        request = httpx.Request("POST", url)
        raise httpx.HTTPStatusError(
            "402 Payment Required", request=request, response=httpx.Response(402, request=request)
        )

    monkeypatch.setattr(httpx, "post", boom)
    monkeypatch.setattr(settings, "llm_provider", "openai")
    monkeypatch.setattr(settings, "openai_api_key", "sk-test")
    out = llm.generate("frais de port ?", ["Les frais de port sont offerts dès 50 euros."])
    assert "50 euros" in out.text and out.cost_usd == 0.0


def test_llm_saying_it_does_not_know_counts_as_abstention(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.ai.rag import pipeline, store

    store.reset_client()
    monkeypatch.setattr(settings, "qdrant_url", "")
    monkeypatch.setattr(settings, "embedder", "hash")
    monkeypatch.setattr(settings, "min_score", 0.0)
    store.add_chunks(1, 1, "faq.txt", ["Les frais de port sont offerts dès 50 euros."])
    _patch(monkeypatch, {"choices": [{"message": {"content": llm.NO_ANSWER}}], "usage": {}})
    res = pipeline.ask(1, "frais de port")
    assert res.answered is False
    assert res.answer == pipeline.NOT_FOUND


def test_cost_is_estimated_when_provider_gives_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "openai_base_url", "https://api.openai.com/v1")
    seen = _patch(
        monkeypatch,
        {
            "choices": [{"message": {"content": "ok [1]"}}],
            "usage": {"prompt_tokens": 1_000_000, "completion_tokens": 0},
        },
    )
    out = llm.generate("Q ?", ["passage"])
    assert out.cost_usd == pytest.approx(settings.price_in_per_mtok)
    assert "usage" not in seen["json"]  # champ réservé à OpenRouter
