import os
import subprocess
import sys
from pathlib import Path


def _run(args: list[str], env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args], env={**os.environ, **env}, capture_output=True, text=True
    )


def test_model_trained_via_cli_can_be_reloaded_by_the_api(tmp_path: Path) -> None:
    """Régression : un modèle sauvegardé via `python -m ...` doit se recharger ailleurs."""
    env = {
        "AIFLOW_ARTIFACTS": str(tmp_path),
        "CLASSIFIER_FEATURES": "st",  # pipeline avec fonction d'embedding (le cas fragile)
        "EMBEDDER": "hash",  # sans téléchargement de modèle
    }
    train = _run(["-m", "app.ai.classification.model"], env)
    assert train.returncode == 0, train.stderr
    assert (tmp_path / "classifier-st.joblib").exists()

    code = (
        "from app.ai.classification.model import predict;"
        "print(predict('Je ne peux pas me connecter').category)"
    )
    load = _run(["-c", code], env)
    assert load.returncode == 0, load.stderr
    assert load.stdout.strip() in {
        "facturation", "livraison", "reclamation", "technique", "information"
    }
