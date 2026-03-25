# Meeting Summarizer AI Agent

An AI-powered meeting transcription and summarization agent that processes audio/video files,
identifies different speakers, and generates professional Word document reports.

## Features

- **Audio/Video Support** — Accepts MP4, MP3, WAV, M4A, WebM, OGG, FLAC, and more
- **Whisper Transcription** — Uses OpenAI Whisper for accurate speech-to-text
- **Speaker Diarization** — GPT-powered identification of distinct speakers
- **Meeting Summarization** — Automatic extraction of key topics, decisions, and action items
- **Metadata Detection** — Identifies meeting title, date, time, and location from context
- **Professional Reports** — Generates formatted .docx documents with timestamped transcripts
- **Minute Markers** — Transcript includes markers at every minute boundary
- **CLI + Web UI** — Use from the command line or through a Streamlit web interface

## Prerequisites

- Python 3.9+
- FFmpeg (required by pydub for audio processing)
- An OpenAI API key

### Installing FFmpeg

```bash
# macOS
brew install ffmpeg

# Ubuntu / Debian
sudo apt-get install ffmpeg

# Windows (via chocolatey)
choco install ffmpeg
```

## Installation

```bash
# Clone the repository
git clone https://github.com/jpcola/meeting-summarizer.git
cd meeting-summarizer

# Install the package
pip install .

# Or install in editable mode for development
pip install -e ".[dev]"
```

## Configuration

Create a `.env` file in the project root (or export the variable):

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

Or export directly:

```bash
export OPENAI_API_KEY="sk-your-api-key-here"
```

## Usage

### Command Line

```bash
# Basic usage — processes the file and outputs a .docx summary
meeting-summarizer recording.mp4

# Specify output path
meeting-summarizer recording.mp4 -o my_report.docx

# Use a specific GPT model
meeting-summarizer recording.mp4 --model gpt-4o-mini

# Set language explicitly (instead of auto-detect)
meeting-summarizer recording.mp4 --language en

# Pass API key directly
meeting-summarizer recording.mp4 --api-key sk-your-key
```

### Web UI (Streamlit)

```bash
# Launch the web interface
streamlit run meeting_summarizer/ui/web_app.py
```

Then open your browser to `http://localhost:8501`. From there you can:

1. Enter your OpenAI API key in the sidebar
2. Upload an audio/video file
3. Click "Process Meeting"
4. View the results and download the .docx report

### Python API

```python
from meeting_summarizer.utils.config import AgentConfig
from meeting_summarizer.core.agent import MeetingSummaryAgent
from meeting_summarizer.output.docx_report import DocxReportGenerator

# Configure
config = AgentConfig(openai_api_key="sk-your-key")

# Process
agent = MeetingSummaryAgent(config)
result = agent.process("meeting.mp4")

# Access results
print(result.metadata.title)
print(result.summary)
for seg in result.segments:
    print(f"[{seg.start:.1f}s] {seg.speaker}: {seg.text}")

# Generate .docx report
generator = DocxReportGenerator()
generator.generate(result, "meeting_summary.docx")
```

## Output Format

The generated .docx report includes:

1. **Meeting Details** — Title, date, time, location, duration
2. **Participants** — Table of speakers with speaking time and segment counts
3. **Meeting Summary** — Executive summary with key decisions and action items
4. **Detailed Notes** — Thorough topic-by-topic breakdown
5. **Full Transcript** — Timestamped, speaker-labeled transcript with minute markers

## Project Structure

```
meeting-summarizer/
├── meeting_summarizer/
│   ├── __init__.py
│   ├── cli.py                  # CLI entry point
│   ├── core/
│   │   ├── agent.py            # Main orchestrator
│   │   ├── audio_processor.py  # Audio loading, chunking
│   │   ├── summarizer.py       # GPT summarization
│   │   └── transcriber.py      # Whisper transcription + diarization
│   ├── output/
│   │   └── docx_report.py      # .docx report generator
│   ├── ui/
│   │   └── web_app.py          # Streamlit web UI
│   └── utils/
│       ├── config.py           # Configuration models
│       └── models.py           # Data models
├── tests/
│   ├── test_audio_processor.py
│   ├── test_config.py
│   └── test_models.py
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```

## Development

```bash
# Install with dev dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# Lint
ruff check .
```

## License

MIT
# MeetingSummaryAIAgent
# MeetingSummaryAIAgent
# MeetingSummaryAIAgent
