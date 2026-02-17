import discord
from discord import app_commands
from discord.ext import commands

class PomocCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Instrukcja obsługi rzutów")
    async def help(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🎲 Jak rzucać kośćmi?",
            description="Bot obsługuje zaawansowane formuły matematyczne. Możesz łączyć rzuty, dodawać bonusy i odejmować kary.",
            color=0x00AAFF
        )
        
        embed.add_field(
            name="📝 Podstawowy format", 
            value="`/roll dice: [liczba_kości]d[typ_kości]`\nPrzykład: `/roll dice: 2d10`", 
            inline=False
        )
        
        embed.add_field(
            name="➕ Modyfikatory i łączenie", 
            value="Możesz pisać: `/roll dice: 1d20+5` lub `/roll dice: 2d6-1d4+2`", 
            inline=False
        )
        
        embed.add_field(
            name="⚠️ Limity", 
            value="• Max **50** kostek w jednym rzucie.\n• Max **1000** ścianek na kostce.\n• Wyniki ujemne (kary) są podświetlone na **niebiesko**, dodatnie na **czerwono**.", 
            inline=False
        )

        embed.set_footer(text="Pamiętaj o spacji po /roll!")
        await interaction.response.send_message(embed=embed, ephemeral=True)

async def setup(bot):
    await bot.add_cog(PomocCog(bot))