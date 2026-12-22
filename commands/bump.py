from __future__ import annotations

from pathlib import Path
from datetime import datetime, timezone

from config import settings

import discord
from discord import app_commands
from discord.ext import commands


class BumpCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    bump = app_commands.Group(name="bumpinfo", description="Status e histórico de bumps")
    assets_dir = Path(__file__).resolve().parent.parent / "assets"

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


    @bump.command(name="recuperar", description="Recupera o bump realizado às 13h37 em 22/12/2026")
    @app_commands.default_permissions(manage_guild=True)
    async def recuperar(self, interaction: discord.Interaction):
        if not interaction.guild or interaction.guild_id != settings.target_guild_id:
            await interaction.response.send_message(
                "Este comando só pode ser usado no servidor configurado.", ephemeral=True
            )
            return
        if interaction.user.id != 1532908192269602958:
            await interaction.response.send_message(
                "Você não está autorizado a executar esta recuperação.", ephemeral=True
            )
            return

        channel = interaction.guild.get_channel(settings.reminder_channel_id)
        if channel is None or not isinstance(channel, (discord.TextChannel, discord.Thread)):
            await interaction.response.send_message(
                "Não encontrei o canal configurado para publicar o aviso.", ephemeral=True
            )
            return

        confirmed_at = datetime.fromisoformat("2026-12-22T13:37:00-03:00")
        await interaction.response.defer(ephemeral=True)
        cfg = await self.bot.db.get_guild_config(interaction.guild_id)
        interval = int((cfg or {}).get("interval_minutes") or settings.default_interval_minutes)
        inserted, _ = await self.bot.db.recover_bump(
            guild_id=interaction.guild_id,
            channel_id=settings.bump_channel_id,
            user_id=1532908192269602958,
            confirmed_at=confirmed_at,
            interval_minutes=interval,
        )
        if not inserted:
            await interaction.followup.send(
                "Esse bump já consta no banco de dados; não fiz um segundo registro.",
                ephemeral=True,
            )
            return

        next_at = int((confirmed_at.timestamp()) + interval * 60)
        notice = discord.Embed(
            title="⚠️ Registro de bump recuperado",
            description=(
                "O bump foi realizado por <@1532908192269602958> em "
                f"<t:{int(confirmed_at.timestamp())}:t> de 22/12/2026, mas o registro "
                "automático sofreu atraso devido a uma falha na integração/API. "
                "O horário foi recuperado manualmente."
            ),
            color=discord.Color.orange(),
        )
        notice.add_field(name="Próximo bump previsto", value=f"<t:{next_at}:F> (<t:{next_at}:R>)")
        try:
            await channel.send(
                embed=notice,
                allowed_mentions=discord.AllowedMentions(users=False, roles=False, everyone=False),
            )
        except discord.HTTPException:
            await interaction.followup.send(
                "O bump foi registrado no banco, mas não consegui publicar o aviso. "
                "Verifique as permissões do bot no canal.",
                ephemeral=True,
            )
            return

        await interaction.followup.send(
            "Registro recuperado e aviso público enviado. O painel /bump já consultará o horário corrigido.",
            ephemeral=True,
        )

    @app_commands.command(name="bump", description="Mostra o painel de bumps do servidor")
    async def bump_panel(self, interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message(
                "Use este comando dentro de um servidor.", ephemeral=True
            )
            return

        guild_id = interaction.guild_id
        await self.bot.db.ensure_guild(guild_id)
        cfg = await self.bot.db.get_guild_config(guild_id)
        total = await self.bot.db.bump_count(guild_id)
        leaderboard = await self.bot.db.bump_leaderboard(guild_id, 5)

        embed = discord.Embed(
            title=f"🚀 Bump do {interaction.guild.name}",
            description=(
                "✅ **Já deu bump agora?** Ajude a comunidade a crescer usando "
                "o comando `/bump` do DISBOARD!\n"
                "🎁 Cada bump confirmado ajuda o servidor a ganhar destaque."
            ),
            color=discord.Color.from_rgb(112, 190, 235),
        )

        from datetime import datetime, timezone
        last_rows = await self.bot.db.recent_bumps(guild_id, 1)
        last_bump = last_rows[0] if last_rows else None
        next_at = cfg.get("next_bump_at") if cfg else None

        if last_bump:
            last_dt = datetime.fromisoformat(last_bump["confirmed_at"])
            if last_dt.tzinfo is None:
                last_dt = last_dt.replace(tzinfo=timezone.utc)
            last_ts = int(last_dt.timestamp())
            if last_bump["user_id"]:
                who = f"Por <@{last_bump['user_id']}>"
            else:
                who = "Autor não identificado"
            last_value = f"{who}\n<t:{last_ts}:f> (<t:{last_ts}:R>)"
            embed.add_field(
                name="⏱️ Último bump",
                value=last_value,
                inline=True,
            )
        else:
            embed.add_field(
                name="⏱️ Último bump",
                value="Ainda não registrado",
                inline=True,
            )

        if next_at:
            from datetime import datetime, timezone
            next_dt = datetime.fromisoformat(next_at)
            if next_dt.tzinfo is None:
                next_dt = next_dt.replace(tzinfo=timezone.utc)
            embed.add_field(
                name="🔔 Próximo lembrete",
                value=f"<t:{int(next_dt.timestamp())}:R>",
                inline=True,
            )
        else:
            embed.add_field(name="🔔 Próximo lembrete", value="Aguardando o primeiro bump", inline=True)

        embed.add_field(name="📊 Total de bumps", value=f"**{total}**", inline=True)

        if leaderboard:
            lines = []
            medals = ["🥇", "🥈", "🥉", "4.", "5."]
            for index, row in enumerate(leaderboard):
                member = interaction.guild.get_member(row["user_id"])
                display = member.mention if member else f"<@{row['user_id']}>"
                lines.append(f"{medals[index]} {display} — **{row['total']}**")
            ranking = "\n".join(lines)
        else:
            ranking = "Ainda não há bumps contabilizados."

        embed.add_field(name="🏆 Quem mais deu bump", value=ranking, inline=False)
        embed.set_footer(text="BumpReminder • Atualizado em tempo real")
        banner = self.assets_dir / "8b9c254f-baa9-4ea0-9225-70499db91269.png"
        if banner.is_file():
            file = discord.File(banner, filename="bump_panel.png")
            embed.set_image(url="attachment://bump_panel.png")
            await interaction.response.send_message(embed=embed, file=file)
        else:
            await interaction.response.send_message(embed=embed)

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
            lines.append(f"• <t:{ts}:f> — {'registro recuperado' if row['source'] == 'manual_recovery' else ('registro manual' if row['source'] == 'manual' else 'DISBOARD')}")
        await interaction.response.send_message("\n".join(lines), ephemeral=True)


async def setup(bot):
    await bot.add_cog(BumpCommands(bot))
