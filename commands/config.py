from __future__ import annotations

import discord
from discord import app_commands
from discord.ext import commands

from config import settings


class ConfigCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    config = app_commands.Group(name="config", description="Configura o BumpReminder neste servidor")

    async def _admin(self, interaction: discord.Interaction) -> bool:
        if not interaction.guild:
            await interaction.response.send_message("Use este comando dentro de um servidor.", ephemeral=True)
            return False
        if not interaction.user.guild_permissions.manage_guild and not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("Você precisa da permissão **Gerenciar servidor**.", ephemeral=True)
            return False
        return True

    @config.command(name="canal", description="Seleciona onde os lembretes serão publicados")
    @app_commands.describe(canal="Canal de texto para os lembretes")
    async def canal(self, interaction: discord.Interaction, canal: discord.TextChannel):
        if not await self._admin(interaction):
            return
        if canal.guild.id != interaction.guild_id:
            await interaction.response.send_message("Selecione um canal deste servidor.", ephemeral=True)
            return
        await self.bot.db.update_guild_config(interaction.guild_id, channel_id=canal.id)
        await interaction.response.send_message(f"Canal de lembretes definido para {canal.mention}.", ephemeral=True)

    @config.command(name="intervalo", description="Define o intervalo personalizado, em minutos")
    @app_commands.describe(minutos="Intervalo entre a confirmação e o lembrete (15 a 10080 minutos)")
    async def intervalo(self, interaction: discord.Interaction, minutos: app_commands.Range[int, 15, 10080]):
        if not await self._admin(interaction):
            return
        await self.bot.db.update_guild_config(interaction.guild_id, interval_minutes=minutos)
        await interaction.response.send_message(
            f"Intervalo salvo: **{minutos} minutos**. Ele será aplicado ao próximo bump confirmado.",
            ephemeral=True,
        )

    @config.command(name="cargo", description="Define ou remove o cargo mencionado nos lembretes")
    @app_commands.describe(cargo="Cargo a mencionar; deixe vazio para remover")
    async def cargo(self, interaction: discord.Interaction, cargo: discord.Role | None = None):
        if not await self._admin(interaction):
            return
        if cargo and cargo.is_default():
            await interaction.response.send_message("O cargo @everyone não pode ser selecionado.", ephemeral=True)
            return
        await self.bot.db.update_guild_config(interaction.guild_id, role_id=cargo.id if cargo else None)
        message = f"Cargo configurado: {cargo.mention}." if cargo else "Menção de cargo removida."
        await interaction.response.send_message(message, ephemeral=True, allowed_mentions=discord.AllowedMentions.none())

    @config.command(name="ativar", description="Ativa ou desativa os lembretes")
    @app_commands.describe(ativo="Escolha se o sistema ficará ativo")
    async def ativar(self, interaction: discord.Interaction, ativo: bool):
        if not await self._admin(interaction):
            return
        await self.bot.db.update_guild_config(interaction.guild_id, enabled=int(ativo), reminder_enabled=int(ativo))
        await interaction.response.send_message("BumpReminder ativado." if ativo else "BumpReminder pausado.", ephemeral=True)

    @config.command(name="agradecimento", description="Ativa ou desativa o agradecimento após bump confirmado")
    async def agradecimento(self, interaction: discord.Interaction, ativo: bool):
        if not await self._admin(interaction):
            return
        await self.bot.db.update_guild_config(interaction.guild_id, thank_you_enabled=int(ativo))
        await interaction.response.send_message("Configuração de agradecimento atualizada.", ephemeral=True)

    @config.command(name="status", description="Exibe as configurações deste servidor")
    async def status(self, interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("Use este comando em um servidor.", ephemeral=True)
            return
        await self.bot.db.ensure_guild(interaction.guild_id, settings.default_interval_minutes)
        cfg = await self.bot.db.get_guild_config(interaction.guild_id)
        channel = interaction.guild.get_channel(cfg["channel_id"]) if cfg["channel_id"] else None
        role = interaction.guild.get_role(cfg["role_id"]) if cfg["role_id"] else None
        embed = discord.Embed(title="Configuração do BumpReminder", color=discord.Color.blurple())
        embed.add_field(name="Sistema", value="Ativo" if cfg["enabled"] else "Pausado", inline=True)
        embed.add_field(name="Serviço", value="DISBOARD", inline=True)
        embed.add_field(name="Intervalo", value=f"{cfg['interval_minutes']} minutos", inline=True)
        embed.add_field(name="Canal", value=channel.mention if channel else "Não configurado", inline=True)
        embed.add_field(name="Cargo", value=role.mention if role else "Nenhum", inline=True)
        embed.add_field(name="Agradecimento", value="Ativo" if cfg["thank_you_enabled"] else "Desativado", inline=True)
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(ConfigCommands(bot))
