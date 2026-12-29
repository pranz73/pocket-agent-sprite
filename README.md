# Pocket Agent 🎄

A personal agent that lives on a Fly.io **Sprite** and calls **OpenRouter**
through a **Sprites connector** — the API key never enters the Sprite; the
gateway attaches the credential and the access policy decides which Sprites
may use it.

Built during Fly.io Hack-mas (Dec 26, 2026 – Jan 1, 2027).

## What it does
- Answers questions via the OpenRouter connector (`particle-ai/particle-1:free`, env `MODEL` to change).
- Keeps personal notes on the Sprite's persistent disk (`note: ...`, then `notes`).
- `/health` proves the connector is connected without exposing any key.

## Run
```sh
python3 agent.py   # PORT env, default 8080
```
Stdlib only, no dependencies. Connector discovery: `GET <gateway>/list`
(Sprites 2 `http://sprite.internal/v1/gateway`, Sprites 1
`https://api.sprites.dev/v1/gateway`), then
`POST <gateway_base_url>/v1/chat/completions` with no Authorization header.
