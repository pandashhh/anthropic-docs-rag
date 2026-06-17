"""
Tests fuer src/ingest.py.
ChromaDB und LlamaIndex werden gemockt — keine echten DB- oder Embedding-Operationen.
"""

import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch


@pytest.fixture
def temp_docs_dir(tmp_path: Path) -> Path:
    """Erstellt ein temporaeres Verzeichnis mit einer Test-Markdown-Datei."""
    docs = tmp_path / "docs"
    docs.mkdir()
    (docs / "test.md").write_text("# Test\n\nDies ist ein Test-Dokument.")
    return docs


def test_ingest_documents_returns_chunk_count(temp_docs_dir: Path) -> None:
    """ingest_documents() soll die Anzahl erstellter Chunks zurueckgeben."""
    mock_nodes = [MagicMock(), MagicMock(), MagicMock()]

    with (
        patch("src.ingest._configure_llama_settings"),
        patch("src.ingest.SimpleDirectoryReader") as mock_reader_cls,
        patch("src.ingest.SentenceSplitter") as mock_splitter_cls,
        patch("src.ingest._get_chroma_collection") as mock_collection,
        patch("src.ingest.ChromaVectorStore"),
        patch("src.ingest.StorageContext"),
        patch("src.ingest.VectorStoreIndex"),
    ):
        mock_reader_cls.return_value.load_data.return_value = [MagicMock()]
        mock_splitter_cls.return_value.get_nodes_from_documents.return_value = mock_nodes
        mock_collection.return_value = MagicMock()

        from src.ingest import ingest_documents
        result = ingest_documents(docs_path=str(temp_docs_dir))

    assert result == 3


def test_ingest_raises_if_dir_missing() -> None:
    """ingest_documents() soll FileNotFoundError werfen wenn Pfad nicht existiert."""
    from src.ingest import ingest_documents

    with pytest.raises(FileNotFoundError, match="nicht gefunden"):
        ingest_documents(docs_path="/pfad/existiert/nicht")


def test_ingest_raises_if_no_md_files(tmp_path: Path) -> None:
    """ingest_documents() soll ValueError werfen wenn keine .md-Dateien vorhanden."""
    empty_dir = tmp_path / "leer"
    empty_dir.mkdir()

    from src.ingest import ingest_documents

    with pytest.raises(ValueError, match="Keine Markdown-Dateien"):
        ingest_documents(docs_path=str(empty_dir))


def test_get_index_raises_if_collection_missing() -> None:
    """get_index() soll RuntimeError werfen wenn die Collection noch nicht existiert."""
    mock_client = MagicMock()
    mock_client.list_collections.return_value = []  # Keine Collections vorhanden

    with (
        patch("src.ingest._configure_llama_settings"),
        patch("src.ingest.chromadb.PersistentClient", return_value=mock_client),
        patch("src.ingest.Path.mkdir"),
    ):
        from src.ingest import get_index

        with pytest.raises(RuntimeError, match="nicht gefunden"):
            get_index()


def test_get_index_raises_if_collection_empty() -> None:
    """get_index() soll RuntimeError werfen wenn die Collection leer ist (Ingestion fehlgeschlagen)."""
    mock_collection = MagicMock()
    mock_collection.name = "anthropic_docs"
    mock_collection.count.return_value = 0  # Leer — Ingestion nicht erfolgreich

    mock_client = MagicMock()
    mock_client.list_collections.return_value = [mock_collection]
    mock_client.get_collection.return_value = mock_collection

    with (
        patch("src.ingest._configure_llama_settings"),
        patch("src.ingest.chromadb.PersistentClient", return_value=mock_client),
        patch("src.ingest.Path.mkdir"),
    ):
        from src.ingest import get_index

        with pytest.raises(RuntimeError, match="leer"):
            get_index()


def test_get_index_returns_index_when_data_exists() -> None:
    """get_index() soll einen VectorStoreIndex zurueckgeben wenn Daten vorhanden sind."""
    mock_collection = MagicMock()
    mock_collection.name = "anthropic_docs"
    mock_collection.count.return_value = 42  # Daten vorhanden

    mock_client = MagicMock()
    mock_client.list_collections.return_value = [mock_collection]
    mock_client.get_collection.return_value = mock_collection

    mock_index = MagicMock()

    with (
        patch("src.ingest._configure_llama_settings"),
        patch("src.ingest.chromadb.PersistentClient", return_value=mock_client),
        patch("src.ingest.Path.mkdir"),
        patch("src.ingest.ChromaVectorStore"),
        patch("src.ingest.VectorStoreIndex.from_vector_store", return_value=mock_index),
    ):
        from src.ingest import get_index

        result = get_index()

    assert result is mock_index
