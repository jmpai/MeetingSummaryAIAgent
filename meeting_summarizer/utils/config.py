"""Configuration and settings for the Meeting Summarizer agent."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field
from dotenv import load_dotenv

load_dotenv()


class WhisperConfig(BaseModel):
    """Configuration for OpenAI Whisper transcription."""

    model: str = Field(default="whisper-1", description="Whisper model identifier")
    language: str | None = Field(default=None, description="ISO-639-1 language code (auto-detect if None)")
    temperature: float = Field(default=0.0, description="Sampling temperature for transcription")
    response_format: str = Field(default="verbose_json", description="Response format from Whisper API")


class GPTConfig(BaseModel):
    """Configuration for GPT summarization."""

    model: str = Field(default="gpt-4o", description="GPT model for summarization and diarization")
    temperature: float = Field(default=0.3, description="Sampling temperature for summarization")
    max_tokens: int = Field(default=4096, description="Maximum tokens for summary output")


class AudioConfig(BaseModel):
    """Configuration for audio processing."""

    chunk_duration_ms: int = Field(default=600_000, description="Chunk duration in ms (default 10 min)")
    max_file_size_mb: int = Field(default=25, description="Max file size per chunk for Whisper API (MB)")
    supported_formats: list[str] = Field(
        default=["mp4", "mp3", "wav", "m4a", "webm", "ogg", "flac", "mpeg", "mpga"],
        description="Supported audio/video file formats",
    )
    export_format: str = Field(default="mp3", description="Format to export audio chunks as")
    export_bitrate: str = Field(default="128k", description="Bitrate for exported audio chunks")


class AgentConfig(BaseModel):
    """Top-level configuration for the Meeting Summarizer agent."""

    openai_api_key: str = Field(
        default_factory=lambda: os.getenv("OPENAI_API_KEY", ""),
        description="OpenAI API key",
    )
    whisper: WhisperConfig = Field(default_factory=WhisperConfig)
    gpt: GPTConfig = Field(default_factory=GPTConfig)
    audio: AudioConfig = Field(default_factory=AudioConfig)
    output_dir: Path = Field(default=Path("./output"), description="Directory for output files")

    def validate_api_key(self) -> None:
        """Raise an error if the API key is missing."""
        if not self.openai_api_key:
            raise ValueError(
                "OpenAI API key is required. Set the OPENAI_API_KEY environment variable "
                "or pass it directly via --api-key."
            )
