from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite://"
    redis_url: str = "redis://redis:6379/0"
    qdrant_url: str = ""  # vide = Qdrant en mémoire (tests)
    environment: str = "dev"  # "prod" active les contrôles de sécurité au démarrage
    jwt_secret: str = "dev-only-change-me-dev-only-change-me"
    login_max_failures: int = 5  # échecs tolérés par e-mail et par adresse IP
    login_block_seconds: int = 300
    jwt_minutes: int = 60
    upload_dir: str = "/tmp/aiflow-uploads"
    max_upload_mb: int = 20
    cors_origins: str = "http://localhost:3000"

    # Embeddings : "hash" (léger, sans modèle) ou "st" (Sentence Transformers, extra `ml`)
    embedder: str = "hash"
    embedding_model: str = "paraphrase-multilingual-MiniLM-L12-v2"

    # Suivi des expériences (MLflow). Vide = désactivé.
    mlflow_tracking_uri: str = ""

    # Compte de démonstration créé au démarrage (jamais en production)
    demo_email: str = ""
    demo_password: str = ""

    # Classifieur : "auto" suit `embedder` ; "st" ou "tfidf" pour forcer
    classifier_features: str = "auto"

    # Recherche
    retrieve_candidates: int = 20
    retrieve_k: int = 4
    min_score: float = 0.20  # réglé avec ai/evaluation/score_sweep.py (embeddings `st`)
    min_confidence: float = 0.35  # en dessous, le ticket part à un humain

    # Génération : "extractive" (sans LLM) ou "openai" (API compatible OpenAI)
    llm_provider: str = "extractive"
    llm_model: str = "gpt-4o-mini"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    price_in_per_mtok: float = 0.15
    price_out_per_mtok: float = 0.60


settings = Settings()
