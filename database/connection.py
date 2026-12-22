from __future__ import annotations

from datetime import datetime, timezone, timedelta
import hashlib
from pathlib import Path
from typing import Any

import aiosqlite


def utc_iso(value: datetime | None = None) -> str:
    value = value or datetime.now(timezone.utc)
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat()


class Database:
    def __init__(self, path: str) -> None:
        self.path = path
        self.conn: aiosqlite.Connection | None = None

    async def connect(self) -> None:
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = await aiosqlite.connect(self.path)
        self.conn.row_factory = aiosqlite.Row
        await self.conn.execute("PRAGMA journal_mode=WAL")
        await self.conn.execute("PRAGMA foreign_keys=ON")
        await self.conn.execute("PRAGMA busy_timeout=5000")

    async def initialize(self) -> None:
        assert self.conn
        await self.conn.executescript("""
        CREATE TABLE IF NOT EXISTS guild_config (
            guild_id INTEGER PRIMARY KEY,
            enabled INTEGER NOT NULL DEFAULT 1,
            channel_id INTEGER,
            role_id INTEGER,
            interval_minutes INTEGER NOT NULL DEFAULT 120,
            service TEXT NOT NULL DEFAULT 'disboard',
            thank_you_enabled INTEGER NOT NULL DEFAULT 1,
            reminder_enabled INTEGER NOT NULL DEFAULT 1,
            reminder_message TEXT NOT NULL DEFAULT '🚀 Está na hora do bump! Ajude a comunidade a crescer.',
            timezone TEXT NOT NULL DEFAULT 'America/Sao_Paulo',
            last_bump_at TEXT,
            next_bump_at TEXT,
            last_bumper_id INTEGER,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS bumps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user_id INTEGER,
            channel_id INTEGER NOT NULL,
            message_id INTEGER NOT NULL UNIQUE,
            confirmed_at TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT 'automatic'
        );
        CREATE INDEX IF NOT EXISTS idx_bumps_guild_confirmed
            ON bumps(guild_id, confirmed_at DESC);
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            bump_id INTEGER,
            scheduled_at TEXT NOT NULL,
            sent_at TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            attempts INTEGER NOT NULL DEFAULT 0,
            last_error TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY(bump_id) REFERENCES bumps(id)
        );
        CREATE INDEX IF NOT EXISTS idx_reminders_due
            ON reminders(status, scheduled_at);
        CREATE INDEX IF NOT EXISTS idx_reminders_guild
            ON reminders(guild_id, status);
        """)
        # Se o processo caiu enquanto enviava, a tarefa volta para a fila.
        await self.conn.execute(
            "UPDATE reminders SET status='pending' WHERE status='sending'"
        )
        await self.conn.commit()

    async def ensure_guild(
        self,
        guild_id: int,
        default_interval: int = 120,
        channel_id: int | None = None,
        role_id: int | None = None,
    ) -> None:
        assert self.conn
        now = utc_iso()
        await self.conn.execute(
            """INSERT OR IGNORE INTO guild_config
            (guild_id, interval_minutes, channel_id, role_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (guild_id, default_interval, channel_id, role_id, now, now),
        )
        # Preenche somente campos vazios. Assim, comandos /config continuam
        # persistindo suas alterações entre reinicializações do Railway.
        if channel_id is not None:
            await self.conn.execute(
                "UPDATE guild_config SET channel_id=?, updated_at=? WHERE guild_id=? AND channel_id IS NULL",
                (channel_id, now, guild_id),
            )
        if role_id is not None:
            await self.conn.execute(
                "UPDATE guild_config SET role_id=?, updated_at=? WHERE guild_id=? AND role_id IS NULL",
                (role_id, now, guild_id),
            )
        await self.conn.commit()

    async def get_guild_config(self, guild_id: int) -> dict[str, Any] | None:
        assert self.conn
        cursor = await self.conn.execute(
            "SELECT * FROM guild_config WHERE guild_id=?", (guild_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None

    async def update_guild_config(self, guild_id: int, **fields: Any) -> None:
        allowed = {
            "enabled", "channel_id", "role_id", "interval_minutes",
            "thank_you_enabled", "reminder_enabled", "reminder_message", "timezone",
        }
        if not fields or not set(fields).issubset(allowed):
            raise ValueError("Campos de configuração inválidos.")
        await self.ensure_guild(guild_id)
        fields["updated_at"] = utc_iso()
        assignments = ", ".join(f"{key}=?" for key in fields)
        values = list(fields.values()) + [guild_id]
        assert self.conn
        await self.conn.execute(
            f"UPDATE guild_config SET {assignments} WHERE guild_id=?", values
        )
        await self.conn.commit()

    async def register_bump(
        self,
        guild_id: int,
        message_id: int,
        channel_id: int,
        user_id: int | None,
        confirmed_at: datetime,
        interval_minutes: int,
        source: str = "automatic",
    ) -> tuple[bool, int | None]:
        assert self.conn
        stamp = utc_iso(confirmed_at)
        next_at = utc_iso(confirmed_at + timedelta(minutes=interval_minutes))
        await self.conn.execute("BEGIN IMMEDIATE")
        try:
            cursor = await self.conn.execute(
                """INSERT OR IGNORE INTO bumps
                (guild_id,user_id,channel_id,message_id,confirmed_at,source)
                VALUES (?,?,?,?,?,?)""",
                (guild_id, user_id, channel_id, message_id, stamp, source),
            )
            if cursor.rowcount != 1:
                await self.conn.rollback()
                return False, None
            bump_cursor = await self.conn.execute("SELECT last_insert_rowid()")
            bump_id = (await bump_cursor.fetchone())[0]
            now = utc_iso()
            await self.conn.execute(
                """INSERT INTO guild_config (guild_id, created_at, updated_at)
                VALUES (?,?,?) ON CONFLICT(guild_id) DO NOTHING""",
                (guild_id, now, now),
            )
            await self.conn.execute(
                """UPDATE guild_config SET last_bump_at=?, next_bump_at=?,
                last_bumper_id=?, updated_at=? WHERE guild_id=?""",
                (stamp, next_at, user_id, now, guild_id),
            )
            await self.conn.execute(
                "UPDATE reminders SET status='cancelled' WHERE guild_id=? AND status IN ('pending','sending')",
                (guild_id,),
            )
            await self.conn.execute(
                """INSERT INTO reminders
                (guild_id,bump_id,scheduled_at,status,created_at)
                VALUES (?,?,?,'pending',?)""",
                (guild_id, bump_id, next_at, now),
            )
            await self.conn.commit()
            return True, bump_id
        except Exception:
            await self.conn.rollback()
            raise

    async def recover_bump(
        self,
        guild_id: int,
        channel_id: int,
        user_id: int,
        confirmed_at: datetime,
        interval_minutes: int,
    ) -> tuple[bool, int | None]:
        """Registra uma confirmação recuperada de forma idempotente."""
        recovery_key = f"{guild_id}:{user_id}:{utc_iso(confirmed_at)}"
        digest = hashlib.sha256(recovery_key.encode("utf-8")).hexdigest()
        synthetic_message_id = -int(digest[:15], 16)
        return await self.register_bump(
            guild_id=guild_id,
            message_id=synthetic_message_id,
            channel_id=channel_id,
            user_id=user_id,
            confirmed_at=confirmed_at,
            interval_minutes=interval_minutes,
            source="manual_recovery",
        )

    async def claim_due_reminders(self, now: datetime) -> list[dict[str, Any]]:
        """Marca lembretes como sending antes de chamar o Discord, evitando
        que duas iterações do scheduler processem a mesma linha."""
        assert self.conn
        await self.conn.execute("BEGIN IMMEDIATE")
        try:
            cursor = await self.conn.execute(
                """SELECT r.*, g.channel_id, g.role_id, g.enabled,
                g.reminder_enabled, g.reminder_message
                FROM reminders r JOIN guild_config g ON g.guild_id=r.guild_id
                WHERE r.status='pending' AND r.scheduled_at<=?
                AND g.enabled=1 AND g.reminder_enabled=1 AND g.channel_id IS NOT NULL
                ORDER BY r.scheduled_at ASC LIMIT 100""",
                (utc_iso(now),),
            )
            rows = [dict(row) for row in await cursor.fetchall()]
            if rows:
                ids = [row["id"] for row in rows]
                placeholders = ",".join("?" for _ in ids)
                await self.conn.execute(
                    f"UPDATE reminders SET status='sending' WHERE id IN ({placeholders})",
                    ids,
                )
            await self.conn.commit()
            return rows
        except Exception:
            await self.conn.rollback()
            raise

    async def mark_reminder_sent(self, reminder_id: int) -> None:
        assert self.conn
        await self.conn.execute(
            """UPDATE reminders SET status='sent', sent_at=?, attempts=attempts+1,
            last_error=NULL WHERE id=? AND status='sending'""",
            (utc_iso(), reminder_id),
        )
        await self.conn.commit()

    async def mark_reminder_failed(self, reminder_id: int, error: str) -> None:
        assert self.conn
        cursor = await self.conn.execute(
            "SELECT attempts FROM reminders WHERE id=?", (reminder_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            return
        attempts = row["attempts"] + 1
        if attempts >= 5:
            await self.conn.execute(
                """UPDATE reminders SET attempts=?, last_error=?, status='failed'
                WHERE id=?""",
                (attempts, error[:500], reminder_id),
            )
        else:
            retry_at = utc_iso(datetime.now(timezone.utc) + timedelta(seconds=min(60 * (2 ** attempts), 3600)))
            await self.conn.execute(
                """UPDATE reminders SET attempts=?, last_error=?, status='pending',
                scheduled_at=? WHERE id=?""",
                (attempts, error[:500], retry_at, reminder_id),
            )
        await self.conn.commit()

    async def disable_guild(self, guild_id: int) -> None:
        assert self.conn
        await self.conn.execute(
            "UPDATE guild_config SET enabled=0, updated_at=? WHERE guild_id=?",
            (utc_iso(), guild_id),
        )
        await self.conn.execute(
            "UPDATE reminders SET status='cancelled' WHERE guild_id=? AND status IN ('pending','sending')",
            (guild_id,),
        )
        await self.conn.commit()

    async def recent_bumps(self, guild_id: int, limit: int = 10) -> list[dict[str, Any]]:
        assert self.conn
        cursor = await self.conn.execute(
            "SELECT * FROM bumps WHERE guild_id=? ORDER BY confirmed_at DESC LIMIT ?",
            (guild_id, limit),
        )
        return [dict(row) for row in await cursor.fetchall()]

    async def bump_leaderboard(self, guild_id: int, limit: int = 5) -> list[dict[str, Any]]:
        assert self.conn
        cursor = await self.conn.execute(
            """SELECT user_id, COUNT(*) AS total, MAX(confirmed_at) AS last_bump
            FROM bumps
            WHERE guild_id=? AND user_id IS NOT NULL
            GROUP BY user_id
            ORDER BY total DESC, last_bump DESC
            LIMIT ?""",
            (guild_id, limit),
        )
        return [dict(row) for row in await cursor.fetchall()]

    async def bump_count(self, guild_id: int) -> int:
        assert self.conn
        cursor = await self.conn.execute(
            "SELECT COUNT(*) AS total FROM bumps WHERE guild_id=?",
            (guild_id,),
        )
        row = await cursor.fetchone()
        return int(row["total"] if row else 0)

    async def close(self) -> None:
        if self.conn:
            await self.conn.close()
            self.conn = None
