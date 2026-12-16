from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite://"
    redis_url: str = "redis://redis:6379/0"
    qdrant_url: str = ""  # vide = Qdrant en mémoire (tests)
    jwt_secret: str = "dev-only-change-me"
    jwt_minutes: int = 60
    upload_dir: str = "/tmp/aiflow-uploads"
    max_upload_mb: int = 20


settings = Settings()
