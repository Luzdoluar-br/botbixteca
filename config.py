from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name, str(default)).strip()
    try:
        return int(raw) if raw else default
    except ValueError as exc:
        raise RuntimeError(f"{name} precisa ser um número inteiro.") from exc


try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


@dataclass(frozen=True)
class Settings:
    discord_token: str = os.getenv("DISCORD_TOKEN", "").strip()
    database_path: str = os.getenv("DATABASE_PATH", "/data/bumpreminder.db").strip()
    default_interval_minutes: int = _int_env("DEFAULT_INTERVAL_MINUTES", 120)
    scheduler_poll_seconds: int = _int_env("SCHEDULER_POLL_SECONDS", 15)
    log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
    target_guild_id: int = _int_env("TARGET_GUILD_ID", 1574602193124724876)
    bump_channel_id: int = _int_env("BUMP_CHANNEL_ID", 1584770135150039181)
    reminder_channel_id: int = _int_env("REMINDER_CHANNEL_ID", _int_env("BUMP_CHANNEL_ID", 1584770135150039181))
    reminder_role_id: int | None = _int_env("REMINDER_ROLE_ID", 1584947700158304267) or None
    disboard_bot_id: int = 302050872383242240


settings = Settings()

if not 15 <= settings.default_interval_minutes <= 10080:
    raise RuntimeError("DEFAULT_INTERVAL_MINUTES precisa estar entre 15 e 10080.")
if settings.scheduler_poll_seconds < 5:
    raise RuntimeError("SCHEDULER_POLL_SECONDS precisa ser pelo menos 5.")

Path(settings.database_path).parent.mkdir(parents=True, exist_ok=True)
