# Anthropic Docs RAG

A production-ready question-answering system over the Anthropic documentation.
Ingests Markdown files into a local vector database and answers questions using retrieval-augmented generation with Claude.

## Why This Project

RAG (Retrieval-Augmented Generation) is the most in-demand skill for AI Engineers in 2026.
This project demonstrates the complete stack — from document ingestion and embedding to a fully async REST API — with production-minded decisions like cost guardrails, full test coverage, and configuration management.

## Features

- **Markdown ingestion** with configurable chunk size and overlap via `pydantic-settings`
- **Local embeddings** using HuggingFace (`BAAI/bge-small-en-v1.5`) — no embedding API costs
- **Score-based guardrail** — filters retrieval results below a similarity threshold (> 0.5) and skips the Claude call entirely for off-topic questions, reducing API costs
- **Fully async** — FastAPI endpoints with `AsyncAnthropic` and `await` throughout
- **11 pytest tests**, all mocked — no real API calls, no ChromaDB needed during CI

## Tech Stack

| Layer | Technology |
|---|---|
| Language | Python 3.11+ |
| API Framework | FastAPI |
| RAG Orchestration | LlamaIndex |
| Vector Database | ChromaDB (local, persistent) |
| Embeddings | HuggingFace (`sentence-transformers`) |
| LLM | Anthropic SDK (`claude-sonnet-4-6`) |
| Testing | pytest + pytest-asyncio |

## Architecture

```
Ingestion pipeline:
  Markdown files → LlamaIndex chunking → HuggingFace embeddings → ChromaDB

Query pipeline:
  Question → HuggingFace embedding → ChromaDB similarity search
           → Score guardrail (threshold 0.5)
           → [skip if off-topic] OR [Claude via AsyncAnthropic] → Answer + sources
```

**Score guardrail logic:** After retrieval, all chunks with a similarity score ≤ 0.5 are discarded. If no chunks remain above the threshold, the system returns a "nothing found" response immediately — without calling Claude. This prevents hallucinated answers on off-topic questions and eliminates unnecessary API cost.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Add your ANTHROPIC_API_KEY to .env
```

Place Anthropic documentation Markdown files in `data/docs/`, then ingest:

```bash
curl -X POST http://localhost:8000/ingest
```

Start the server:

```bash
python main.py
# or
uvicorn main:app --reload
```

## Docker

Build and start both services:

```bash
docker-compose up --build
```

| Service | Image | Port | Description |
|---------|-------|------|-------------|
| `api` | built from `Dockerfile` | `8000` | FastAPI app |
| `chroma` | `chromadb/chroma:latest` | `8001` | ChromaDB vector database |

Before starting, set `USE_HTTP_CHROMA=true` in your `.env` so the API connects to the Chroma container instead of the local filesystem:

```env
USE_HTTP_CHROMA=true
```

Stop and remove containers:

```bash
docker-compose down
```

ChromaDB data is stored in a named Docker volume (`chroma_data`) and persists across restarts.

## Example

**Request:**
```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "Was ist Tool Use?"}'
```

**Response:**
```json
{
  "answer": "Basierend auf der bereitgestellten Dokumentation wird **Tool Use** nicht explizit als Konzept eingeführt oder definiert, aber aus dem Kontext lässt sich Folgendes ableiten:\n\n**Tool Use** bezeichnet die Fähigkeit von Claude, externe Funktionen oder Werkzeuge aufzurufen, um Aufgaben zu erledigen, die über reine Textgenerierung hinausgehen.\n\nAus der Dokumentation wird deutlich:\n\n- **Claude wählt Tools selbst aus**, basierend auf der `description` eines Tools.\n- **Der Ablauf** funktioniert so: Claude gibt einen `tool_use`-Block zurück (erkennbar am `stop_reason == \"tool_use\"`), der Code führt die entsprechende Funktion aus, und die Ergebnisse werden als `tool_result` an Claude zurückgegeben.\n- **Mehrere Runden sind möglich**: Recherche → Zusammenfassen → Nochmal suchen.\n\nDer typische Zyklus sieht laut Dokumentation so aus:\n1. Nutzer stellt Anfrage\n2. Claude antwortet mit `tool_use`-Block\n3. Anwendung führt das Tool aus\n4. Ergebnis wird als `tool_result` zurückgegeben\n5. Claude gibt finale Antwort aus (`end_turn`)",
  "sources": ["tool_use_complete.md", "tool_use_guide.md"]
}
```

## Project Structure

```
anthropic-docs-rag/
├── main.py               # FastAPI app, endpoints
├── src/
│   ├── config.py         # Pydantic settings, loaded from .env
│   ├── ingest.py         # Document loading, chunking, ChromaDB ingestion
│   └── query.py          # Retrieval, score guardrail, Claude generation
├── tests/
│   ├── test_ingest.py
│   └── test_query.py
└── data/
    └── docs/             # Place Anthropic Markdown files here
```

## Tests

```bash
pytest tests/ -v
```

11 tests, all mocked — no real API calls, no ChromaDB writes during test runs.

```
tests/test_ingest.py  ·  6 tests
tests/test_query.py   ·  5 tests
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check, returns active model name |
| POST | `/ingest` | Load docs from `data/docs/` into ChromaDB |
| POST | `/ask` | Ask a question, returns answer and source files |
