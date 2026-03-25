"""Summarization module — uses GPT to generate meeting summaries and extract metadata."""

from __future__ import annotations

import json

from openai import OpenAI

from meeting_summarizer.utils.config import AgentConfig
from meeting_summarizer.utils.models import (
    MeetingMetadata,
    TimestampedSegment,
    SpeakerInfo,
)


SUMMARY_SYSTEM_PROMPT = """You are an expert meeting summarizer. You will receive a meeting
transcript with speaker labels and timestamps. Produce a comprehensive meeting summary.

Your summary must include the following sections in order:

1. **Meeting Details** — Extract any mentioned meeting metadata:
   - Title or topic of the meeting
   - Date (if mentioned in the conversation)
   - Time (if mentioned)
   - Location (if mentioned, including virtual platform like Zoom, Teams, etc.)
   - Total duration (will be provided)

2. **Participants** — List all identified speakers with brief role descriptions if discernible.

3. **Executive Summary** — A concise 2-4 paragraph overview of the meeting covering:
   - Main purpose/objective of the meeting
   - Key topics discussed
   - Major decisions made
   - Action items and owners (if any)
   - Next steps

4. **Detailed Notes** — A thorough section covering each topic discussed, organized by theme
   rather than chronologically. Include who said what for important points.

Return your response as a JSON object with these keys:
{
    "title": "Meeting title or topic",
    "date": "Date if mentioned, else 'Not specified'",
    "time": "Time if mentioned, else 'Not specified'",
    "location": "Location if mentioned, else 'Not specified'",
    "participants": ["Speaker 1 - role if known", "Speaker 2 - role if known"],
    "executive_summary": "The executive summary text...",
    "detailed_notes": "The detailed notes text..."
}
"""


class Summarizer:
    """Generates meeting summaries using GPT."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self.client = OpenAI(api_key=config.openai_api_key)

    def _build_transcript_text(
        self,
        segments: list[TimestampedSegment],
        speakers: list[SpeakerInfo],
        duration_seconds: float,
    ) -> str:
        """Build a formatted transcript string for the GPT prompt."""
        lines = [f"Meeting duration: {self._format_duration(duration_seconds)}\n"]
        lines.append("Identified speakers: " + ", ".join(s.label for s in speakers))
        lines.append("\n--- TRANSCRIPT ---\n")

        for seg in segments:
            ts = self._format_timestamp(seg.start)
            lines.append(f"[{ts}] {seg.speaker}: {seg.text}")

        return "\n".join(lines)

    def summarize(
        self,
        segments: list[TimestampedSegment],
        speakers: list[SpeakerInfo],
        duration_seconds: float,
    ) -> tuple[str, MeetingMetadata]:
        """Generate a meeting summary and extract metadata.

        Args:
            segments: Diarized transcript segments.
            speakers: List of identified speakers.
            duration_seconds: Total meeting duration.

        Returns:
            Tuple of (summary_text, MeetingMetadata).
        """
        transcript_text = self._build_transcript_text(segments, speakers, duration_seconds)

        response = self.client.chat.completions.create(
            model=self.config.gpt.model,
            temperature=self.config.gpt.temperature,
            max_tokens=self.config.gpt.max_tokens,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        "Please summarize the following meeting transcript.\n\n"
                        f"{transcript_text}"
                    ),
                },
            ],
        )

        # Parse response
        try:
            result = json.loads(response.choices[0].message.content)
        except (json.JSONDecodeError, IndexError):
            result = {}

        # Build metadata
        metadata = MeetingMetadata(
            title=result.get("title", "Untitled Meeting"),
            date=result.get("date", "Not specified"),
            time=result.get("time", "Not specified"),
            location=result.get("location", "Not specified"),
            duration_seconds=duration_seconds,
            participants=result.get("participants", [s.label for s in speakers]),
        )

        # Build summary text
        executive = result.get("executive_summary", "Summary could not be generated.")
        detailed = result.get("detailed_notes", "")

        summary = f"{executive}"
        if detailed:
            summary += f"\n\nDetailed Notes:\n{detailed}"

        return summary, metadata

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        """Format seconds into HH:MM:SS."""
        total = int(seconds)
        h, remainder = divmod(total, 3600)
        m, s = divmod(remainder, 60)
        if h > 0:
            return f"{h:02d}:{m:02d}:{s:02d}"
        return f"{m:02d}:{s:02d}"

    @staticmethod
    def _format_duration(seconds: float) -> str:
        """Format duration into a human-readable string."""
        total = int(seconds)
        h, remainder = divmod(total, 3600)
        m, s = divmod(remainder, 60)
        if h > 0:
            return f"{h} hour(s), {m} minute(s), {s} second(s)"
        return f"{m} minute(s), {s} second(s)"
