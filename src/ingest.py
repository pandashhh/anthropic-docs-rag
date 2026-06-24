"""
Dokument-Ingestion: Markdown-Dateien laden, in Chunks aufteilen,
Embeddings berechnen und in ChromaDB persistieren.
"""

import logging
from pathlib import Path

import chromadb
from llama_index.core import VectorStoreIndex, SimpleDirectoryReader, Settings
from llama_index.core import StorageContext
from llama_index.core.node_parser import SentenceSplitter
from llama_index.embeddings.huggingface import HuggingFaceEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore

from src.config import settings

logger = logging.getLogger(__name__)


def _configure_llama_settings() -> None:
    """
    Setzt das Embedding-Modell global in LlamaIndex Settings.
    Muss vor jedem Index-Aufbau oder -Laden aufgerufen werden,
    damit LlamaIndex nicht versucht OpenAI zu nutzen.
    """
    Settings.embed_model = HuggingFaceEmbedding(model_name=settings.embedding_model)
    # Kein LLM in LlamaIndex noetig — Generierung uebernimmt src/query.py direkt
    Settings.llm = None


def _get_chroma_client() -> chromadb.ClientAPI:
    """
    Gibt den passenden ChromaDB-Client zurueck — je nach Deployment-Modus:
    - HTTP-Client fuer Docker (use_http_chroma=True): verbindet zum Chroma-Container
    - PersistentClient fuer lokale Entwicklung (use_http_chroma=False): liest vom Dateisystem
    """
    if settings.use_http_chroma:
        # Docker-Modus: Chroma laeuft als eigener Service im selben Compose-Netzwerk
        return chromadb.HttpClient(host="chroma", port=8000)
    else:
        # Lokaler Modus: Verzeichnis anlegen falls noch nicht vorhanden
        Path(settings.chroma_path).mkdir(parents=True, exist_ok=True)
        return chromadb.PersistentClient(path=settings.chroma_path)


def _get_chroma_collection() -> chromadb.Collection:
    """
    Oeffnet (oder erstellt) die ChromaDB-Collection ueber den konfigurierten Client.
    """
    client = _get_chroma_client()
    return client.get_or_create_collection(settings.collection_name)


def ingest_documents(docs_path: str | None = None) -> int:
    """
    Laedt alle Markdown-Dateien, zerlegt sie in Chunks und
    speichert die Embeddings in ChromaDB.

    Parameter:
        docs_path: Pfad zum Docs-Verzeichnis. Faellt auf settings.docs_path zurueck.

    Rueckgabe:
        Anzahl der gespeicherten Chunks (Nodes).

    Wirft:
        FileNotFoundError: Wenn docs_path nicht existiert.
        ValueError: Wenn docs_path keine Markdown-Dateien enthaelt.
    """
    path = Path(docs_path or settings.docs_path)

    # Existenz-Pruefung — fruehzeitiger Fehler statt undurchsichtigem Absturz
    if not path.exists():
        raise FileNotFoundError(f"Dokumentverzeichnis nicht gefunden: {path}")

    # Mindestens eine .md-Datei muss vorhanden sein
    md_files = list(path.glob("**/*.md"))
    if not md_files:
        raise ValueError(f"Keine Markdown-Dateien in {path} gefunden")

    logger.info(f"{len(md_files)} Markdown-Dateien gefunden in: {path}")

    # Dokumente einlesen — rekursiv damit Unterordner erfasst werden
    documents = SimpleDirectoryReader(
        input_dir=str(path),
        recursive=True,
        required_exts=[".md"],
    ).load_data()

    logger.info(f"{len(documents)} Dokumente geladen")

    # Satzbasiertes Splitting — respektiert Satzgrenzen besser als feste Zeichen-Grenzen
    nodes = SentenceSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
    ).get_nodes_from_documents(documents)

    logger.info(f"{len(nodes)} Chunks erstellt (chunk_size={settings.chunk_size}, overlap={settings.chunk_overlap})")

    # Embedding-Modell global registrieren bevor der Index aufgebaut wird
    _configure_llama_settings()

    # VectorStore mit bestehender oder neuer Collection verbinden
    collection = _get_chroma_collection()
    vector_store = ChromaVectorStore(chroma_collection=collection)
    storage_context = StorageContext.from_defaults(vector_store=vector_store)

    # Index aufbauen: berechnet Embeddings fuer alle Nodes und schreibt sie in Chroma
    VectorStoreIndex(
        nodes=nodes,
        storage_context=storage_context,
        show_progress=True,
    )

    logger.info(f"Ingestion abgeschlossen — {len(nodes)} Chunks in Collection '{settings.collection_name}'")
    return len(nodes)


def get_index() -> VectorStoreIndex:
    """
    Laedt den bestehenden Index aus ChromaDB ohne neu zu indexieren.

    Rueckgabe:
        VectorStoreIndex der auf die bestehende ChromaDB-Collection zeigt.

    Wirft:
        RuntimeError: Wenn die Collection noch nicht existiert (Ingestion fehlt).
    """
    # Sicherstellen dass das Embedding-Modell konfiguriert ist
    _configure_llama_settings()

    # Collection muss bereits existieren — anderenfalls ist Ingestion noch nicht gelaufen
    client = _get_chroma_client()

    vorhandene = [c.name for c in client.list_collections()]
    if settings.collection_name not in vorhandene:
        raise RuntimeError(
            f"Collection '{settings.collection_name}' nicht gefunden. "
            "Bitte zuerst ingest_documents() ausfuehren."
        )

    collection = client.get_collection(settings.collection_name)

    # Pruefe ob Collection Daten enthaelt — leere Collection bedeutet Ingestion fehlgeschlagen
    if collection.count() == 0:
        raise RuntimeError(
            f"Collection '{settings.collection_name}' ist leer. "
            "Bitte ingest_documents() erneut ausfuehren."
        )

    # Index aus bestehendem VectorStore laden — keine neuen Embeddings noetig
    vector_store = ChromaVectorStore(chroma_collection=collection)
    return VectorStoreIndex.from_vector_store(vector_store=vector_store)
