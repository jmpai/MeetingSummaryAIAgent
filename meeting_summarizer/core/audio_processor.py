"""Audio processing module — handles extraction, format conversion, and chunking."""

from __future__ import annotations

import tempfile
from pathlib import Path

from pydub import AudioSegment

from meeting_summarizer.utils.config import AudioConfig


class AudioProcessor:
    """Processes audio/video files into chunks suitable for the Whisper API."""

    def __init__(self, config: AudioConfig | None = None) -> None:
        self.config = config or AudioConfig()

    def validate_file(self, file_path: Path) -> None:
        """Validate that the file exists and has a supported format."""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        ext = file_path.suffix.lstrip(".").lower()
        if ext not in self.config.supported_formats:
            raise ValueError(
                f"Unsupported format: .{ext}. "
                f"Supported: {', '.join(self.config.supported_formats)}"
            )

    def load_audio(self, file_path: Path) -> AudioSegment:
        """Load an audio or video file into an AudioSegment.

        For video files (mp4, webm), the audio track is extracted automatically
        by pydub/ffmpeg.
        """
        self.validate_file(file_path)
        ext = file_path.suffix.lstrip(".").lower()

        # pydub uses ffmpeg under the hood — it handles video → audio extraction
        if ext == "mp3":
            return AudioSegment.from_mp3(str(file_path))
        elif ext == "wav":
            return AudioSegment.from_wav(str(file_path))
        elif ext == "ogg":
            return AudioSegment.from_ogg(str(file_path))
        elif ext == "flac":
            return AudioSegment.from_file(str(file_path), format="flac")
        else:
            # mp4, m4a, webm, mpeg, mpga — ffmpeg handles all of these
            return AudioSegment.from_file(str(file_path), format=ext)

    def get_duration_seconds(self, audio: AudioSegment) -> float:
        """Return the duration of an AudioSegment in seconds."""
        return len(audio) / 1000.0

    def chunk_audio(self, audio: AudioSegment) -> list[Path]:
        """Split audio into chunks that fit within the Whisper API size limit.

        Returns a list of temporary file paths to the exported chunks.
        """
        chunk_duration = self.config.chunk_duration_ms
        total_duration = len(audio)
        chunks: list[Path] = []

        for start_ms in range(0, total_duration, chunk_duration):
            end_ms = min(start_ms + chunk_duration, total_duration)
            chunk = audio[start_ms:end_ms]

            tmp = tempfile.NamedTemporaryFile(
                suffix=f".{self.config.export_format}",
                delete=False,
                prefix=f"chunk_{start_ms // 1000}_",
            )
            chunk.export(
                tmp.name,
                format=self.config.export_format,
                bitrate=self.config.export_bitrate,
            )
            chunks.append(Path(tmp.name))

        return chunks

    def process(self, file_path: Path) -> tuple[list[Path], float]:
        """Full pipeline: load → chunk → return (chunk_paths, total_duration_seconds)."""
        audio = self.load_audio(file_path)
        duration = self.get_duration_seconds(audio)
        chunks = self.chunk_audio(audio)
        return chunks, duration
