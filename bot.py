import requests
import random
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# ================== CONFIGURAÇÕES ==================
TOKEN = "8378902188:AAFv8v3s4CLldfSPzsMJUjOsH_eS5iYVR-s"

PROJECT_ID = "frases-de-messias-ca952"
API_KEY = "AIzaSyAdPWj_82SH4EqALPRApgUYuLdxGgl-DGA"

# Categorias principais do seu site
CATEGORIAS = [
    "Motivação", "Fé", "Amor", "Bom Dia", "Boa Noite",
    "Esperança", "Família", "Gratidão", "Reflexão",
    "Sucesso", "Vida", "Amizade"
]

# ===================================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

def buscar_frases(categoria: str = None):
    """Busca frases no Firebase"""
    url = f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}/databases/(default)/documents/frases?key={API_KEY}&pageSize=300"
    
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        frases = []
        for doc in data.get("documents", []):
            fields = doc.get("fields", {})
            texto = fields.get("texto", {}).get("stringValue", "").strip()
            cat = fields.get("categoria", {}).get("stringValue", "").strip()
            autor = fields.get("autor", {}).get("stringValue", "Messias").strip()
            
            if not texto:
                continue
                
            if categoria and cat.lower() != categoria.lower():
                continue
                
            frases.append({
                "texto": texto,
                "categoria": cat,
                "autor": autor
            })
            
        return frases
    except Exception as e:
        print(f"Erro ao buscar frases: {e}")
        return []

def pegar_frase_aleatoria(categoria: str = None):
    frases = buscar_frases(categoria)
    if not frases:
        return None
    return random.choice(frases)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = []
    # Cria botões em linhas de 2
    for i in range(0, len(CATEGORIAS), 2):
        row = []
        row.append(InlineKeyboardButton(CATEGORIAS[i], callback_data=f"cat_{CATEGORIAS[i]}"))
        if i + 1 < len(CATEGORIAS):
            row.append(InlineKeyboardButton(CATEGORIAS[i+1], callback_data=f"cat_{CATEGORIAS[i+1]}"))
        keyboard.append(row)
    
    keyboard.append([InlineKeyboardButton("🎲 Frase Aleatória", callback_data="frase_aleatoria")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    texto = (
        "✨ *Bem-vindo ao Frases de Messias!*\n\n"
        "Escolha uma categoria abaixo ou peça uma frase aleatória:\n\n"
        "Você também pode usar o comando /frase"
    )
    
    await update.message.reply_text(texto, reply_markup=reply_markup, parse_mode="Markdown")

async def frase_comando(update: Update, context: ContextTypes.DEFAULT_TYPE):
    frase = pegar_frase_aleatoria()
    
    if not frase:
        await update.message.reply_text("Desculpe, não consegui buscar uma frase no momento. Tente novamente.")
        return
    
    texto = f"💬 *{frase['texto']}*\n\n— {frase['autor']}\n📂 {frase['categoria']}"
    await update.message.reply_text(texto, parse_mode="Markdown")

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data
    
    if data == "frase_aleatoria":
        frase = pegar_frase_aleatoria()
        titulo = "🎲 Frase Aleatória"
    elif data.startswith("cat_"):
        categoria = data[4:]
        frase = pegar_frase_aleatoria(categoria)
        titulo = f"📂 {categoria}"
    else:
        return
    
    if not frase:
        await query.edit_message_text("Não encontrei frases nessa categoria no momento.")
        return
    
    texto = f"{titulo}\n\n💬 *{frase['texto']}*\n\n— {frase['autor']}"
    
    # Botão para pedir outra frase
    keyboard = [
        [InlineKeyboardButton("🔄 Outra frase", callback_data=data)],
        [InlineKeyboardButton("🏠 Menu principal", callback_data="menu")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await query.edit_message_text(texto, reply_markup=reply_markup, parse_mode="Markdown")

async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    # Reutiliza a lógica do start
    keyboard = []
    for i in range(0, len(CATEGORIAS), 2):
        row = []
        row.append(InlineKeyboardButton(CATEGORIAS[i], callback_data=f"cat_{CATEGORIAS[i]}"))
        if i + 1 < len(CATEGORIAS):
            row.append(InlineKeyboardButton(CATEGORIAS[i+1], callback_data=f"cat_{CATEGORIAS[i+1]}"))
        keyboard.append(row)
    
    keyboard.append([InlineKeyboardButton("🎲 Frase Aleatória", callback_data="frase_aleatoria")])
    
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    texto = (
        "✨ *Frases de Messias*\n\n"
        "Escolha uma categoria:"
    )
    
    await query.edit_message_text(texto, reply_markup=reply_markup, parse_mode="Markdown")

def main():
    app = Application.builder().token(TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("frase", frase_comando))
    app.add_handler(CallbackQueryHandler(button_handler, pattern="^(cat_|frase_aleatoria)"))
    app.add_handler(CallbackQueryHandler(menu_handler, pattern="^menu$"))
    
    print("Bot iniciado com sucesso!")
    app.run_polling()

if __name__ == "__main__":
    main()
