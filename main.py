import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()

# Wyciągamy token. Jeśli go nie ma, bot krzyczy błędem.
TOKEN = os.getenv('DISCORD_TOKEN')
if not TOKEN:
    print("❌ BŁĄD KRYTYCZNY: Nie znaleziono tokenu! Upewnij się, że masz plik .env z wpisem DISCORD_TOKEN.")
    exit(1)

intents = discord.Intents.default()
intents.message_content = True

class KostkowyBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix='!', intents=intents)

    async def setup_hook(self):
        print("⏳ Ładowanie modułów...")
        for filename in os.listdir('./cogs'):
            if filename.endswith('.py'):
                await self.load_extension(f'cogs.{filename[:-3]}')
                print(f"✅ Załadowano moduł: {filename}")

bot = KostkowyBot()

@bot.event
async def on_ready():
    print('------------------------------------------------')
    print(f'✅ Zalogowano jako {bot.user}')
    print('👉 Aby odświeżyć komendy /, wpisz !sync na czacie.')
    print('------------------------------------------------')
    await bot.change_presence(activity=discord.Game(name="/roll 2d10"))

@bot.command()
@commands.is_owner()
async def sync(ctx):
    """Wpisz !sync na czacie, aby natychmiast odświeżyć komendy / na tym serwerze"""
    msg = await ctx.send("⏳ Synchronizuję komendy... (to może chwilę potrwać)")
    try:
        bot.tree.copy_global_to(guild=ctx.guild)
        synced = await bot.tree.sync(guild=ctx.guild)
        await msg.edit(content=f"✅ Gotowe! Zsynchronizowano {len(synced)} komend. Jeśli nadal ich nie widzisz, zrestartuj Discorda (Ctrl+R).")
    except Exception as e:
        await msg.edit(content=f"❌ Błąd synchronizacji: {e}")

if __name__ == "__main__":
    bot.run(TOKEN)