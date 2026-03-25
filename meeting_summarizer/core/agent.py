"""Main agent orchestrator — coordinates the full transcription and summarization pipeline."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

from meeting_summarizer.utils.config import AgentConfig
from meeting_summarizer.utils.models import TranscriptionResult
from meeting_summarizer.core.audio_processor import AudioProcessor
from meeting_summarizer.core.transcriber import Transcriber
from meeting_summarizer.core.summarizer import Summarizer


class MeetingSummaryAgent:
    """High-level agent that orchestrates the full meeting summarization pipeline.

    Pipeline steps:
        1. Load and validate the audio/video file
        2. Chunk the audio into segments suitable for Whisper
        3. Transcribe each chunk via Whisper API
        4. Identify speakers via GPT-based diarization
        5. Generate a meeting summary via GPT
        6. Return a structured TranscriptionResult

    Usage:
        agent = MeetingSummaryAgent(config)
        result = agent.process("meeting.mp4")
    """

    def __init__(self, config: AgentConfig | None = None) -> None:
        self.config = config or AgentConfig()
        self.config.validate_api_key()

        self.audio_processor = AudioProcessor(self.config.audio)
        self.transcriber = Transcriber(self.config)
        self.summarizer = Summarizer(self.config)

        self._callbacks: dict[str, list] = {
            "on_progress": [],
        }

    def on_progress(self, callback) -> None:
        """Register a callback for progress updates.

        Callback signature: callback(step: str, detail: str, progress: float)
        where progress is 0.0–1.0.
        """
        self._callbacks["on_progress"].append(callback)

    def _emit_progress(self, step: str, detail: str, progress: float) -> None:
        """Emit a progress event to all registered callbacks."""
        for cb in self._callbacks["on_progress"]:
            cb(step, detail, progress)

    def process(self, file_path: str | Path) -> TranscriptionResult:
        """Run the full pipeline on an audio/video file.

        Args:
            file_path: Path to the audio or video file.

        Returns:
            TranscriptionResult with segments, speakers, metadata, and summary.
        """
        file_path = Path(file_path)

        # Step 1: Process audio
        self._emit_progress("audio", f"Loading and processing: {file_path.name}", 0.1)
        chunk_paths, duration = self.audio_processor.process(file_path)
        self._emit_progress("audio", f"Split into {len(chunk_paths)} chunk(s)", 0.2)

        try:
            # Step 2: Transcribe
            self._emit_progress("transcribe", "Transcribing audio with Whisper...", 0.3)
            segments = self.transcriber.transcribe_all_chunks(
                chunk_paths, self.config.audio.chunk_duration_ms
            )
            self._emit_progress("transcribe", f"Transcribed {len(segments)} segments", 0.5)

            # Step 3: Speaker diarization
            self._emit_progress("diarize", "Identifying speakers...", 0.6)
            segments, speakers = self.transcriber.identify_speakers(segments)
            self._emit_progress("diarize", f"Identified {len(speakers)} speaker(s)", 0.7)

            # Step 4: Summarize
            self._emit_progress("summarize", "Generating meeting summary...", 0.8)
            summary, metadata = self.summarizer.summarize(segments, speakers, duration)
            metadata.duration_seconds = duration
            self._emit_progress("summarize", "Summary complete", 0.9)

            # Build raw text
            raw_text = "\n".join(
                f"[{self._fmt_ts(seg.start)}] {seg.speaker}: {seg.text}"
                for seg in segments
            )

            result = TranscriptionResult(
                segments=segments,
                speakers=speakers,
                metadata=metadata,
                summary=summary,
                raw_text=raw_text,
            )

            self._emit_progress("complete", "Processing complete!", 1.0)
            return result

        finally:
            # Clean up temporary chunk files
            for chunk_path in chunk_paths:
                try:
                    os.unlink(chunk_path)
                except OSError:
                    pass

    @staticmethod
    def _fmt_ts(seconds: float) -> str:
        total = int(seconds)
        h, r = divmod(total, 3600)
        m, s = divmod(r, 60)
        return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"
