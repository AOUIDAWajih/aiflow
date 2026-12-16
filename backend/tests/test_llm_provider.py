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
