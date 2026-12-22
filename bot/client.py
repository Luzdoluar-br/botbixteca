from __future__ import annotations

import logging
from pathlib import Path

import discord
from discord.ext import commands

from config import settings
from database.connection import Database
from core.scheduler import ReminderScheduler
from detectors.disboard import DisboardDetector
from services.bump_service import BumpService

log = logging.getLogger(__name__)
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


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
        await self.db.ensure_guild(
            settings.target_guild_id,
            default_interval=settings.default_interval_minutes,
            channel_id=settings.reminder_channel_id,
            role_id=settings.reminder_role_id,
        )
        await self.load_extension("commands.config")
        await self.load_extension("commands.bump")
        await self.load_extension("commands.help")

        target = discord.Object(id=settings.target_guild_id)
        self.tree.copy_global_to(guild=target)
        await self.tree.sync(guild=target)
        self.scheduler.start()

    async def on_ready(self) -> None:
        guild = self.get_guild(settings.target_guild_id)
        if guild is None:
            log.error(
                "O bot não está no servidor configurado (TARGET_GUILD_ID=%s).",
                settings.target_guild_id,
            )
            return
        bump_channel = guild.get_channel(settings.bump_channel_id)
        reminder_channel = guild.get_channel(settings.reminder_channel_id)
        if bump_channel is None:
            log.error("BUMP_CHANNEL_ID=%s não existe ou não está visível ao bot.", settings.bump_channel_id)
        if reminder_channel is None:
            log.error("REMINDER_CHANNEL_ID=%s não existe ou não está visível ao bot.", settings.reminder_channel_id)
        else:
            log.info(
                "BumpReminder conectado: guild=%s (%s), canal de bump=%s, canal de lembrete=%s",
                guild.name, guild.id, settings.bump_channel_id, settings.reminder_channel_id,
            )

    async def on_message(self, message: discord.Message) -> None:
        if message.guild is None:
            return
        if message.guild.id != settings.target_guild_id:
            return
        if message.channel.id != settings.bump_channel_id:
            return
        if message.author.id != settings.disboard_bot_id:
            return

        detection = self.detector.detect(message)
        if detection is None:
            return
        try:
            inserted = await self.bump_service.register_confirmed(
                guild_id=message.guild.id,
                message_id=message.id,
                channel_id=message.channel.id,
                user_id=detection.user_id,
                confirmed_at=message.created_at,
            )
            if inserted:
                await self._send_thanks(message)
                log.info("Bump confirmado e registrado: guild=%s message=%s", message.guild.id, message.id)
        except Exception:
            log.exception("Falha ao registrar confirmação do DISBOARD")

    async def _send_thanks(self, message: discord.Message) -> None:
        config = await self.db.get_guild_config(message.guild.id)
        if not config or not config["thank_you_enabled"]:
            return
        channel_id = config["channel_id"] or settings.reminder_channel_id
        channel = message.guild.get_channel(channel_id)
        if channel is None:
            log.error("Canal de agradecimento/lembrete %s não encontrado.", channel_id)
            return
        image_path = ASSETS_DIR / "27351bc7-75fe-40f1-997c-0774ec55b402.png"
        embed = discord.Embed(
            description="🎉 Bump confirmado! Obrigado por ajudar a comunidade a crescer!",
            color=discord.Color.from_rgb(112, 190, 235),
        )
        files = []
        if image_path.is_file():
            files.append(discord.File(image_path, filename="27351bc7-75fe-40f1-997c-0774ec55b402.png"))
            embed.set_image(url="attachment://27351bc7-75fe-40f1-997c-0774ec55b402.png")
        try:
            await channel.send(
                embed=embed,
                files=files,
                allowed_mentions=discord.AllowedMentions.none(),
            )
        except discord.Forbidden:
            log.warning("Sem permissão para enviar agradecimento no canal %s.", channel_id)

    async def on_guild_remove(self, guild: discord.Guild) -> None:
        if guild.id == settings.target_guild_id:
            await self.db.disable_guild(guild.id)

    async def close(self) -> None:
        self.scheduler.stop()
        await self.db.close()
        await super().close()
