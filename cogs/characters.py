import discord
from discord import app_commands
from discord.ext import commands
import sqlite3
import os

# --- BAZA DANYCH ---

if not os.path.exists('data'):
    os.makedirs('data')

conn = sqlite3.connect('data/postacie.db')

cursor = conn.cursor()

cursor.execute('''
    CREATE TABLE IF NOT EXISTS postacie (
        user_id INTEGER,
        nazwa TEXT,
        origin TEXT,
        career TEXT,
        fate INTEGER DEFAULT 0,
        xp INTEGER DEFAULT 0,
        ws INTEGER DEFAULT 1, bs INTEGER DEFAULT 1, s INTEGER DEFAULT 1, t INTEGER DEFAULT 1,
        i INTEGER DEFAULT 1, ag INTEGER DEFAULT 1, re INTEGER DEFAULT 1, fel INTEGER DEFAULT 1,
        melee INTEGER DEFAULT 1, defence INTEGER DEFAULT 1, shooting INTEGER DEFAULT 1,
        throwing INTEGER DEFAULT 1, brawn INTEGER DEFAULT 1, toil INTEGER DEFAULT 1,
        survival INTEGER DEFAULT 1, endurance INTEGER DEFAULT 1, awareness INTEGER DEFAULT 1,
        dexterity INTEGER DEFAULT 1, athletics INTEGER DEFAULT 1, stealth INTEGER DEFAULT 1,
        willpower INTEGER DEFAULT 1, recall INTEGER DEFAULT 1, leadership INTEGER DEFAULT 1,
        charm INTEGER DEFAULT 1
    )
''')
conn.commit()

# --- SYSTEM OKIENEK (MODALE) ---
class KartaModal(discord.ui.Modal):
    def __init__(self, owner_id: int, nazwa_postaci: str, tytul: str, pola: dict, aktualne_dane: dict):
        super().__init__(title=tytul[:45])
        self.owner_id = owner_id
        self.nazwa_postaci = nazwa_postaci
        self.pola_db = list(pola.keys())
        
        for db_key, label in pola.items():
            wartosc = aktualne_dane[db_key]
            self.add_item(discord.ui.TextInput(
                label=label[:45],
                default=str(wartosc),
                required=True,
                max_length=50 if db_key in ['origin', 'career'] else 3
            ))

    async def on_submit(self, interaction: discord.Interaction):
        set_clauses = []
        values = []
        
        for i, child in enumerate(self.children):
            db_key = self.pola_db[i]
            val = child.value
            if db_key not in ['origin', 'career']:
                try: val = int(val)
                except ValueError:
                    await interaction.response.send_message(f"❌ Błąd! Pole **{child.label}** musi być liczbą.", ephemeral=True)
                    return
            set_clauses.append(f"{db_key} = ?")
            values.append(val)
            
        values.extend([self.owner_id, self.nazwa_postaci])
        
        query = f"UPDATE postacie SET {', '.join(set_clauses)} WHERE user_id = ? AND nazwa = ?"
        cursor.execute(query, tuple(values))
        conn.commit()
        await interaction.response.send_message(f"✅ Zaktualizowano pomyślnie kartę postaci **{self.nazwa_postaci}**!", ephemeral=True)

