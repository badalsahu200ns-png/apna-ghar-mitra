import os
import secrets
from pathlib import Path
from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

INSECURE_SECRET_VALUES = {
    "",
    "changeme",
    "secret",
    "dev-local-session-secret-change-in-production",
    "replace-with-random-secret",
}
_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(32)


class Settings(BaseSettings):
    APP_NAME: str = "Apna Ghar Mitra"
    APP_ENV: str = "development"
    DEBUG: bool = False
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 8000
    DATABASE_URL: str = f"sqlite:///{(DATA_DIR / 'apna_ghar_mitra.db').as_posix()}"
    TIMEZONE: str = "Asia/Kolkata"
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173,http://127.0.0.1:3000"
    REQUIRE_AUTH: bool = True
    AUTH_SECRET_KEY: str = ""
    ACCESS_TOKEN_TTL_SECONDS: int = 28800
    DEMO_USER_PASSWORD: Optional[str] = None
    INITIAL_ADMIN_USERNAME: Optional[str] = None
    INITIAL_ADMIN_PASSWORD: Optional[str] = None
    ENABLE_NEURAL_TTS: bool = True
    TTS_PRELOAD_ON_STARTUP: bool = False
    TTS_DEVICE: str = "cpu"
    TTS_MODEL_REPO: str = "hexgrad/Kokoro-82M"
    TTS_DEFAULT_EN_VOICE: str = "af_heart"
    TTS_DEFAULT_HI_VOICE: str = "hf_alpha"
    TTS_MAX_CHARS: int = 2000
    ENABLE_LLM_ADAPTER: bool = False
    LLM_PROVIDER: str = "none"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.strip().lower() == "production"

    @property
    def auth_enforced(self) -> bool:
        return self.REQUIRE_AUTH or self.is_production

    @property
    def effective_auth_secret(self) -> str:
        key = (self.AUTH_SECRET_KEY or "").strip()
        if key:
            return key
        if self.is_production:
            raise RuntimeError("AUTH_SECRET_KEY environment variable is required in production.")
        return _EPHEMERAL_DEV_SECRET

    def validate_production_security(self) -> None:
        """Fail fast on startup if production security configuration is missing or weak."""
        if not self.is_production:
            return
        key = (self.AUTH_SECRET_KEY or "").strip()
        if key in INSECURE_SECRET_VALUES or len(key) < 32:
            raise RuntimeError(
                "Production startup aborted: AUTH_SECRET_KEY must be set via environment variable "
                "and be at least 32 characters of high-entropy random data."
            )
        if self.DEBUG:
            raise RuntimeError("Production startup aborted: DEBUG must be false when APP_ENV=production.")
        if "*" in self.cors_origins_list:
            raise RuntimeError("Production startup aborted: wildcard '*' is forbidden in CORS_ORIGINS.")

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


settings = Settings()
