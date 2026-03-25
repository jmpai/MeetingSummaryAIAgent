"""Data models used across the Meeting Summarizer agent."""

from __future__ import annotations

from pydantic import BaseModel, Field


class TimestampedSegment(BaseModel):
    """A single segment of transcribed audio with timing information."""

    start: float = Field(description="Start time in seconds")
    end: float = Field(description="End time in seconds")
    text: str = Field(description="Transcribed text content")
    speaker: str = Field(default="Unknown", description="Identified speaker label")


class SpeakerInfo(BaseModel):
    """Information about an identified speaker."""

    label: str = Field(description="Speaker label (e.g., 'Speaker 1', or identified name)")
    total_speaking_time: float = Field(default=0.0, description="Total speaking time in seconds")
    segment_count: int = Field(default=0, description="Number of segments spoken")


class MeetingMetadata(BaseModel):
    """Metadata extracted from the meeting."""

    title: str = Field(default="Untitled Meeting", description="Meeting title if detected")
    date: str = Field(default="Not specified", description="Meeting date if mentioned")
    time: str = Field(default="Not specified", description="Meeting time if mentioned")
    location: str = Field(default="Not specified", description="Meeting location if mentioned")
    duration_seconds: float = Field(default=0.0, description="Total meeting duration in seconds")
    participants: list[str] = Field(default_factory=list, description="List of identified participants")


class TranscriptionResult(BaseModel):
    """Complete result from the transcription pipeline."""

    segments: list[TimestampedSegment] = Field(default_factory=list)
    speakers: list[SpeakerInfo] = Field(default_factory=list)
    metadata: MeetingMetadata = Field(default_factory=MeetingMetadata)
    summary: str = Field(default="", description="AI-generated meeting summary")
    raw_text: str = Field(default="", description="Full raw transcript text")

    @property
    def duration_formatted(self) -> str:
        """Return the meeting duration as a human-readable string."""
        total = int(self.metadata.duration_seconds)
        hours, remainder = divmod(total, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours > 0:
            return f"{hours}h {minutes}m {seconds}s"
        return f"{minutes}m {seconds}s"
