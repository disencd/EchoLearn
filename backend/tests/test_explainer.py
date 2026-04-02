"""Tests for the explainer engine (unit tests with mocked dependencies)."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import date
from uuid import uuid4


class TestExplainEngine:
    """Tests for ExplainEngine using mocked LLM and context retriever."""

    @pytest.fixture
    def mock_llm(self):
        llm = MagicMock()
        llm.model = "gpt-4o"
        llm.generate = AsyncMock(return_value="Rain happens because of the **water cycle**!")
        llm.extract_topics = AsyncMock(return_value=["weather", "water cycle"])
        return llm

    @pytest.fixture
    def mock_context_retriever(self):
        retriever = MagicMock()
        retriever.get_relevant_context = AsyncMock(return_value=["We live in Seattle"])
        retriever.get_recent_interactions = AsyncMock(return_value=[])
        return retriever

    @pytest.fixture
    def mock_member(self):
        member = MagicMock()
        member.id = uuid4()
        member.family_id = uuid4()
        member.name = "Emma"
        member.date_of_birth = date(2016, 5, 15)  # ~8 years old
        member.interests = ["dinosaurs", "space"]
        return member

    @pytest.mark.asyncio
    async def test_explain_returns_correct_structure(
        self, mock_llm, mock_context_retriever, mock_member
    ):
        from app.engine.explainer import ExplainEngine

        engine = ExplainEngine(mock_llm, mock_context_retriever)

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_member
        mock_db.execute = AsyncMock(return_value=mock_result)

        result = await engine.explain("Why does rain happen?", mock_member.id, mock_db)

        assert "answer" in result
        assert "age_level" in result
        assert "topic_tags" in result
        assert "follow_up_suggestions" in result
        assert result["answer"] == "Rain happens because of the **water cycle**!"

    @pytest.mark.asyncio
    async def test_explain_calls_llm(self, mock_llm, mock_context_retriever, mock_member):
        from app.engine.explainer import ExplainEngine

        engine = ExplainEngine(mock_llm, mock_context_retriever)

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_member
        mock_db.execute = AsyncMock(return_value=mock_result)

        await engine.explain("Why does rain happen?", mock_member.id, mock_db)

        mock_llm.generate.assert_called_once()

    @pytest.mark.asyncio
    async def test_explain_raises_for_unknown_member(self, mock_llm, mock_context_retriever):
        from app.engine.explainer import ExplainEngine

        engine = ExplainEngine(mock_llm, mock_context_retriever)

        mock_db = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute = AsyncMock(return_value=mock_result)

        with pytest.raises(ValueError, match="not found"):
            await engine.explain("Why does rain happen?", uuid4(), mock_db)


class TestExtractTopicTags:
    """Tests for topic tag extraction from bold text."""

    def test_extracts_bold_terms(self):
        from app.engine.explainer import _extract_topic_tags

        text = "This is about the **water cycle** and **evaporation** process."
        tags = _extract_topic_tags(text)
        assert "water cycle" in tags
        assert "evaporation" in tags

    def test_deduplicates_tags(self):
        from app.engine.explainer import _extract_topic_tags

        text = "The **water cycle** involves **evaporation**. The **water cycle** is cool."
        tags = _extract_topic_tags(text)
        assert tags.count("water cycle") == 1

    def test_empty_text_returns_empty(self):
        from app.engine.explainer import _extract_topic_tags

        assert _extract_topic_tags("") == []
        assert _extract_topic_tags("No bold text here") == []

    def test_caps_at_ten_tags(self):
        from app.engine.explainer import _extract_topic_tags

        text = " ".join(f"**tag{i}**" for i in range(20))
        tags = _extract_topic_tags(text)
        assert len(tags) <= 10
