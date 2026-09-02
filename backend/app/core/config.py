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

    # --- Fresh-job finder (Phase 4) ---
    JOBFINDER_RECENCY_DAYS: int = int(os.getenv("JOBFINDER_RECENCY_DAYS", "2"))
    JOBFINDER_MATCH_THRESHOLD: int = int(os.getenv("JOBFINDER_MATCH_THRESHOLD", "3"))
    JOBFINDER_CV_CAP: int = int(os.getenv("JOBFINDER_CV_CAP", "15"))
    ADZUNA_APP_ID: str = os.getenv("ADZUNA_APP_ID", "")
    ADZUNA_APP_KEY: str = os.getenv("ADZUNA_APP_KEY", "")
    ADZUNA_COUNTRY: str = os.getenv("ADZUNA_COUNTRY", "in")  # 'in' = India; adapter also does a remote pass

    # Location filter: anywhere in India + any Remote. Comma-sep override via env.
    JOBFINDER_LOCATIONS: list = [
        t.strip().lower() for t in os.getenv(
            "JOBFINDER_LOCATIONS",
            "remote,worldwide,anywhere,distributed,india,noida,gurgaon,gurugram,delhi,ncr,"
            "bengaluru,bangalore,hyderabad,pune,mumbai,chennai,kolkata,ahmedabad,jaipur,"
            "uttar pradesh,haryana,karnataka,telangana,maharashtra,tamil nadu,gujarat",
        ).split(",") if t.strip()
    ]

@lru_cache
def get_settings() -> Settings:
    return Settings()
