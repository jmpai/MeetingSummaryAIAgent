"""Tests for configuration."""

import pytest

from meeting_summarizer.utils.config import AgentConfig


def test_missing_api_key():
    config = AgentConfig(openai_api_key="")
    with pytest.raises(ValueError, match="OpenAI API key is required"):
        config.validate_api_key()


def test_valid_api_key():
    config = AgentConfig(openai_api_key="sk-test-key-123")
    config.validate_api_key()  # Should not raise


def test_default_models():
    config = AgentConfig(openai_api_key="sk-test")
    assert config.whisper.model == "whisper-1"
    assert config.gpt.model == "gpt-4o"
