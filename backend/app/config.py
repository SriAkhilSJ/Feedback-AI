import os
from typing import List
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load .env if present
load_dotenv()


class Settings(BaseSettings):
    APP_NAME: str = "AI Feedback Intelligence System"
    VERSION: str = "1.1.0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    PORT: int = int(os.getenv("PORT", "8000"))

    # CORS
    # Kept as a plain string: a List[str] field makes pydantic-settings try to
    # JSON-decode the env var, which raises at import time for the usual
    # comma-separated form. Use `allowed_origins` for the parsed list.
    ALLOWED_ORIGINS: str = os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000",
    )

    @property
    def allowed_origins(self) -> List[str]:
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",") if origin.strip()]

    # Supabase Configuration
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "")
    SUPABASE_KEY: str = os.getenv("SUPABASE_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    SUPABASE_JWT_SECRET: str = os.getenv("SUPABASE_JWT_SECRET", "")

    # Analysis provider Configuration (BR4.1: the provider is chosen by
    # configuration, not code — gemini and openai share one client)
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "")
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", "")
    # The public form's own settings. The salt and the trust flag are required by
    # the route; their absence is a 503 and a degraded /health, never a fallback.
    PUBLIC_RATE_LIMIT_SALT: str = os.getenv("PUBLIC_RATE_LIMIT_SALT", "")
    PUBLIC_RATE_LIMIT_PER_HOUR: int = int(os.getenv("PUBLIC_RATE_LIMIT_PER_HOUR", "5"))
    PUBLIC_PROBE_LIMIT_PER_HOUR: int = int(os.getenv("PUBLIC_PROBE_LIMIT_PER_HOUR", "60"))
    TRUST_PROXY_HEADERS: str = os.getenv("TRUST_PROXY_HEADERS", "")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")

    # Named thresholds and limits. Services read these instead of carrying
    # magic numbers (RR: provider timeouts, stall window, sentiment band).
    LLM_CONNECT_TIMEOUT_SECONDS: int = int(os.getenv("LLM_CONNECT_TIMEOUT_SECONDS", "30"))
    LLM_READ_TIMEOUT_SECONDS: int = int(os.getenv("LLM_READ_TIMEOUT_SECONDS", "60"))
    LLM_RETRY_BACKOFF_SECONDS: float = float(os.getenv("LLM_RETRY_BACKOFF_SECONDS", "2.0"))
    SENTIMENT_BAND: float = float(os.getenv("SENTIMENT_BAND", "0.05"))
    THEME_MIN_MENTIONS: int = int(os.getenv("THEME_MIN_MENTIONS", "2"))
    RUN_STALL_MINUTES: int = int(os.getenv("RUN_STALL_MINUTES", "15"))
    RUN_COLD_START_SECONDS: int = int(os.getenv("RUN_COLD_START_SECONDS", "5"))
    ANALYSIS_BATCH_SIZE: int = int(os.getenv("ANALYSIS_BATCH_SIZE", "20"))

    # Input bounds validated at the API boundary
    MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "50"))
    MAX_TOTAL_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_TOTAL_UPLOAD_SIZE_MB", "150"))
    MAX_FEEDBACK_TEXT_CHARS: int = int(os.getenv("MAX_FEEDBACK_TEXT_CHARS", "5000"))
    MAX_WORKSPACE_NAME_CHARS: int = int(os.getenv("MAX_WORKSPACE_NAME_CHARS", "120"))
    FEEDBACK_PAGE_SIZE_DEFAULT: int = int(os.getenv("FEEDBACK_PAGE_SIZE_DEFAULT", "50"))
    FEEDBACK_PAGE_SIZE_MAX: int = int(os.getenv("FEEDBACK_PAGE_SIZE_MAX", "200"))

    # The export's two numbers. Both have working defaults, so unlike U2's salt
    # their absence does not make a route dead and `/health` does not report them
    # (NFR-O5). `EXPORT_MAX_RECORDS` is the ceiling that turns "as many as you have"
    # into "as many as we agreed"; `EXPORT_PAGE_ROWS` is the memory, and it is the
    # page — not the ceiling — that keeps resident cost flat (NFR-SC1, NFR-SC2).
    EXPORT_PAGE_ROWS: int = int(os.getenv("EXPORT_PAGE_ROWS", "200"))
    EXPORT_MAX_RECORDS: int = int(os.getenv("EXPORT_MAX_RECORDS", "50000"))

    class Config:
        case_sensitive = True
        extra = "ignore"


settings = Settings()
