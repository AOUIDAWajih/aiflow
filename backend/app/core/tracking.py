"""Suivi des expériences avec MLflow (optionnel).

Actif seulement si MLFLOW_TRACKING_URI est défini : sinon chaque appel ne fait rien, pour que les
tests et la CI n'aient besoin d'aucun serveur.
"""

import logging
from collections.abc import Mapping
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)


def log_run(
    experiment: str,
    run_name: str,
    params: Mapping[str, object],
    metrics: Mapping[str, float],
    artifacts: list[Path] | None = None,
) -> str | None:
    """Enregistre une exécution. Renvoie son identifiant, ou None si le suivi est désactivé."""
    if not settings.mlflow_tracking_uri:
        return None
    try:
        import mlflow

        mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
        mlflow.set_experiment(experiment)
        with mlflow.start_run(run_name=run_name) as run:
            mlflow.log_params({k: str(v) for k, v in params.items()})
            mlflow.log_metrics({k: float(v) for k, v in metrics.items()})
            for path in artifacts or []:
                if path.exists():
                    mlflow.log_artifact(str(path))
            return str(run.info.run_id)
    except Exception as exc:  # le suivi ne doit jamais faire échouer une évaluation
        logger.warning("MLflow indisponible, exécution non enregistrée : %s", exc)
        return None
