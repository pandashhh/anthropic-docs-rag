# Anthropic Docs RAG

Frage-Antwort-System über die Anthropic-Dokumentation.
Nutzt ChromaDB als Vektordatenbank und Claude als Antwort-Generator.

## Ablauf

```
Markdown-Dateien → Chunking → HuggingFace Embeddings → ChromaDB
Frage → Embedding → Ähnlichkeitssuche → Kontext → Claude → Antwort
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# ANTHROPIC_API_KEY in .env eintragen
```

## Anthropic-Docs einfügen

Markdown-Dateien in `data/docs/` ablegen, dann:

```bash
curl -X POST http://localhost:8000/ingest
```

## Server starten

```bash
python main.py
# oder
uvicorn main:app --reload
```

## Frage stellen

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Was ist Prompt Caching?"}'
```

## Tests

```bash
pytest tests/ -v
```

## Endpunkte

| Methode | Pfad | Beschreibung |
|---------|------|--------------|
| GET | `/health` | Health-Check |
| POST | `/ingest` | Docs in ChromaDB laden |
| POST | `/ask` | Frage stellen |
