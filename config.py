from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


@dataclass(frozen=True)
class Settings:
    discord_token: str = os.getenv("DISCORD_TOKEN", "")
    database_path: str = os.getenv("DATABASE_PATH", "data/bumpreminder.db")
    default_interval_minutes: int = int(os.getenv("DEFAULT_INTERVAL_MINUTES", "120"))
    scheduler_poll_seconds: int = int(os.getenv("SCHEDULER_POLL_SECONDS", "15"))
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    backup_enabled: bool = os.getenv("BACKUP_ENABLED", "true").lower() == "true"
    backup_interval_hours: int = int(os.getenv("BACKUP_INTERVAL_HOURS", "24"))
    disboard_bot_id: int = 302050872383242240


settings = Settings()
Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
