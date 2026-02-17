import discord
from discord import app_commands
from discord.ext import commands
import random
import re
import io
import sys
import math

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("❌ BŁĄD KRYTYCZNY: Brakuje biblioteki 'Pillow'!")
    print("👉 Wpisz w terminalu: pip install pillow")
    sys.exit(1)

# --- FUNKCJE POMOCNICZE ---
def rysuj_kosci(wyniki):
    dice_size = 100
    spacing = 15
    max_per_row = 5
    
    num_dice = len(wyniki)
    num_rows = math.ceil(num_dice / max_per_row)

    if num_dice < max_per_row:
        cols_in_row = num_dice
    else:
        cols_in_row = max_per_row
    width = spacing + (cols_in_row * (dice_size + spacing))

    row_height_total = dice_size + 40 
    height = spacing + (num_rows * row_height_total)
    
    img = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    try:
        font_path = "arial.ttf"
        try:
            ImageFont.truetype(font_path, 40)
        except:
             font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
             
        font = ImageFont.truetype(font_path, 40)
        small_font = ImageFont.truetype(font_path, 15)
    except:
        font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    for i, (typ, wynik) in enumerate(wyniki):
        row = i // max_per_row
        col = i % max_per_row

        current_x = spacing + col * (dice_size + spacing)
        current_y = spacing + row * row_height_total

        if wynik < 0:
            outline = (0, 100, 255)
            fill = (20, 20, 40)
            text_val = str(wynik)
        else:
            outline = (200, 0, 0)
            fill = (40, 20, 20)
            text_val = str(wynik)

        dice_top_margin = current_y
        
        top = (current_x + dice_size/2, dice_top_margin)
        right = (current_x + dice_size, dice_top_margin + dice_size/2)
        bottom = (current_x + dice_size/2, dice_top_margin + dice_size)
        left = (current_x, dice_top_margin + dice_size/2)
        
        draw.polygon([top, right, bottom, left], fill=fill, outline=outline, width=3)
        
        bbox = draw.textbbox((0, 0), text_val, font=font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        draw.text((current_x + (dice_size - w)/2, dice_top_margin + (dice_size - h)/2 - 5), text_val, fill="white", font=font)
        
        label = typ
        if "MOD" not in typ: label = f"{typ}"
        draw.text((current_x + 25, dice_top_margin + dice_size + 5), label, fill="lightgrey", font=small_font)

    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return buffer

def parsuj_rzut(tekst):
    tekst = tekst.lower().replace(" ", "")
    czesci = re.findall(r'[+\-]?\w+', tekst)
    wszystkie_rzuty = []
    suma = 0
    opis_czesci = []

    for czesc in czesci:
        mnoznik = 1
        if czesc.startswith('-'):
            mnoznik = -1
            czesc = czesc[1:]
        elif czesc.startswith('+'):
            czesc = czesc[1:]

        try:
            if 'd' in czesc:
                if czesc.startswith('d'): czesc = '1' + czesc
                num, sides = map(int, czesc.split('d'))
                if num > 50: num = 50
                if sides > 1000: sides = 1000
                lokalne = []
                for _ in range(num):
                    w = random.randint(1, sides) * mnoznik
                    lokalne.append(w)
                    wszystkie_rzuty.append((f"d{sides}", w))
                suma += sum(lokalne)
                znak = "-" if mnoznik == -1 else "+"
                opis_czesci.append(f"{znak}{num}d{sides}")
            else:
                val = int(czesc) * mnoznik
                suma += val
                wszystkie_rzuty.append(("MOD", val))
                znak = "-" if mnoznik == -1 else "+"
                opis_czesci.append(f"{znak}{abs(val)}")
        except ValueError:
            continue
    return wszystkie_rzuty, suma, " ".join(opis_czesci)

# --- KLASA MODUŁU ---
class RzutyCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="roll", description="Rzuć kośćmi (np. 2d10-1d5+4)")
    async def roll(self, interaction: discord.Interaction, dice: str):
        try:
            rzuty, suma, opis = parsuj_rzut(dice)
            
            if not rzuty:
                await interaction.response.send_message("❌ Błąd formatu. Wpisz np: `/roll 2d10`", ephemeral=True)
                return

            plik = rysuj_kosci(rzuty)
            df = discord.File(plik, "rzut.png")
            
            embed = discord.Embed(title="🎲 Wynik Rzutu", color=0x880000)
            embed.add_field(name="Formuła", value=f"`{opis if opis else dice}`", inline=False)
            embed.add_field(name="SUMA", value=f"# **{suma}**", inline=False)
            embed.set_image(url="attachment://rzut.png")
            
            await interaction.response.send_message(embed=embed, file=df)
        except Exception as e:
            print(f"Błąd: {e}")
            await interaction.response.send_message(f"💀 Wystąpił błąd podczas rzutu.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(RzutyCog(bot))