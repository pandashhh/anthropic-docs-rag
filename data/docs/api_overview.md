# Anthropic Messages API — Übersicht

## Grundstruktur einer Anfrage

```python
import anthropic

client = anthropic.Anthropic(api_key="sk-ant-...")

response = client.messages.create(
    model="claude-sonnet-4-6",    # Pflicht: Modell-ID
    max_tokens=1024,               # Pflicht: maximale Ausgabe-Token
    system="Du bist ein Assistent.",  # Optional: System-Prompt
    messages=[                     # Pflicht: Konversations-History
        {"role": "user", "content": "Hallo!"}
    ]
)

print(response.content[0].text)
```

---

## Alle Parameter

### Pflichtparameter

| Parameter | Typ | Beschreibung |
|-----------|-----|--------------|
| `model` | string | Modell-ID, z.B. `claude-sonnet-4-6` |
| `max_tokens` | int | Max. Output-Token (1–8192, bei Opus bis 32768) |
| `messages` | list | Liste von `{role, content}` Dicts |

### Optionale Parameter

| Parameter | Typ | Standard | Beschreibung |
|-----------|-----|---------|--------------|
| `system` | string/list | – | System-Prompt |
| `temperature` | float | 1.0 | Kreativität (0.0–1.0) |
| `top_p` | float | – | Nucleus Sampling |
| `top_k` | int | – | Top-K Sampling |
| `stop_sequences` | list[str] | – | Tokens die Generation stoppen |
| `tools` | list | – | Tool-Definitionen für Function Calling |
| `tool_choice` | dict | auto | Steuerung des Tool-Einsatzes |
| `metadata` | dict | – | User-ID für Missbrauchsschutz |

---

## Messages-Format

```python
# Einfache Text-Nachricht
{"role": "user", "content": "Hallo"}

# Multi-Turn Konversation
messages = [
    {"role": "user", "content": "Was ist Python?"},
    {"role": "assistant", "content": "Python ist eine Programmiersprache..."},
    {"role": "user", "content": "Und JavaScript?"}
]

# Content mit mehreren Blöcken (z.B. Text + Bild)
{"role": "user", "content": [
    {"type": "text", "text": "Was ist auf diesem Bild?"},
    {"type": "image", "source": {
        "type": "base64",
        "media_type": "image/jpeg",
        "data": "<base64-encoded-image>"
    }}
]}

# Bild per URL
{"type": "image", "source": {
    "type": "url",
    "url": "https://example.com/bild.jpg"
}}
```

---

## Response-Objekt

```python
response = client.messages.create(...)

response.id           # "msg_01XFDUDYJgAACzvnptvVoYEL"
response.model        # "claude-sonnet-4-6"
response.role         # "assistant"
response.stop_reason  # "end_turn" | "max_tokens" | "stop_sequence" | "tool_use"
response.stop_sequence  # Nur wenn stop_sequences genutzt

# Ausgabe-Inhalt
response.content      # Liste von Content-Blöcken
response.content[0]   # TextBlock(type="text", text="...")
response.content[0].text  # Der eigentliche Text

# Token-Verbrauch
response.usage.input_tokens   # Anzahl Input-Token
response.usage.output_tokens  # Anzahl Output-Token
```

---

## Streaming

Für interaktive Anwendungen — Antwort kommt Token für Token:

```python
# Methode 1: Stream-Context-Manager (empfohlen)
with client.messages.stream(
    model="claude-sonnet-4-6",
    max_tokens=1024,
    messages=[{"role": "user", "content": "Erkläre Quantencomputing"}]
) as stream:
    for text in stream.text_stream:
        print(text, end="", flush=True)  # Token für Token ausgeben

# Abschließende Statistiken nach Stream
final_message = stream.get_final_message()
print(f"\nTokens: {final_message.usage}")

# Methode 2: Raw Stream (mehr Kontrolle)
with client.messages.stream(...) as stream:
    for event in stream:
        if event.type == "content_block_delta":
            print(event.delta.text, end="")
        elif event.type == "message_stop":
            print("\n--- Stream beendet ---")
```

### Streaming mit FastAPI

```python
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
import anthropic

app = FastAPI()
client = anthropic.Anthropic()

@app.post("/stream")
async def stream_answer(question: str):
    def generate():
        with client.messages.stream(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            messages=[{"role": "user", "content": question}]
        ) as stream:
            for text in stream.text_stream:
                yield text

    return StreamingResponse(generate(), media_type="text/plain")
```

---

## Fehlerbehandlung

```python
import anthropic
from anthropic import APIError, RateLimitError, APIStatusError

client = anthropic.Anthropic()

try:
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1024,
        messages=[{"role": "user", "content": "Hallo"}]
    )
except RateLimitError as e:
    # HTTP 429 — zu viele Anfragen
    print(f"Rate Limit erreicht: {e}")
    # Exponential Backoff implementieren

except anthropic.APIConnectionError as e:
    # Netzwerkfehler — kein HTTP-Response
    print(f"Verbindungsfehler: {e}")

except anthropic.AuthenticationError as e:
    # HTTP 401 — falscher API-Key
    print(f"Authentifizierungsfehler: {e}")

except anthropic.BadRequestError as e:
    # HTTP 400 — ungültige Parameter
    print(f"Ungültige Anfrage: {e.message}")

except APIStatusError as e:
    # Alle anderen HTTP-Fehler
    print(f"API Fehler {e.status_code}: {e.message}")
```

### Automatisches Retry

Das Python-SDK hat eingebautes Retry mit Exponential Backoff:

```python
# Standard: 2 Versuche bei RateLimit und Server-Fehlern
client = anthropic.Anthropic(max_retries=3)  # Erhöhen auf 3 Versuche

# Retry für einzelne Anfrage deaktivieren
response = client.messages.with_options(max_retries=0).create(...)
```

---

## Batch API — Massenweitergabe günstig

Für große Mengen nicht-zeitkritischer Anfragen:

```python
# Bis zu 10.000 Anfragen in einem Batch — 50% günstiger
batch = client.messages.batches.create(
    requests=[
        {
            "custom_id": "anfrage-1",
            "params": {
                "model": "claude-sonnet-4-6",
                "max_tokens": 256,
                "messages": [{"role": "user", "content": "Fasse zusammen: ..."}]
            }
        },
        # ... bis zu 9.999 weitere Anfragen
    ]
)

print(f"Batch ID: {batch.id}")
print(f"Status: {batch.processing_status}")  # in_progress | ended

# Ergebnisse abrufen (wenn processing_status == "ended")
for result in client.messages.batches.results(batch.id):
    print(result.custom_id, result.result.message.content[0].text)
```

---

## Wichtige Limits

| Limit | Wert |
|-------|------|
| Max. Output-Token | 8.192 (Standard), 32.768 (Opus, mit Header) |
| Kontextfenster | 200.000 Token |
| Max. Image-Größe | 5 MB pro Bild |
| Max. Images pro Request | 20 |
| Rate Limit Tier 1 | 50 RPM, 40.000 TPM |
| Batch Max. Requests | 10.000 pro Batch |
