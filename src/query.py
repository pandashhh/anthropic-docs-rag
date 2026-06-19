"""
RAG-Abfrage: Relevante Chunks aus ChromaDB abrufen und
mit Claude eine fundierte Antwort auf Basis des Kontexts generieren.
"""

import logging

import anthropic

from src.config import settings
from src.ingest import get_index

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (
    "Du bist ein hilfreicher Assistent fuer die Anthropic-Dokumentation. "
    "Beantworte Fragen ausschliesslich auf Basis der bereitgestellten Kontext-Abschnitte. "
    "Wenn die Antwort im Kontext nicht enthalten ist, sage das klar. "
    "Zitiere relevante Abschnitte wenn moeglich."
)

# Anzahl der abzurufenden aehnlichsten Chunks — kein Config-Feld noetig
_TOP_K = 5


async def answer_question(question: str) -> dict[str, str | list[str]]:
    """
    Beantwortet eine Frage mit RAG: erst Retrieval aus Chroma, dann Generierung mit Claude.

    Parameter:
        question: Die Frage des Nutzers in natuerlicher Sprache.

    Rueckgabe:
        Dict mit 'answer' (Antworttext) und 'sources' (Liste der Quell-Dateinamen).

    Wirft:
        RuntimeError: Wenn die ChromaDB-Collection noch nicht existiert.
    """
    logger.info(f"Frage eingegangen: {question!r}")

    # Index aus bestehender ChromaDB laden — wirft RuntimeError wenn Ingestion fehlt
    index = get_index()
    retriever = index.as_retriever(similarity_top_k=_TOP_K)

    # Aehnlichkeitssuche: findet die relevantesten Chunks zur Frage
    nodes = retriever.retrieve(question)

    if not nodes:
        return {"answer": "Keine relevanten Dokumente gefunden.", "sources": []}

    # Score-Guardrail: Nur Chunks mit genuegend hoher Aehnlichkeit weiterverarbeiten.
    # Niedrige Scores zeigen, dass die Frage thematisch nicht zur Dokumentation passt —
    # Claude wuerde dann halluzinieren oder Off-Topic antworten und dabei unnoetige API-Kosten erzeugen.
    relevante_nodes = [node for node in nodes if node.score > 0.5]

    if not relevante_nodes:
        scores = [node.score for node in nodes]
        logger.warning(
            f"Alle Chunks unter Score-Schwelle 0.5 fuer Frage {question!r} — "
            f"Scores: {scores} — Claude wird nicht aufgerufen"
        )
        return {"answer": "Dazu finde ich nichts in der Anthropic-Dokumentation.", "sources": []}

    # Chunks zu einem zusammenhaengenden Kontext-Block zusammenfuegen
    context = "\n\n---\n\n".join(node.get_content() for node in relevante_nodes)

    # Dateinamen als Quellenangaben sammeln (Set vermeidet Duplikate)
    sources = list({node.metadata.get("file_name", "unbekannt") for node in relevante_nodes})
    logger.info(f"{len(relevante_nodes)} relevante Chunks gefunden, Quellen: {sources}")

    # Kontext und Frage an Claude uebergeben — Modell und max_tokens aus config
    client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    response = await client.messages.create(
        model=settings.llm_model,
        max_tokens=settings.max_tokens,
        system=SYSTEM_PROMPT,
        messages=[{
            "role": "user",
            "content": f"Kontext aus der Anthropic-Dokumentation:\n\n{context}\n\n---\n\nFrage: {question}",
        }],
    )

    answer = response.content[0].text
    logger.info("Antwort von Claude erhalten")

    return {"answer": answer, "sources": sources}
