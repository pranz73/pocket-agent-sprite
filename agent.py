#!/usr/bin/env python3
"""Pocket Agent: personal agent on a Fly.io Sprite.
Uses a Sprites connector (OpenRouter, managed) through the gateway.
No API key ever enters this Sprite: the gateway attaches the credential.
"""
import json, os, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer
from datetime import datetime, timezone

GATEWAYS = ["http://sprite.internal/v1/gateway", "https://api.sprites.dev/v1/gateway"]
NOTES = os.environ.get("NOTES_PATH", os.path.join(os.path.expanduser("~"), "pocket-notes.json"))

def gateway_list():
    for base in GATEWAYS:
        try:
            with urllib.request.urlopen(base + "/list", timeout=10) as r:
                return base, json.loads(r.read())
        except Exception:
            continue
    return None, {}

def find_openrouter():
    base, data = gateway_list()
    conns = data.get("connections") or data.get("connected") or []
    for c in conns:
        if "openrouter" in json.dumps(c).lower():
            return c.get("gateway_base_url") or (base + "/openrouter/" + c.get("id", ""))
    return None

def ask_model(prompt):
    url = find_openrouter()
    if not url:
        return None, "OpenRouter connector not connected to this Sprite yet."
    body = json.dumps({
        "model": os.environ.get("MODEL", "particle-ai/particle-1:free"),
        "messages": [
            {"role": "system", "content": "You are Pocket Agent, a warm personal assistant. Answer briefly in the user's language."},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": 300,
    }).encode()
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            j = json.loads(r.read())
        return j["choices"][0]["message"]["content"], None
    except urllib.error.HTTPError as e:
        return None, f"connector HTTP {e.code}: {e.read().decode()[:200]}"
    except Exception as e:
        return None, str(e)

def load_notes():
    try: return json.load(open(NOTES))
    except Exception: return []

def save_note(text):
    notes = load_notes()
    notes.append({"at": datetime.now(timezone.utc).isoformat(), "text": text})
    json.dump(notes, open(NOTES, "w"), indent=2)
    return notes

PAGE = """<!doctype html><title>Pocket Agent</title>
<body style="font-family:system-ui;max-width:640px;margin:40px auto;padding:0 16px">
<h1>🎄 Pocket Agent</h1>
<p>Personal agent living on a Fly.io Sprite. It calls OpenRouter through a
Sprites connector &mdash; the API key never enters this machine.</p>
<form id=f><input id=q size=50 placeholder="Ask me anything, or: note: buy coffee">
<button>Ask</button></form>
<pre id=out style="white-space:pre-wrap"></pre>
<script>
f.onsubmit=async e=>{e.preventDefault();out.textContent='thinking…';
 const r=await fetch('/ask',{method:'POST',body:JSON.stringify({q:q.value})});
 out.textContent=(await r.json()).answer;}
</script></body>"""

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            base, data = gateway_list()
            body = json.dumps({"ok": True, "gateway": base,
                               "openrouter_connected": find_openrouter() is not None}).encode()
            self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(body); return
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers()
        self.wfile.write(PAGE.encode())
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        q = json.loads(self.rfile.read(n) or b"{}").get("q", "").strip()
        if q.lower().startswith("note:"):
            notes = save_note(q[5:].strip())
            ans = f"Saved. You now have {len(notes)} note(s) on this Sprite."
        elif q.lower() in ("notes", "my notes"):
            ans = "\n".join("- " + x["text"] for x in load_notes()) or "No notes yet."
        else:
            ans, err = ask_model(q)
            if err: ans = "Connector error: " + err
        body = json.dumps({"answer": ans}).encode()
        self.send_response(200); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(body)
    def log_message(self, *a): pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"Pocket Agent on :{port}", flush=True)
    HTTPServer(("0.0.0.0", port), H).serve_forever()
