"""Robô do Telegram do Frases de Messias (@frasesdemessiasbot).

Roda de dois jeitos:
- Na Vercel (produção): como webhook, em api/webhook.py.
- Localmente (teste): `python bot.py`, usando polling.

O token NUNCA fica no código: ele é lido da variável de ambiente
TELEGRAM_BOT_TOKEN (na Vercel: Settings → Environment Variables).
"""

import logging
import os
import random

import requests
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

# ================== CONFIGURAÇÕES ==================
PROJECT_ID = "frases-de-messias-ca952"
SITE = "https://frasesdemessias.com.br"
URL_CRIAR_IMAGEM = f"{SITE}/criar-imagem.html"
URL_CRIAR_VIDEO = f"{SITE}/criar-video.html"

CATEGORIAS = [
    "Motivação", "Fé", "Amor", "Bom Dia", "Boa Noite",
    "Esperança", "Família", "Gratidão", "Reflexão",
    "Sucesso", "Vida", "Amizade",
]
# ===================================================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)


def buscar_frases(categoria: str = None):
    """Busca frases no Firestore do site (leitura pública, sem chave)."""
    url = (
        f"https://firestore.googleapis.com/v1/projects/{PROJECT_ID}"
        "/databases/(default)/documents/frases?pageSize=300"
    )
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

            frases.append({"texto": texto, "categoria": cat, "autor": autor})

        return frases
    except Exception as e:
        print(f"Erro ao buscar frases: {e}")
        return []


def pegar_frase_aleatoria(categoria: str = None):
    frases = buscar_frases(categoria)
    if not frases:
        return None
    return random.choice(frases)


def teclado_menu():
    """Menu principal: categorias + editores (Mini App) + site."""
    keyboard = []
    for i in range(0, len(CATEGORIAS), 2):
        row = [InlineKeyboardButton(CATEGORIAS[i], callback_data=f"cat_{CATEGORIAS[i]}")]
        if i + 1 < len(CATEGORIAS):
            row.append(
                InlineKeyboardButton(CATEGORIAS[i + 1], callback_data=f"cat_{CATEGORIAS[i + 1]}")
            )
        keyboard.append(row)

    keyboard.append([InlineKeyboardButton("🎲 Frase Aleatória", callback_data="frase_aleatoria")])
    # Editores do site abrindo dentro do Telegram (Mini App)
    keyboard.append([
        InlineKeyboardButton("🎨 Criar imagem", web_app=WebAppInfo(url=URL_CRIAR_IMAGEM)),
        InlineKeyboardButton("🎬 Criar vídeo", web_app=WebAppInfo(url=URL_CRIAR_VIDEO)),
    ])
    keyboard.append([InlineKeyboardButton("🌐 Site", url=SITE)])
    return InlineKeyboardMarkup(keyboard)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto = (
        "✨ *Bem-vindo ao Frases de Messias!*\n\n"
        "Escolha uma categoria, peça uma frase aleatória ou crie sua própria "
        "imagem e vídeo com frase, sem sair do Telegram:\n\n"
        "Comandos: /frase · /imagem · /video"
    )
    await update.message.reply_text(texto, reply_markup=teclado_menu(), parse_mode="Markdown")


async def frase_comando(update: Update, context: ContextTypes.DEFAULT_TYPE):
    frase = pegar_frase_aleatoria()
    if not frase:
        await update.message.reply_text(
            "Desculpe, não consegui buscar uma frase no momento. Tente novamente."
        )
        return

    texto = f"💬 *{frase['texto']}*\n\n— {frase['autor']}\n📂 {frase['categoria']}"
    await update.message.reply_text(texto, parse_mode="Markdown")


async def imagem_comando(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[
        InlineKeyboardButton("🎨 Abrir o editor de imagem", web_app=WebAppInfo(url=URL_CRIAR_IMAGEM))
    ]]
    await update.message.reply_text(
        "🎨 Crie sua imagem com frase no editor do Frases de Messias:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def video_comando(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[
        InlineKeyboardButton("🎬 Abrir o editor de vídeo", web_app=WebAppInfo(url=URL_CRIAR_VIDEO))
    ]]
    await update.message.reply_text(
        "🎬 Crie seu vídeo com frase (e voz lendo a frase) no editor do Frases de Messias:",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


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
    keyboard = [
        [InlineKeyboardButton("🔄 Outra frase", callback_data=data)],
        [
            InlineKeyboardButton("🎨 Criar imagem", web_app=WebAppInfo(url=URL_CRIAR_IMAGEM)),
            InlineKeyboardButton("🎬 Criar vídeo", web_app=WebAppInfo(url=URL_CRIAR_VIDEO)),
        ],
        [InlineKeyboardButton("🏠 Menu principal", callback_data="menu")],
    ]
    await query.edit_message_text(
        texto, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode="Markdown"
    )


async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "✨ *Frases de Messias*\n\nEscolha uma categoria ou crie sua imagem/vídeo:",
        reply_markup=teclado_menu(),
        parse_mode="Markdown",
    )


def criar_aplicacao() -> Application:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "Variável de ambiente TELEGRAM_BOT_TOKEN não definida. "
            "Na Vercel: Settings → Environment Variables."
        )
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("frase", frase_comando))
    app.add_handler(CommandHandler("imagem", imagem_comando))
    app.add_handler(CommandHandler("video", video_comando))
    app.add_handler(CallbackQueryHandler(button_handler, pattern="^(cat_|frase_aleatoria)"))
    app.add_handler(CallbackQueryHandler(menu_handler, pattern="^menu$"))
    return app


def main():
    """Uso local (teste): polling. Em produção na Vercel, quem roda é o webhook."""
    app = criar_aplicacao()
    print("Bot iniciado com sucesso (polling local)!")
    app.run_polling()


if __name__ == "__main__":
    main()
