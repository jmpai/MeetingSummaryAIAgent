"""Tests for the AudioProcessor module."""

import pytest
from pathlib import Path

from meeting_summarizer.utils.config import AudioConfig
from meeting_summarizer.core.audio_processor import AudioProcessor


def test_validate_file_not_found():
    processor = AudioProcessor()
    with pytest.raises(FileNotFoundError):
        processor.validate_file(Path("/nonexistent/file.mp3"))


def test_validate_unsupported_format(tmp_path):
    bad_file = tmp_path / "test.xyz"
    bad_file.write_text("not audio")
    processor = AudioProcessor()
    with pytest.raises(ValueError, match="Unsupported format"):
        processor.validate_file(bad_file)


def test_validate_supported_format(tmp_path):
    good_file = tmp_path / "test.mp3"
    good_file.write_text("fake mp3")
    processor = AudioProcessor()
    # Should not raise
    processor.validate_file(good_file)


def test_custom_config():
    config = AudioConfig(chunk_duration_ms=300_000, export_format="wav")
    processor = AudioProcessor(config)
    assert processor.config.chunk_duration_ms == 300_000
    assert processor.config.export_format == "wav"