# --- MENU ROZWIJANE (DROPDOWN) ---
class KartaSelect(discord.ui.Select):
    def __init__(self, owner_id, nazwa_postaci, dane):
        self.owner_id = owner_id
        self.nazwa_postaci = nazwa_postaci
        self.dane = dane
        options = [
            discord.SelectOption(label="Cechy Główne", description="WS, BS, S, T, I", emoji="🛡️", value="cechy1"),
            discord.SelectOption(label="Cechy cd. i Punkty", description="Ag, Re, Fel, Fate, XP", emoji="🏃", value="cechy2"),
            discord.SelectOption(label="Skille Walki", description="Melee, Defence, Shooting, Throwing, Brawn", emoji="⚔️", value="walka"),
            discord.SelectOption(label="Skille Fizyczne", description="Toil, Survival, Endurance, Awareness, Dexterity", emoji="🌲", value="fizyczne"),
            discord.SelectOption(label="Skille Umysłowe", description="Athletics, Stealth, Willpower, Recall, Leadership", emoji="🧠", value="umyslowe"),
            discord.SelectOption(label="Tło Postaci", description="Charm, Origin, Career", emoji="🗣️", value="tlo"),
        ]
        super().__init__(placeholder="Wybierz sekcję karty do edycji...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        wybor = self.values[0]
        if wybor == "cechy1": pola = {'ws': 'Weapon Skill (WS)', 'bs': 'Ballistic Skill (BS)', 's': 'Strength (S)', 't': 'Toughness (T)', 'i': 'Initiative (I)'}
        elif wybor == "cechy2": pola = {'ag': 'Agility (Ag)', 're': 'Reason (Re)', 'fel': 'Fellowship (Fel)', 'fate': 'Fate Points', 'xp': 'Doświadczenie (XP)'}
        elif wybor == "walka": pola = {'melee': 'Melee', 'defence': 'Defence', 'shooting': 'Shooting', 'throwing': 'Throwing', 'brawn': 'Brawn'}
        elif wybor == "fizyczne": pola = {'toil': 'Toil', 'survival': 'Survival', 'endurance': 'Endurance', 'awareness': 'Awareness', 'dexterity': 'Dexterity'}
        elif wybor == "umyslowe": pola = {'athletics': 'Athletics', 'stealth': 'Stealth', 'willpower': 'Willpower', 'recall': 'Recall', 'leadership': 'Leadership'}
        elif wybor == "tlo": pola = {'charm': 'Charm', 'origin': 'Pochodzenie (Origin)', 'career': 'Klasa (Career)'}

        tytul_okienka = next((opcja.label for opcja in self.options if opcja.value == wybor), "Edycja Karty")
        
        modal = KartaModal(self.owner_id, self.nazwa_postaci, tytul_okienka, pola, self.dane)
        await interaction.response.send_modal(modal)

class KartaView(discord.ui.View):
    def __init__(self, owner_id, nazwa_postaci, dane):
        super().__init__(timeout=300)
        self.add_item(KartaSelect(owner_id, nazwa_postaci, dane))

# --- GŁÓWNY MODUŁ (COG) ---
class PostacieCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def postac_autocomplete(self, interaction: discord.Interaction, current: str):
        cursor.execute("SELECT nazwa FROM postacie WHERE user_id = ?", (interaction.user.id,))
        postacie = cursor.fetchall()
        return [app_commands.Choice(name=p[0], value=p[0]) for p in postacie if current.lower() in p[0].lower()][:25]

    # --- TWORZENIE POSTACI ---
    @app_commands.command(name="postac_stworz", description="Stwórz nową postać do The Old World")
    async def postac_stworz(self, interaction: discord.Interaction, nazwa: str, origin: str, career: str):
        cursor.execute("SELECT nazwa FROM postacie WHERE user_id = ? AND nazwa = ?", (interaction.user.id, nazwa))
        if cursor.fetchone():
            await interaction.response.send_message(f"❌ Masz już postać o nazwie **{nazwa}**!", ephemeral=True)
            return

        cursor.execute("INSERT INTO postacie (user_id, nazwa, origin, career) VALUES (?, ?, ?, ?)", (interaction.user.id, nazwa, origin, career))
        conn.commit()
        await interaction.response.send_message(f"✅ Stworzono postać: **{nazwa}**.\n👉 Użyj `/postac_edytuj`, aby rozdać jej statystyki!", ephemeral=False)

    # --- EDYCJA POSTACI (SUPER MENU) ---
    @app_commands.command(name="postac_edytuj", description="Otwiera fajny panel z oknami do uzupełniania statystyk")
    @app_commands.autocomplete(nazwa=postac_autocomplete) # Podpowiada postacie gracza!
    async def postac_edytuj(self, interaction: discord.Interaction, nazwa: str):
        cursor.execute("SELECT * FROM postacie WHERE user_id = ? AND nazwa = ?", (interaction.user.id, nazwa))
        row = cursor.fetchone()
        
        if not row:
            await interaction.response.send_message("❌ Nie znaleziono takiej postaci.", ephemeral=True)
            return

        kolumny = ["user_id", "nazwa", "origin", "career", "fate", "xp", "ws", "bs", "s", "t", "i", "ag", "re", "fel", "melee", "defence", "shooting", "throwing", "brawn", "toil", "survival", "endurance", "awareness", "dexterity", "athletics", "stealth", "willpower", "recall", "leadership", "charm"]
        dane = dict(zip(kolumny, row))

        view = KartaView(interaction.user.id, nazwa, dane)
        embed = discord.Embed(
            title=f"🛠️ Panel Edycji: {nazwa}",
            description="Rozwiń menu poniżej i wybierz, którą część karty chcesz zaktualizować.",
            color=0x00FF00
        )
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    # --- POKAZYWANIE KARTY ---
    @app_commands.command(name="postac_pokaz", description="Wyświetla całą kartę postaci")
    @app_commands.autocomplete(nazwa=postac_autocomplete)
    async def postac_pokaz(self, interaction: discord.Interaction, nazwa: str):
        cursor.execute("SELECT * FROM postacie WHERE user_id = ? AND nazwa = ?", (interaction.user.id, nazwa))
        postac = cursor.fetchone()
        
        if not postac:
            await interaction.response.send_message("❌ Nie znaleziono takiej postaci.", ephemeral=True)
            return

        embed = discord.Embed(title=f"📜 Karta Postaci: {postac[1]}", color=0x2b2d31)
        embed.add_field(name="Zasoby i Informacje", value=f"**Origin:** {postac[2]}\n**Career:** {postac[3]}\n**Fate:** {postac[4]} | **XP:** {postac[5]}", inline=False)
        
        cechy_tekst = (
            f"**WS** [{postac[6]}] ➡️ Melee: {postac[14]} | Defence: {postac[15]}\n"
            f"**BS** [{postac[7]}] ➡️ Shooting: {postac[16]} | Throwing: {postac[17]}\n"
            f"**S** [{postac[8]}] ➡️ Brawn: {postac[18]} | Toil: {postac[19]}\n"
            f"**T** [{postac[9]}] ➡️ Survival: {postac[20]} | Endurance: {postac[21]}\n"
            f"**I** [{postac[10]}] ➡️ Awareness: {postac[22]} | Dexterity: {postac[23]}\n"
            f"**Ag** [{postac[11]}] ➡️ Athletics: {postac[24]} | Stealth: {postac[25]}\n"
            f"**Re** [{postac[12]}] ➡️ Willpower: {postac[26]} | Recall: {postac[27]}\n"
            f"**Fel** [{postac[13]}] ➡️ Leadership: {postac[28]} | Charm: {postac[29]}"
        )
        embed.add_field(name="⚔️ Statystyki", value=cechy_tekst, inline=False)
        await interaction.response.send_message(embed=embed)

    # --- USUWANIE ---
    @app_commands.command(name="postac_usun", description="Usuń postać")
    @app_commands.autocomplete(nazwa=postac_autocomplete)
    async def postac_usun(self, interaction: discord.Interaction, nazwa: str):
        cursor.execute("DELETE FROM postacie WHERE user_id = ? AND nazwa = ?", (interaction.user.id, nazwa))
        if cursor.rowcount == 0:
            await interaction.response.send_message("❌ Nie posiadasz takiej postaci.", ephemeral=True)
        else:
            conn.commit()
            await interaction.response.send_message(f"💀 Postać **{nazwa}** została skasowana.", ephemeral=True)

    # --- ADMIN ---
    @app_commands.command(name="admin_postacie", description="[ADMIN] Wszystkie postacie")
    @commands.is_owner()
    async def admin_postacie(self, interaction: discord.Interaction):
        cursor.execute("SELECT nazwa, origin, career, user_id FROM postacie")
        wszystkie = cursor.fetchall()
        if not wszystkie:
            await interaction.response.send_message("Baza jest pusta.", ephemeral=True)
            return
            
        lista = "\n".join([f"• **{p[0]}** (Origin: {p[1]}) - gracz: <@{p[3]}>" for p in wszystkie])
        embed = discord.Embed(title="👑 Wszystkie postacie na serwerze", description=lista, color=0xFFD700)
        await interaction.response.send_message(embed=embed, ephemeral=True)
        
        # --- AUTOCOMPLETE DLA ADMINA (WIDZI WSZYSTKIE POSTACIE) ---
    async def admin_postac_autocomplete(self, interaction: discord.Interaction, current: str):
        cursor.execute("SELECT nazwa FROM postacie")
        postacie = cursor.fetchall()
        unikalne = list(set([p[0] for p in postacie if current.lower() in p[0].lower()]))
        return [app_commands.Choice(name=nazwa, value=nazwa) for nazwa in unikalne][:25]

    # --- ADMIN: POKAZYWANIE DOWOLNEJ KARTY ---
    @app_commands.command(name="admin_pokaz", description="[ADMIN] Wyświetla kartę dowolnego gracza")
    @app_commands.autocomplete(nazwa=admin_postac_autocomplete)
    @commands.is_owner()
    async def admin_pokaz(self, interaction: discord.Interaction, nazwa: str):
        cursor.execute("SELECT * FROM postacie WHERE nazwa = ?", (nazwa,))
        postac = cursor.fetchone()
        
        if not postac:
            await interaction.response.send_message("❌ Nie znaleziono takiej postaci na serwerze.", ephemeral=True)
            return

        embed = discord.Embed(title=f"📜 [ADMIN] Karta Postaci: {postac[1]}", color=0xFF0000)
        embed.add_field(name="Zasoby i Informacje", value=f"**Gracz:** <@{postac[0]}>\n**Origin:** {postac[2]}\n**Career:** {postac[3]}\n**Fate:** {postac[4]} | **XP:** {postac[5]}", inline=False)
        
        cechy_tekst = (
            f"**WS** [{postac[6]}] ➡️ Melee: {postac[14]} | Defence: {postac[15]}\n"
            f"**BS** [{postac[7]}] ➡️ Shooting: {postac[16]} | Throwing: {postac[17]}\n"
            f"**S** [{postac[8]}] ➡️ Brawn: {postac[18]} | Toil: {postac[19]}\n"
            f"**T** [{postac[9]}] ➡️ Survival: {postac[20]} | Endurance: {postac[21]}\n"
            f"**I** [{postac[10]}] ➡️ Awareness: {postac[22]} | Dexterity: {postac[23]}\n"
            f"**Ag** [{postac[11]}] ➡️ Athletics: {postac[24]} | Stealth: {postac[25]}\n"
            f"**Re** [{postac[12]}] ➡️ Willpower: {postac[26]} | Recall: {postac[27]}\n"
            f"**Fel** [{postac[13]}] ➡️ Leadership: {postac[28]} | Charm: {postac[29]}"
        )
        embed.add_field(name="⚔️ Statystyki", value=cechy_tekst, inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    # --- ADMIN: EDYCJA DOWOLNEJ POSTACI ---
    @app_commands.command(name="admin_edytuj", description="[ADMIN] Otwiera panel edycji dowolnej postaci")
    @app_commands.autocomplete(nazwa=admin_postac_autocomplete)
    @commands.is_owner()
    async def admin_edytuj(self, interaction: discord.Interaction, nazwa: str):
        cursor.execute("SELECT * FROM postacie WHERE nazwa = ?", (nazwa,))
        row = cursor.fetchone()
        
        if not row:
            await interaction.response.send_message("❌ Nie znaleziono takiej postaci na serwerze.", ephemeral=True)
            return

        kolumny = ["user_id", "nazwa", "origin", "career", "fate", "xp", "ws", "bs", "s", "t", "i", "ag", "re", "fel", "melee", "defence", "shooting", "throwing", "brawn", "toil", "survival", "endurance", "awareness", "dexterity", "athletics", "stealth", "willpower", "recall", "leadership", "charm"]
        dane = dict(zip(kolumny, row))

        owner_id = row[0]

        view = KartaView(owner_id, nazwa, dane)
        embed = discord.Embed(
            title=f"🛠️ [ADMIN] Panel Edycji: {nazwa}",
            description=f"Edytujesz postać gracza <@{owner_id}>. Rozwiń menu poniżej.",
            color=0xFF0000
        )
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

async def setup(bot):
    await bot.add_cog(PostacieCog(bot))