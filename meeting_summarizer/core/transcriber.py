"""Transcription module — uses OpenAI Whisper for speech-to-text and GPT for speaker diarization."""

from __future__ import annotations

import json
from pathlib import Path

from openai import OpenAI

from meeting_summarizer.utils.config import AgentConfig
from meeting_summarizer.utils.models import TimestampedSegment, SpeakerInfo


DIARIZATION_SYSTEM_PROMPT = """You are an expert speaker diarization system. You will receive a
meeting transcript with timestamped segments. Your job is to identify distinct speakers and assign
a speaker label to each segment.

Analyze the transcript for:
1. Voice/speech pattern changes (indicated by context, topic shifts, conversational turns)
2. Self-introductions or references to names
3. Conversational patterns (questions vs answers, facilitation vs participation)
4. Topic expertise signals

Rules:
- Assign labels like "Speaker 1", "Speaker 2", etc.
- If a speaker introduces themselves by name, use their actual name instead
- Consecutive segments with the same speaker should get the same label
- Be consistent — the same speaker always gets the same label throughout
- When uncertain, use context clues to make the best assignment

Return your response as a JSON array where each element has:
{
    "segment_index": <int>,
    "speaker": "<speaker label>",
    "confidence": <float 0-1>
}
"""


class Transcriber:
    """Handles transcription via Whisper and speaker identification via GPT."""

    def __init__(self, config: AgentConfig) -> None:
        self.config = config
        self.client = OpenAI(api_key=config.openai_api_key)

    def transcribe_chunk(self, chunk_path: Path, time_offset: float = 0.0) -> list[TimestampedSegment]:
        """Transcribe a single audio chunk using the Whisper API.

        Args:
            chunk_path: Path to the audio chunk file.
            time_offset: Seconds to add to timestamps (for multi-chunk alignment).

        Returns:
            List of TimestampedSegment with absolute timestamps.
        """
        with open(chunk_path, "rb") as audio_file:
            response = self.client.audio.transcriptions.create(
                model=self.config.whisper.model,
                file=audio_file,
                response_format=self.config.whisper.response_format,
                temperature=self.config.whisper.temperature,
                timestamp_granularities=["segment"],
                **({"language": self.config.whisper.language} if self.config.whisper.language else {}),
            )

        segments: list[TimestampedSegment] = []

        # verbose_json returns segments with start/end timestamps
        if hasattr(response, "segments") and response.segments:
            for seg in response.segments:
                segments.append(
                    TimestampedSegment(
                        start=seg["start"] + time_offset,
                        end=seg["end"] + time_offset,
                        text=seg["text"].strip(),
                    )
                )
        else:
            # Fallback: treat entire response as one segment
            text = response.text if hasattr(response, "text") else str(response)
            segments.append(
                TimestampedSegment(
                    start=time_offset,
                    end=time_offset,
                    text=text.strip(),
                )
            )

        return segments

    def transcribe_all_chunks(self, chunk_paths: list[Path], chunk_duration_ms: int) -> list[TimestampedSegment]:
        """Transcribe all chunks sequentially, aligning timestamps.

        Args:
            chunk_paths: Ordered list of chunk file paths.
            chunk_duration_ms: Duration of each chunk in milliseconds (for offset calculation).

        Returns:
            Combined list of TimestampedSegments with correct absolute timestamps.
        """
        all_segments: list[TimestampedSegment] = []

        for i, chunk_path in enumerate(chunk_paths):
            time_offset = (i * chunk_duration_ms) / 1000.0
            segments = self.transcribe_chunk(chunk_path, time_offset=time_offset)
            all_segments.extend(segments)

        return all_segments

    def identify_speakers(self, segments: list[TimestampedSegment]) -> tuple[list[TimestampedSegment], list[SpeakerInfo]]:
        """Use GPT to identify and label speakers in the transcript.

        Args:
            segments: List of transcribed segments without speaker labels.

        Returns:
            Tuple of (updated segments with speaker labels, list of SpeakerInfo).
        """
        # Build the transcript text for GPT to analyze
        transcript_for_analysis = []
        for i, seg in enumerate(segments):
            transcript_for_analysis.append({
                "segment_index": i,
                "start": round(seg.start, 2),
                "end": round(seg.end, 2),
                "text": seg.text,
            })

        # Send to GPT for diarization
        response = self.client.chat.completions.create(
            model=self.config.gpt.model,
            temperature=self.config.gpt.temperature,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": DIARIZATION_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        "Please analyze the following transcript segments and identify the speakers. "
                        "Return your response as a JSON object with a 'diarization' key containing "
                        "the array of speaker assignments.\n\n"
                        f"Transcript segments:\n{json.dumps(transcript_for_analysis, indent=2)}"
                    ),
                },
            ],
        )

        # Parse GPT response
        try:
            result = json.loads(response.choices[0].message.content)
            assignments = result.get("diarization", [])
        except (json.JSONDecodeError, KeyError, IndexError):
            # Fallback: all segments assigned to "Speaker 1"
            assignments = [{"segment_index": i, "speaker": "Speaker 1"} for i in range(len(segments))]

        # Apply speaker labels to segments
        speaker_map: dict[int, str] = {}
        for assignment in assignments:
            idx = assignment.get("segment_index", -1)
            speaker = assignment.get("speaker", "Unknown")
            if 0 <= idx < len(segments):
                speaker_map[idx] = speaker

        for i, seg in enumerate(segments):
            seg.speaker = speaker_map.get(i, "Unknown")

        # Build speaker info
        speaker_stats: dict[str, SpeakerInfo] = {}
        for seg in segments:
            if seg.speaker not in speaker_stats:
                speaker_stats[seg.speaker] = SpeakerInfo(label=seg.speaker)
            info = speaker_stats[seg.speaker]
            info.total_speaking_time += seg.end - seg.start
            info.segment_count += 1

        speakers = sorted(speaker_stats.values(), key=lambda s: s.total_speaking_time, reverse=True)

        return segments, speakers
