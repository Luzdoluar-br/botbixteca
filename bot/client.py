from __future__ import annotations

import logging
import discord
from discord.ext import commands

from config import settings
from database.connection import Database
from core.scheduler import ReminderScheduler
from detectors.disboard import DisboardDetector
from services.bump_service import BumpService

log = logging.getLogger(__name__)


class BumpReminderBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.guilds = True
        intents.messages = True
        intents.message_content = True  # Ative também no Discord Developer Portal.
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            allowed_mentions=discord.AllowedMentions(
                everyone=False, users=False, roles=True, replied_user=False
            ),
        )
        self.db = Database(settings.database_path)
        self.detector = DisboardDetector(settings.disboard_bot_id)
        self.bump_service = BumpService(self.db)
        self.scheduler = ReminderScheduler(self, self.db)

    async def setup_hook(self) -> None:
        await self.db.connect()
        await self.db.initialize()
        await self.load_extension("commands.config")
        await self.load_extension("commands.bump")
        await self.load_extension("commands.help")
        await self.tree.sync()
        self.scheduler.start()

    async def on_message(self, message: discord.Message) -> None:
        if message.guild is None:
            return
        # O DISBOARD também é um bot: não descarte mensagens de bots antes do detector.
        if message.author.bot and message.author.id != settings.disboard_bot_id:
            return
        detection = self.detector.detect(message)
        if detection is not None:
            try:
                await self.bump_service.register_confirmed(
                    guild_id=message.guild.id,
                    message_id=message.id,
                    channel_id=message.channel.id,
                    user_id=detection.user_id,
                    confirmed_at=message.created_at,
                )
                await self._send_thanks(message)
            except Exception:
                log.exception("Falha ao registrar confirmação do Disboard")
        await self.process_commands(message)

    async def _send_thanks(self, message: discord.Message) -> None:
        config = await self.db.get_guild_config(message.guild.id)
        if not config or not config["thank_you_enabled"]:
            return
        channel = message.guild.get_channel(config["channel_id"] or message.channel.id)
        if channel is None:
            return
        try:
            await channel.send(
                f"🎉 Bump confirmado! Obrigado pela ajuda, <@{config['last_bumper_id']}>."
                if config["last_bumper_id"]
                else "🎉 Bump confirmado! Obrigado por ajudar a comunidade!"
            )
        except discord.Forbidden:
            log.warning("Sem permissão para enviar agradecimento em guild %s", message.guild.id)

    async def on_guild_remove(self, guild: discord.Guild) -> None:
        await self.db.disable_guild(guild.id)

    async def close(self) -> None:
        self.scheduler.stop()
        await self.db.close()
        await super().close()
