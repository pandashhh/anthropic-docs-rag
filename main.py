"""
FastAPI-Anwendung: REST-API für das Anthropic-Docs RAG-System.
Endpunkte: Ingestion starten, Fragen stellen.
"""

import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from src.ingest import ingest_documents
from src.query import answer_question
from src.config import settings

# Logging für alle Module konfigurieren
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(
    title="Anthropic Docs RAG",
    description="Frage-Antwort-System über die Anthropic-Dokumentation mit ChromaDB und Claude",
    version="0.1.0",
)


# --- Request/Response Schemas ---

class IngestResponse(BaseModel):
    message: str
    chunks_stored: int


class QuestionRequest(BaseModel):
    question: str


class QuestionResponse(BaseModel):
    answer: str
    sources: list[str]


# --- Endpunkte ---

@app.get("/health")
async def health_check() -> dict[str, str]:
    """Einfacher Health-Check — zeigt ob der Server läuft."""
    return {"status": "ok", "model": settings.anthropic_model}


@app.post("/ingest", response_model=IngestResponse)
async def trigger_ingestion() -> IngestResponse:
    """
    Startet die Ingestion aller Markdown-Dateien aus data/docs/.
    Muss einmalig ausgeführt werden bevor Fragen gestellt werden können.
    """
    try:
        chunks = await ingest_documents()
        return IngestResponse(
            message="Ingestion erfolgreich abgeschlossen",
            chunks_stored=chunks,
        )
    except FileNotFoundError as e:
        # Benutzer hat noch keine Docs abgelegt
        raise HTTPException(status_code=404, detail=str(e))
    except ValueError as e:
        # Verzeichnis leer oder falsches Format
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/ask", response_model=QuestionResponse)
async def ask_question(body: QuestionRequest) -> QuestionResponse:
    """
    Beantwortet eine Frage auf Basis der ingestierten Dokumentation.
    Gibt Antwort und Quellen zurück.
    """
    if not body.question.strip():
        raise HTTPException(status_code=422, detail="Frage darf nicht leer sein")

    try:
        result = await answer_question(body.question)
        return QuestionResponse(**result)
    except RuntimeError as e:
        # Collection nicht vorhanden — Ingestion fehlt
        raise HTTPException(status_code=503, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,  # Automatisches Neuladen bei Codeänderungen
    )
