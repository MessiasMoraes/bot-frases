"""Webhook do robô do Telegram para rodar na Vercel (serverless).

A Vercel não mantém processo rodando 24h, então o polling não funciona lá.
Neste formato, o Telegram chama esta função a cada mensagem nova:

    https://<projeto-na-vercel>/api/webhook

Variáveis de ambiente na Vercel:
- TELEGRAM_BOT_TOKEN (obrigatória): token novo gerado no BotFather.
- TELEGRAM_WEBHOOK_SECRET (opcional, recomendado): texto secreto qualquer;
  o mesmo valor deve ser passado no setWebhook como secret_token.

O preset Python da Vercel roda um app ASGI/WSGI: quem ele chama é o `app`
abaixo, apontado em pyproject.toml ([tool.vercel] entrypoint). A classe
`handler` (formato antigo de função em /api) fica mantida com a mesma lógica.
"""

import asyncio
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from telegram import Update  # noqa: E402

from bot import criar_aplicacao  # noqa: E402


async def _processar(dados: dict):
    aplicacao = criar_aplicacao()
    await aplicacao.initialize()
    try:
        update = Update.de_json(dados, aplicacao.bot)
        await aplicacao.process_update(update)
    finally:
        await aplicacao.shutdown()


def _segredo_confere(recebido) -> bool:
    segredo = os.environ.get("TELEGRAM_WEBHOOK_SECRET")
    return not segredo or recebido == segredo


# Rota de autoconfiguração: abrir /api/configurar?chave=frases2027 faz o
# próprio app chamar o setWebhook do Telegram usando o token já salvo na
# Vercel, sem ninguém precisar montar URL com o token no celular.
_CHAVE_CONFIGURAR = os.environ.get("CONFIGURAR_CHAVE", "frases2027")
_URL_WEBHOOK = "https://bot-frases-jbwf.vercel.app/api/webhook"


def _configurar_webhook() -> tuple[int, dict]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        return 500, {"ok": False, "erro": "TELEGRAM_BOT_TOKEN não cadastrado na Vercel"}

    dados = {"url": _URL_WEBHOOK}
    segredo = os.environ.get("TELEGRAM_WEBHOOK_SECRET")
    if segredo:
        dados["secret_token"] = segredo

    pedido = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/setWebhook",
        data=json.dumps(dados).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=15) as resposta:
            resultado = json.loads(resposta.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        # O Telegram responde JSON também no erro (ex.: token inválido).
        try:
            resultado = json.loads(e.read().decode("utf-8"))
        except Exception:
            return 502, {"ok": False, "erro": "Telegram recusou a configuração"}
    except Exception:
        # Nunca devolver a exceção: a URL do pedido contém o token.
        return 502, {"ok": False, "erro": "Não consegui falar com o Telegram"}

    # Só os campos seguros da resposta — nunca o token.
    seguro = {
        chave: resultado.get(chave)
        for chave in ("ok", "result", "description", "error_code")
        if chave in resultado
    }
    seguro["webhook"] = _URL_WEBHOOK
    return (200 if resultado.get("ok") else 502), seguro


def _eh_configurar(caminho: str, query: str) -> tuple[bool, bool]:
    """Retorna (é a rota /api/configurar, chave confere)."""
    if not caminho.rstrip("/").endswith("/api/configurar"):
        return False, False
    chave = urllib.parse.parse_qs(query).get("chave", [""])[0]
    return True, chave == _CHAVE_CONFIGURAR


# ================== ASGI (preset Python da Vercel) ==================

async def _responder_asgi(send, codigo: int, dados: dict):
    corpo = json.dumps(dados).encode("utf-8")
    await send({
        "type": "http.response.start",
        "status": codigo,
        "headers": [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(corpo)).encode("ascii")),
        ],
    })
    await send({"type": "http.response.body", "body": corpo})


async def app(scope, receive, send):
    """Entrypoint ASGI apontado no pyproject.toml ([tool.vercel])."""
    if scope.get("type") != "http":
        return

    metodo = scope.get("method", "GET").upper()
    if metodo == "GET":
        eh_configurar, chave_ok = _eh_configurar(
            scope.get("path", ""),
            scope.get("query_string", b"").decode("latin-1"),
        )
        if eh_configurar:
            if not chave_ok:
                await _responder_asgi(send, 403, {"ok": False, "erro": "chave errada"})
                return
            codigo, resultado = await asyncio.to_thread(_configurar_webhook)
            await _responder_asgi(send, codigo, resultado)
            return
        await _responder_asgi(send, 200, {"ok": True, "bot": "Frases de Messias"})
        return
    if metodo != "POST":
        await _responder_asgi(send, 405, {"ok": False})
        return

    cabecalhos = {
        nome.decode("latin-1").lower(): valor.decode("latin-1")
        for nome, valor in scope.get("headers", [])
    }
    if not _segredo_confere(cabecalhos.get("x-telegram-bot-api-secret-token")):
        await _responder_asgi(send, 403, {"ok": False})
        return

    corpo = b""
    while True:
        mensagem = await receive()
        if mensagem["type"] == "http.disconnect":
            return
        corpo += mensagem.get("body", b"")
        if not mensagem.get("more_body"):
            break

    try:
        dados = json.loads(corpo.decode("utf-8") or "{}")
        await _processar(dados)
    except Exception as e:  # responde 200 para o Telegram não repetir sem parar
        print(f"Erro no webhook: {e}")
    await _responder_asgi(send, 200, {"ok": True})


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        partes = urllib.parse.urlsplit(self.path)
        eh_configurar, chave_ok = _eh_configurar(partes.path, partes.query)
        if eh_configurar:
            if not chave_ok:
                self._responder(403, {"ok": False, "erro": "chave errada"})
                return
            codigo, resultado = _configurar_webhook()
            self._responder(codigo, resultado)
            return
        self._responder(200, {"ok": True, "bot": "Frases de Messias"})

    def do_POST(self):
        if not _segredo_confere(self.headers.get("X-Telegram-Bot-Api-Secret-Token")):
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
