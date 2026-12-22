from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands


class BumpCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    bump = app_commands.Group(name="bump", description="Informações e histórico de bumps")

    @bump.command(name="status", description="Mostra o próximo lembrete")
    async def status(self, interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("Use este comando em um servidor.", ephemeral=True)
            return
        await self.bot.db.ensure_guild(interaction.guild_id)
        cfg = await self.bot.db.get_guild_config(interaction.guild_id)
        next_at = cfg["next_bump_at"]
        if next_at:
            from datetime import datetime
            parsed = datetime.fromisoformat(next_at)
            timestamp = int(parsed.timestamp())
            text = f"Próximo lembrete: <t:{timestamp}:F> (<t:{timestamp}:R>)."
        else:
            text = "Ainda não há bump confirmado registrado."
        await interaction.response.send_message(text, ephemeral=True)

    @app_commands.command(name="bumpon", description="Ativa o acompanhamento e informa quando será o próximo lembrete")
    async def bumpon(self, interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message(
                "Use este comando dentro de um servidor.", ephemeral=True
            )
            return

        await self.bot.db.ensure_guild(interaction.guild_id)
        cfg = await self.bot.db.get_guild_config(interaction.guild_id)
        if not cfg or not cfg["enabled"] or not cfg["reminder_enabled"]:
            await interaction.response.send_message(
                "Os lembretes estão pausados no momento. :c", ephemeral=True
            )
            return

        next_at = cfg["next_bump_at"]
        if not next_at:
            await interaction.response.send_message(
                "Tá, tô de olho aqui agora :3 Assim que um bump for confirmado, começo a acompanhar o próximo lembrete!",
                ephemeral=False,
            )
            return

        from datetime import datetime, timezone
        parsed = datetime.fromisoformat(next_at)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        seconds_left = max(0, int((parsed - datetime.now(timezone.utc)).total_seconds()))
        hours, remainder = divmod(seconds_left, 3600)
        minutes = remainder // 60
        if hours and minutes:
            remaining = f"**{hours}h {minutes}min**"
        elif hours:
            remaining = f"**{hours}h**"
        else:
            remaining = f"**{minutes}min**"

        timestamp = int(parsed.timestamp())
        await interaction.response.send_message(
            f"Tá, tô de olho aqui agora :3 O próximo lembrete é em {remaining} (<t:{timestamp}:R>)!",
            ephemeral=False,
        )

    @bump.command(name="historico", description="Mostra os últimos bumps confirmados")
    async def historico(self, interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("Use este comando em um servidor.", ephemeral=True)
            return
        rows = await self.bot.db.recent_bumps(interaction.guild_id, 10)
        if not rows:
            await interaction.response.send_message("Ainda não há histórico de bumps.", ephemeral=True)
            return
        lines = []
        for row in rows:
            from datetime import datetime
            ts = int(datetime.fromisoformat(row["confirmed_at"]).timestamp())
            lines.append(f"• <t:{ts}:f> — {'registro manual' if row['source'] == 'manual' else 'DISBOARD'}")
        await interaction.response.send_message("\n".join(lines), ephemeral=True)


async def setup(bot):
    await bot.add_cog(BumpCommands(bot))
