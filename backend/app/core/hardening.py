import time
from collections import defaultdict

from fastapi import HTTPException

from app.core.config import Settings, settings

WEAK_MARKERS = ("change-me", "changeme", "dev-only", "secret", "password")


def check_production_settings(s: Settings) -> None:
    """Refuse de démarrer en production avec un secret faible ou par défaut."""
    if s.environment != "prod":
        return
    problems = []
    if len(s.jwt_secret) < 32 or any(m in s.jwt_secret.lower() for m in WEAK_MARKERS):
        problems.append("JWT_SECRET faible ou par défaut (32 caractères aléatoires minimum)")
    if "change-me" in s.database_url.lower():
        problems.append("mot de passe PostgreSQL par défaut dans DATABASE_URL")
    if problems:
        raise RuntimeError("Configuration de production refusée : " + " ; ".join(problems))


class LoginLimiter:
    """Bloque temporairement après trop d'échecs de connexion (anti force brute)."""

    def __init__(self) -> None:
        self._failures: dict[str, list[float]] = defaultdict(list)

    def _recent(self, key: str) -> list[float]:
        cutoff = time.monotonic() - settings.login_block_seconds
        self._failures[key] = [t for t in self._failures[key] if t > cutoff]
        return self._failures[key]

    def check(self, key: str) -> None:
        if len(self._recent(key)) >= settings.login_max_failures:
            raise HTTPException(429, "Trop de tentatives. Réessayez dans quelques minutes.")

    def fail(self, key: str) -> None:
        self._recent(key).append(time.monotonic())

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)


login_limiter = LoginLimiter()
