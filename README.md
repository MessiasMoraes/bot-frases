# Bot Frases de Messias (Telegram)

Robô **@frasesdemessiasbot**: frases por categoria, frase aleatória e os
editores de imagem e vídeo do site abrindo dentro do Telegram (Mini App).

- Site: https://frasesdemessias.com.br
- Editor de imagem: https://frasesdemessias.com.br/criar-imagem.html
- Editor de vídeo: https://frasesdemessias.com.br/criar-video.html

## Comandos

- `/start` — menu com categorias, 🎨 Criar imagem, 🎬 Criar vídeo e 🌐 Site
- `/frase` — frase aleatória
- `/imagem` — abre o editor de imagem
- `/video` — abre o editor de vídeo

## Como roda (Vercel, webhook)

A Vercel não mantém processo rodando 24h, então o bot roda como **webhook**:
o Telegram chama `api/webhook.py` a cada mensagem nova. O
`pyproject.toml` aponta o entrypoint do preset Python da Vercel para o
app ASGI desse arquivo (`api.webhook:app`) e lista as dependências —
sem ele o deploy falha com `PYTHON_ENTRYPOINT_NOT_FOUND`.

1. Gere um token novo no **@BotFather** (`/revoke` no bot gera outro e
   cancela o antigo — importante porque o token antigo ficou exposto no
   código público).
2. Na Vercel, no projeto do bot: **Settings → Environment Variables** e
   crie `TELEGRAM_BOT_TOKEN` com o token novo (nunca coloque o token no
   código nem no GitHub).
3. Opcional, recomendado: crie também `TELEGRAM_WEBHOOK_SECRET` com um
   texto secreto qualquer.
4. Faça o deploy e aponte o Telegram para o webhook. Jeito fácil: abra
   no navegador o endereço de autoconfiguração — o próprio app chama o
   `setWebhook` usando o token já salvo na Vercel, sem montar URL com o
   token:

   ```
   https://bot-frases-jbwf.vercel.app/api/configurar?chave=frases2027
   ```

   Deve responder `{"ok": true, "result": true, "description": "Webhook
   was set", ...}`. A chave pode ser trocada pela variável
   `CONFIGURAR_CHAVE` na Vercel.

5. Teste mandando `/start` para o @frasesdemessiasbot.

## Teste local (opcional)

```bash
pip install -r requirements.txt
TELEGRAM_BOT_TOKEN=<token> python bot.py
```

Isso roda em modo polling, só para teste no computador. Não rode polling
ao mesmo tempo que o webhook estiver ativo.
