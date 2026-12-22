from __future__ import annotations

import discord


async def send_reminder(bot, item: dict) -> None:
    guild = bot.get_guild(item["guild_id"])
    if guild is None:
        raise RuntimeError("Servidor não está disponível.")
    if not item["enabled"] or not item["reminder_enabled"]:
        raise RuntimeError("Lembrete desativado.")
    channel_id = item["channel_id"]
    if not channel_id:
        raise RuntimeError("Canal de lembrete não configurado.")
    channel = guild.get_channel(channel_id)
    if channel is None:
        raise RuntimeError("Canal configurado não encontrado.")
    role_id = item["role_id"]
    role = guild.get_role(role_id) if role_id else None
    content = item["reminder_message"]
    if role:
        content = f"{role.mention} {content}"
    await channel.send(
        content,
        allowed_mentions=discord.AllowedMentions(
            roles=[role] if role else [], users=False, everyone=False
        ),
    )
