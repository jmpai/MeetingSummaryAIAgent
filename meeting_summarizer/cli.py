"""Command-line interface for the Meeting Summarizer agent."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from meeting_summarizer.utils.config import AgentConfig
from meeting_summarizer.core.agent import MeetingSummaryAgent
from meeting_summarizer.output.docx_report import DocxReportGenerator


@click.command()
@click.argument("file_path", type=click.Path(exists=True, path_type=Path))
@click.option(
    "--api-key",
    envvar="OPENAI_API_KEY",
    help="OpenAI API key (or set OPENAI_API_KEY env var).",
)
@click.option(
    "--output", "-o",
    type=click.Path(path_type=Path),
    default=None,
    help="Output .docx file path. Defaults to <input_name>_summary.docx.",
)
@click.option(
    "--model",
    default="gpt-4o",
    help="GPT model for summarization and diarization.",
    show_default=True,
)
@click.option(
    "--whisper-model",
    default="whisper-1",
    help="Whisper model for transcription.",
    show_default=True,
)
@click.option(
    "--language",
    default=None,
    help="ISO-639-1 language code (e.g., 'en'). Auto-detects if not set.",
)
@click.option(
    "--chunk-duration",
    default=600,
    help="Audio chunk duration in seconds.",
    show_default=True,
)
def main(
    file_path: Path,
    api_key: str | None,
    output: Path | None,
    model: str,
    whisper_model: str,
    language: str | None,
    chunk_duration: int,
) -> None:
    """Transcribe and summarize a meeting audio/video file.

    FILE_PATH is the path to an audio or video file (MP4, MP3, WAV, M4A, etc.).

    The agent will:
      1. Extract and process the audio
      2. Transcribe using OpenAI Whisper
      3. Identify different speakers
      4. Generate a meeting summary
      5. Produce a professional .docx report
    """
    # Resolve output path
    if output is None:
        output = file_path.parent / f"{file_path.stem}_summary.docx"

    # Build config
    config = AgentConfig(
        openai_api_key=api_key or "",
    )
    config.gpt.model = model
    config.whisper.model = whisper_model
    config.whisper.language = language
    config.audio.chunk_duration_ms = chunk_duration * 1000

    # Validate
    try:
        config.validate_api_key()
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    # Progress callback
    def on_progress(step: str, detail: str, progress: float) -> None:
        bar_width = 30
        filled = int(bar_width * progress)
        bar = "█" * filled + "░" * (bar_width - filled)
        pct = int(progress * 100)
        click.echo(f"\r  [{bar}] {pct:3d}%  {detail:<60}", nl=False)
        if progress >= 1.0:
            click.echo()

    # Run the agent
    click.echo(f"\n  Meeting Summarizer AI Agent")
    click.echo(f"  {'─' * 40}")
    click.echo(f"  Input:  {file_path.name}")
    click.echo(f"  Output: {output.name}")
    click.echo(f"  Model:  {model}")
    click.echo(f"  {'─' * 40}\n")

    try:
        agent = MeetingSummaryAgent(config)
        agent.on_progress(on_progress)
        result = agent.process(file_path)
    except FileNotFoundError as e:
        click.echo(f"\nError: {e}", err=True)
        sys.exit(1)
    except ValueError as e:
        click.echo(f"\nError: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"\nUnexpected error: {e}", err=True)
        sys.exit(1)

    # Generate report
    click.echo("\n  Generating .docx report...")
    generator = DocxReportGenerator()
    report_path = generator.generate(result, output)

    # Print summary to console
    click.echo(f"\n  {'─' * 40}")
    click.echo(f"  Meeting: {result.metadata.title}")
    click.echo(f"  Duration: {result.duration_formatted}")
    click.echo(f"  Speakers: {', '.join(s.label for s in result.speakers)}")
    click.echo(f"  Segments: {len(result.segments)}")
    click.echo(f"  {'─' * 40}")
    click.echo(f"\n  Report saved to: {report_path}")
    click.echo()


if __name__ == "__main__":
    main()
