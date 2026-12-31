"""Webhook do robô do Telegram para rodar na Vercel (serverless).

A Vercel não mantém processo rodando 24h, então o polling não funciona lá.
Neste formato, o Telegram chama esta função a cada mensagem nova:

    https://<projeto-na-vercel>/api/webhook

Variáveis de ambiente na Vercel:
- TELEGRAM_BOT_TOKEN (obrigatória): token novo gerado no BotFather.
- TELEGRAM_WEBHOOK_SECRET (opcional, recomendado): texto secreto qualquer;
  o mesmo valor deve ser passado no setWebhook como secret_token.
"""

import asyncio
import json
import os
import sys
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from telegram import Update  # noqa: E402

from bot import criar_aplicacao  # noqa: E402


async def _processar(dados: dict):
    app = criar_aplicacao()
    await app.initialize()
    try:
        update = Update.de_json(dados, app.bot)
        await app.process_update(update)
    finally:
        await app.shutdown()


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self._responder(200, {"ok": True, "bot": "Frases de Messias"})

    def do_POST(self):
        segredo = os.environ.get("TELEGRAM_WEBHOOK_SECRET")
        if segredo and self.headers.get("X-Telegram-Bot-Api-Secret-Token") != segredo:
            self._responder(403, {"ok": False})
            return

        tamanho = int(self.headers.get("Content-Length") or 0)
        corpo = self.rfile.read(tamanho) if tamanho else b"{}"
        try:
            dados = json.loads(corpo.decode("utf-8"))
            asyncio.run(_processar(dados))
        except Exception as e:  # responde 200 para o Telegram não repetir sem parar
            print(f"Erro no webhook: {e}")
        self._responder(200, {"ok": True})

    def _responder(self, codigo: int, dados: dict):
        corpo = json.dumps(dados).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)
