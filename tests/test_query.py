"""
Tests für src/query.py.
Anthropic API und ChromaDB werden vollständig gemockt.
"""

import pytest
from unittest.mock import MagicMock, patch


def make_mock_node(content: str, file_name: str) -> MagicMock:
    """Hilfsfunktion: erstellt einen Mock-Node mit Inhalt und Dateiname."""
    node = MagicMock()
    node.get_content.return_value = content
    node.metadata = {"file_name": file_name}
    return node


@pytest.mark.asyncio
async def test_answer_question_returns_answer_and_sources() -> None:
    """answer_question() soll Antwort und Quellen als Dict zurückgeben."""
    mock_nodes = [
        make_mock_node("Claude ist ein KI-Assistent.", "overview.md"),
        make_mock_node("Claude kann Code schreiben.", "features.md"),
    ]

    # Mock für Anthropic-Response-Objekt
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Claude ist ein großartiger Assistent.")]

    with (
        patch("src.query.build_query_engine") as mock_engine,
        patch("src.query.anthropic.Anthropic") as mock_anthropic_cls,
        patch("src.query.build_chroma_client"),
        patch("src.query.build_embed_model"),
    ):
        # Retriever gibt Mock-Nodes zurück
        mock_retriever = MagicMock()
        mock_retriever.retrieve.return_value = mock_nodes
        mock_engine.return_value = mock_retriever

        # Anthropic-Client gibt Mock-Response zurück
        mock_anthropic_cls.return_value.messages.create.return_value = mock_response

        from src.query import answer_question
        result = await answer_question("Was ist Claude?")

    assert "answer" in result
    assert "sources" in result
    # Beide Quellen sollen enthalten sein
    assert set(result["sources"]) == {"overview.md", "features.md"}
    assert result["answer"] == "Claude ist ein großartiger Assistent."


@pytest.mark.asyncio
async def test_answer_question_no_nodes() -> None:
    """answer_question() soll eine klare Meldung zurückgeben wenn nichts gefunden wird."""
    with (
        patch("src.query.build_query_engine") as mock_engine,
        patch("src.query.build_chroma_client"),
        patch("src.query.build_embed_model"),
    ):
        mock_retriever = MagicMock()
        # Keine Chunks gefunden
        mock_retriever.retrieve.return_value = []
        mock_engine.return_value = mock_retriever

        from src.query import answer_question
        result = await answer_question("Unbekannte Frage")

    assert result["sources"] == []
    assert "keine" in result["answer"].lower()


@pytest.mark.asyncio
async def test_answer_question_raises_if_collection_missing() -> None:
    """answer_question() soll RuntimeError weiterwerfen wenn Collection fehlt."""
    with patch("src.query.build_query_engine", side_effect=RuntimeError("Collection nicht gefunden")):
        from src.query import answer_question

        with pytest.raises(RuntimeError, match="Collection nicht gefunden"):
            await answer_question("Irgendeine Frage")
