"""
Tests für src/query.py.
Anthropic API und ChromaDB werden vollständig gemockt — keine echten Calls.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch


def make_mock_node(content: str, file_name: str, score: float = 0.9) -> MagicMock:
    """Hilfsfunktion: erstellt einen Mock-Node mit Inhalt, Dateiname und Score."""
    node = MagicMock()
    node.get_content.return_value = content
    node.metadata = {"file_name": file_name}
    node.score = score
    return node


def make_mock_index(nodes: list) -> MagicMock:
    """Hilfsfunktion: erstellt einen Mock-Index, dessen Retriever kontrollierte Nodes liefert."""
    mock_retriever = MagicMock()
    mock_retriever.retrieve.return_value = nodes
    mock_index = MagicMock()
    mock_index.as_retriever.return_value = mock_retriever
    return mock_index


@pytest.mark.asyncio
async def test_answer_question_returns_answer_and_sources() -> None:
    """answer_question() soll Antwort und Quellen als Dict zurückgeben bei hohen Scores."""
    mock_nodes = [
        make_mock_node("Claude ist ein KI-Assistent.", "overview.md", score=0.9),
        make_mock_node("Claude kann Code schreiben.", "features.md", score=0.8),
    ]
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Claude ist ein großartiger Assistent.")]

    with (
        patch("src.query.get_index", return_value=make_mock_index(mock_nodes)),
        patch("src.query.anthropic.AsyncAnthropic") as mock_anthropic_cls,
    ):
        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_anthropic_cls.return_value = mock_client

        from src.query import answer_question
        result = await answer_question("Was ist Claude?")

    assert "answer" in result
    assert "sources" in result
    assert set(result["sources"]) == {"overview.md", "features.md"}
    assert result["answer"] == "Claude ist ein großartiger Assistent."


@pytest.mark.asyncio
async def test_answer_question_no_nodes() -> None:
    """answer_question() soll eine klare Meldung zurückgeben wenn kein Chunk gefunden wurde."""
    with patch("src.query.get_index", return_value=make_mock_index([])):
        from src.query import answer_question
        result = await answer_question("Unbekannte Frage")

    assert result["sources"] == []
    assert "keine" in result["answer"].lower()


@pytest.mark.asyncio
async def test_answer_question_raises_if_collection_missing() -> None:
    """answer_question() soll RuntimeError weiterwerfen wenn die ChromaDB-Collection fehlt."""
    with patch("src.query.get_index", side_effect=RuntimeError("Collection nicht gefunden")):
        from src.query import answer_question

        with pytest.raises(RuntimeError, match="Collection nicht gefunden"):
            await answer_question("Irgendeine Frage")


@pytest.mark.asyncio
async def test_answer_question_low_scores_skip_claude() -> None:
    """Bei Scores unter 0.5 wird Claude NICHT aufgerufen — spart API-Kosten und verhindert Off-Topic-Antworten."""
    mock_nodes = [
        make_mock_node("Irrelevanter Inhalt.", "other.md", score=0.3),
        make_mock_node("Noch mehr irrelevantes.", "other2.md", score=0.2),
    ]

    with (
        patch("src.query.get_index", return_value=make_mock_index(mock_nodes)),
        patch("src.query.anthropic.AsyncAnthropic") as mock_anthropic_cls,
    ):
        from src.query import answer_question
        result = await answer_question("Was ist das Wetter in Berlin?")

    # Entscheidend: AsyncAnthropic darf gar nicht instanziiert worden sein
    mock_anthropic_cls.assert_not_called()
    assert result["sources"] == []
    assert "Anthropic-Dokumentation" in result["answer"]


@pytest.mark.asyncio
async def test_answer_question_high_scores_call_claude() -> None:
    """Bei Scores über 0.5 wird Claude normal aufgerufen und die Antwort zurückgegeben."""
    mock_nodes = [
        make_mock_node("Claude ist ein hilfreiches Modell.", "claude.md", score=0.85),
    ]
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Ja, Claude ist hilfreich.")]

    with (
        patch("src.query.get_index", return_value=make_mock_index(mock_nodes)),
        patch("src.query.anthropic.AsyncAnthropic") as mock_anthropic_cls,
    ):
        mock_client = MagicMock()
        mock_client.messages.create = AsyncMock(return_value=mock_response)
        mock_anthropic_cls.return_value = mock_client

        from src.query import answer_question
        result = await answer_question("Was ist Claude?")

    # Claude muss genau einmal aufgerufen worden sein
    mock_anthropic_cls.assert_called_once()
    mock_client.messages.create.assert_awaited_once()
    assert result["answer"] == "Ja, Claude ist hilfreich."
