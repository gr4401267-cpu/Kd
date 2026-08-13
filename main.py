import os
import discord
from discord.ext import commands
from discord.ui import Button, View, Select

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Banco de dados temporário na memória
USER_BALANCES = {}  # Guarda o saldo dos usuários {id_usuario: saldo}
AVAILABLE_SLOTS = {
    "14:00 - Bermuda Solo (R$ 2,00)": 12,
    "15:00 - Bermuda Solo (R$ 2,00)": 12,
    "16:00 - Bermuda Duo (R$ 4,00)": 6
}

@bot.event
async def on_ready():
    print(f"🤖 Bot Diário EZ Oficial rodando como {bot.user.name}!")
    await bot.change_presence(activity=discord.Game(name="Diário EZ | !painel"))

# --- PAINEL PRINCIPAL DO JOGADOR ---

class EzMainView(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="💳 Meu Saldo", style=discord.ButtonStyle.secondary, custom_id="btn_saldo", emoji="💰")
    async def saldo_button(self, interaction: discord.Interaction, button: Button):
        user_id = interaction.user.id
        saldo = USER_BALANCES.get(user_id, 0.0)
        
        embed = discord.Embed(
            title="🏦 CARTEIRA DIÁRIO EZ",
            description=f"Olá {interaction.user.mention}, confira seu saldo atual abaixo:",
            color=0x00D2D3
        )
        embed.add_field(name="Saldo Atual:", value=f"**R$ {saldo:.2f}**", inline=False)
        embed.set_footer(text="Para recarregar seu saldo, abra um ticket no canal de suporte.")
        
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="🎮 Comprar Vaga", style=discord.ButtonStyle.success, custom_id="btn_vagas", emoji="🎟️")
    async def vagas_button(self, interaction: discord.Interaction, button: Button):
        select_view = View()
        options = []
        
        for hor, vagas in AVAILABLE_SLOTS.items():
            options.append(discord.SelectOption(
                label=hor,
                description=f"Vagas restantes: {vagas}",
                value=hor
            ))
            
        select = Select(placeholder="Escolha o horário da sua sala...", options=options)

        async def select_callback(inter: discord.Interaction):
            escolha = select.values[0]
            user_id = inter.user.id
            saldo = USER_BALANCES.get(user_id, 0.0)
            preco = 2.00 if "Solo" in escolha else 4.00

            if saldo < preco:
                await inter.response.send_message(f"❌ **Saldo insuficiente!** Você precisa de R$ {preco:.2f} para comprar esta vaga.", ephemeral=True)
                return

            if AVAILABLE_SLOTS[escolha] <= 0:
                await inter.response.send_message("❌ **Esgotado!** As vagas para este horário já acabaram.", ephemeral=True)
                return

            # Efetua a compra da vaga
            USER_BALANCES[user_id] -= preco
            AVAILABLE_SLOTS[escolha] -= 1

            embed_sucesso = discord.Embed(
                title="✅ VAGA CONFIRMADA!",
                description=f"Você comprou uma vaga para **{escolha}**.\nO ID e a Senha serão enviados no seu privado antes da partida.",
                color=0x2ED573
            )
            embed_sucesso.add_field(name="Saldo Restante:", value=f"R$ {USER_BALANCES[user_id]:.2f}")
            await inter.response.send_message(embed=embed_sucesso, ephemeral=True)

        select.callback = select_callback
        select_view.add_item(select)
        await interaction.response.send_message("Selecione o horário desejado:", view=select_view, ephemeral=True)

    @discord.ui.button(label="📜 Regras", style=discord.ButtonStyle.primary, custom_id="btn_regras", emoji="📋")
    async def regras_button(self, interaction: discord.Interaction, button: Button):
        embed = discord.Embed(
            title="• REGRAS - DIÁRIO EZ",
            description="**Atualizado: 13/07/2026 08:30**\n\n"
                        "• Nível mínimo 20 | Replay ativo | Full Mobile\n"
                        "• Proibido nick invisível ou amizade na partida\n"
                        "• Proibido uso de hack, auxílio de mira ou vantagens\n\n"
                        "**🚫 PERSONAGENS PROIBIDOS:**\nSônia, Misha, Íris, Ryden, A124, Nero, Oscar, Skyler\n\n"
                        "**🚫 ARMAS PROIBIDAS:**\nCarga Extra, MAG-7, Trogon, M590, Lançadores e Snipers\n\n"
                        "**🚫 TRANSPORTES PROIBIDOS:**\nCavalo e Carro Monstro",
            color=0xFF5500
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


# --- COMANDOS ADMINISTRATIVOS (DONO DA SALA) ---

@bot.command(name="painel")
@commands.has_permissions(administrator=True)
async def painel(ctx):
    """Envia o painel interativo no canal do campeonato"""
    await ctx.message.delete()
    embed = discord.Embed(
        title="🏆 CENTRAL DIÁRIO EZ - APOSTADO FF",
        description="Bem-vindo ao sistema automático do **Diário EZ**!\n\n"
                    "Clique nos botões abaixo para verificar seu saldo, consultar as regras do campeonato ou comprar vagas nas salas de hoje.",
        color=0xFF5500
    )
    embed.set_footer(text="Sistema Automático de Apostados • Horário de Brasília")
    
    await ctx.send(embed=embed, view=EzMainView())

@bot.command(name="addsaldo")
@commands.has_permissions(administrator=True)
async def addsaldo(ctx, membro: discord.Member, quantia: float):
    """Comando para o Admin adicionar saldo após recarga Pix ou premiação de Kills/Booyah"""
    user_id = membro.id
    USER_BALANCES[user_id] = USER_BALANCES.get(user_id, 0.0) + quantia
    
    await ctx.send(f"✅ **Sucesso!** Foi adicionado **R$ {quantia:.2f}** ao saldo de {membro.mention}. Saldo Atual: **R$ {USER_BALANCES[user_id]:.2f}**")

TOKEN = os.environ.get("DISCORD_TOKEN")
bot.run(TOKEN)
