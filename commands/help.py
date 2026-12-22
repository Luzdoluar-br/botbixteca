import discord
from discord.ext import commands
from discord import app_commands


class HelpCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ajuda", description="Mostra como configurar o BumpReminder")
    async def ajuda(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="BumpReminder — ajuda",
            description="Configure o bot com `/config canal`, `/config intervalo` e `/config cargo`.",
            color=discord.Color.blurple(),
        )
        embed.add_field(name="Configuração", value="`/config status` · `/config ativar` · `/config agradecimento`", inline=False)
        embed.add_field(name="Bumps", value="`/bump status` · `/bump historico`", inline=False)
        embed.set_footer(text="O bot apenas lembra e registra confirmações; nunca executa o bump por você.")
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def setup(bot):
    await bot.add_cog(HelpCommands(bot))
