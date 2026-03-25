"""Tests for data models."""

from meeting_summarizer.utils.models import (
    TimestampedSegment,
    SpeakerInfo,
    MeetingMetadata,
    TranscriptionResult,
)


def test_timestamped_segment_defaults():
    seg = TimestampedSegment(start=0.0, end=5.0, text="Hello")
    assert seg.speaker == "Unknown"
    assert seg.start == 0.0
    assert seg.end == 5.0
    assert seg.text == "Hello"


def test_speaker_info_defaults():
    info = SpeakerInfo(label="Speaker 1")
    assert info.total_speaking_time == 0.0
    assert info.segment_count == 0


def test_meeting_metadata_defaults():
    meta = MeetingMetadata()
    assert meta.title == "Untitled Meeting"
    assert meta.date == "Not specified"
    assert meta.location == "Not specified"
    assert meta.participants == []


def test_transcription_result_duration_formatted():
    result = TranscriptionResult()
    result.metadata.duration_seconds = 3725  # 1h 2m 5s
    assert result.duration_formatted == "1h 2m 5s"

    result.metadata.duration_seconds = 125  # 2m 5s
    assert result.duration_formatted == "2m 5s"


def test_transcription_result_duration_zero():
    result = TranscriptionResult()
    result.metadata.duration_seconds = 0
    assert result.duration_formatted == "0m 0s"
