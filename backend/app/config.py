"""Environment-based application configuration.

Course: BBAT104 - Fundamentals of TQM
Quality Goal: Q05 - Reduce Response Time
"""

import os
from typing import List, Optional
from pydantic import BaseModel


class Settings(BaseModel):
    """Centralized configuration loaded from environment with safe defaults."""
    app_name: str = os.getenv("APP_NAME", "Hostel Management System Web App")
    app_env: str = os.getenv("APP_ENV", "development")
    debug: bool = os.getenv("DEBUG", "False" if os.getenv("APP_ENV", "development").lower() == "production" else "True").lower() in ("true", "1", "yes")
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8000"))
    secret_key: str = os.getenv("SECRET_KEY") or os.getenv("JWT_SECRET_KEY") or "tqm-q05-hms-secret-key-2026-dev-32bytes-min"
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY") or os.getenv("SECRET_KEY") or "tqm-q05-hms-secret-key-2026-dev-32bytes-min"
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    refresh_token_expire_days: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    database_path: str = os.getenv("DATABASE_PATH", "data/hostel_web.db")
    enable_sqlite_wal: bool = os.getenv("ENABLE_SQLITE_WAL", "True").lower() in ("true", "1", "yes")
    enable_demo_seeding: bool = os.getenv("ENABLE_DEMO_SEEDING", "auto").lower() in ("true", "1", "yes") or (
        os.getenv("ENABLE_DEMO_SEEDING", "auto").lower() == "auto" and os.getenv("APP_ENV", "development") != "production"
    )
    initial_admin_password: Optional[str] = os.getenv("INITIAL_ADMIN_PASSWORD")
    cors_origins: List[str] = [
        origin.strip() for origin in os.getenv("CORS_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000").split(",") if origin.strip()
    ]
    trusted_proxies: List[str] = [
        ip.strip() for ip in os.getenv("TRUSTED_PROXIES", "127.0.0.1,::1,localhost").split(",") if ip.strip()
    ]

    def validate_production_secrets(self) -> None:
        """Enforce strong, non-default cryptographic secret keys and production credential isolation."""
        known_defaults = {
            "tqm-q05-hms-secret-key-2026",
            "tqm-q05-hms-secret-key-2026-dev-32bytes-min",
            "tqm-q05-hms-super-secret-jwt-key-2026-rohan-bakshi",
            "replace-this-in-production-with-a-secure-random-key",
            "replace-this-in-production-with-a-secure-random-key-min-32-chars",
            "prod_super_secret_jwt_signing_key_replace_me_randomly_12345",
            "secret",
            "changeme",
            "Password123!"
        }
        if self.app_env.lower() == "production":
            for key_name, key in [("SECRET_KEY", self.secret_key), ("JWT_SECRET_KEY", self.jwt_secret_key)]:
                if not key or key.strip() in known_defaults or len(key.strip()) < 32:
                    raise ValueError(
                        f"CRITICAL SECURITY CONFIGURATION ERROR: In production mode (APP_ENV=production), "
                        f"a cryptographically strong {key_name} of at least 32 characters "
                        f"must be provided via environment variable, and cannot use default placeholders."
                    )
            explicitly_enabled = (
                ("enable_demo_seeding" in getattr(self, "model_fields_set", getattr(self, "__fields_set__", set())) and self.enable_demo_seeding)
                or os.getenv("ENABLE_DEMO_SEEDING", "").lower() in ("true", "1", "yes")
            )
            if explicitly_enabled:
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: Demo seeding cannot be enabled in production environment."
                )
            # Enforce demo seeding disabled in production
            self.enable_demo_seeding = False

            if self.initial_admin_password and (self.initial_admin_password in known_defaults or len(self.initial_admin_password) < 12):
                raise ValueError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: In production, INITIAL_ADMIN_PASSWORD must be at least 12 characters and cannot use default placeholders."
                )


settings = Settings()
settings.validate_production_secrets()
