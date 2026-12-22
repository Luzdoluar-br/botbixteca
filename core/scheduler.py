from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from config import settings
from services.notification_service import send_reminder

log = logging.getLogger(__name__)


class ReminderScheduler:
    def __init__(self, bot, database):
        self.bot = bot
        self.db = database
        self.task: asyncio.Task | None = None
        self._stopping = False

    def start(self) -> None:
        if self.task is None or self.task.done():
            self._stopping = False
            self.task = asyncio.create_task(self._run(), name="bump-reminder-scheduler")

    def stop(self) -> None:
        self._stopping = True
        if self.task:
            self.task.cancel()

    async def _run(self) -> None:
        await self.bot.wait_until_ready()
        while not self._stopping:
            try:
                due = await self.db.claim_due_reminders(datetime.now(timezone.utc))
                for item in due:
                    try:
                        await send_reminder(self.bot, item)
                        await self.db.mark_reminder_sent(item["id"])
                        log.info("Lembrete %s enviado para guild=%s.", item["id"], item["guild_id"])
                    except Exception as exc:
                        log.warning("Falha ao enviar lembrete %s: %s", item["id"], exc)
                        await self.db.mark_reminder_failed(item["id"], str(exc))
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("Falha no ciclo do scheduler")
            await asyncio.sleep(settings.scheduler_poll_seconds)
