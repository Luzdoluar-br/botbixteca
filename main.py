from __future__ import annotations

import asyncio
import logging

from bot.client import BumpReminderBot
from config import settings


def configure_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


async def main() -> None:
    configure_logging()
    if not settings.discord_token:
        raise RuntimeError("DISCORD_TOKEN não foi definido. Configure o arquivo .env.")
    bot = BumpReminderBot()
    async with bot:
        await bot.start(settings.discord_token)


if __name__ == "__main__":
    asyncio.run(main())
