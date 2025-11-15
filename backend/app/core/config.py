import os
from functools import lru_cache

class Settings:
    PROJECT_NAME: str = "JobAgent Backend"
    API_PREFIX: str = "/api"

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:postgres@jobagent-db:5432/jobagent"
    )

    BACKEND_CORS_ORIGINS = [
        os.getenv("FRONTEND_ORIGIN", "http://localhost:3000"),
    ]

    SCHEDULER_INTERVAL_SECONDS: int = int(
        os.getenv("SCHEDULER_INTERVAL_SECONDS")
        or str(int(os.getenv("SCHEDULER_INTERVAL_MINUTES", "5")) * 60)
    )

    EMAIL_NOTIFICATIONS_ENABLED: bool = os.getenv("EMAIL_NOTIFICATIONS_ENABLED", "false").lower() == "true"
    EMAIL_SMTP_HOST: str = os.getenv("EMAIL_SMTP_HOST", "")
    EMAIL_SMTP_PORT: int = int(os.getenv("EMAIL_SMTP_PORT", "587"))
    EMAIL_SMTP_USERNAME: str = os.getenv("EMAIL_SMTP_USERNAME", "")
    EMAIL_SMTP_PASSWORD: str = os.getenv("EMAIL_SMTP_PASSWORD", "")
    EMAIL_FROM_ADDRESS: str = os.getenv("EMAIL_FROM_ADDRESS", "")
    EMAIL_TO_ADDRESSES = [
        addr.strip()
        for addr in os.getenv("EMAIL_TO_ADDRESSES", "").split(",")
        if addr.strip()
    ]
    EMAIL_USE_TLS: bool = os.getenv("EMAIL_USE_TLS", "true").lower() != "false"

@lru_cache
def get_settings() -> Settings:
    return Settings()
