from __future__ import annotations

from pathlib import Path

import discord


ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"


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

    image_path = ASSETS_DIR / "8b9c254f-baa9-4ea0-9225-70499db91269.png"
    embed = discord.Embed(color=discord.Color.from_rgb(112, 190, 235))
    files = []
    if image_path.is_file():
        files.append(discord.File(image_path, filename="8b9c254f-baa9-4ea0-9225-70499db91269.png"))
        embed.set_image(url="attachment://8b9c254f-baa9-4ea0-9225-70499db91269.png")

    await channel.send(
        content,
        embed=embed if files else None,
        files=files,
        allowed_mentions=discord.AllowedMentions(
            roles=[role] if role else [], users=False, everyone=False
        ),
    )
