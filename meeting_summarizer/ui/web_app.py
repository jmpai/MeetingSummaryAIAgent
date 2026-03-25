"""Streamlit web UI for the Meeting Summarizer agent."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

import streamlit as st

from meeting_summarizer.utils.config import AgentConfig
from meeting_summarizer.core.agent import MeetingSummaryAgent
from meeting_summarizer.output.docx_report import DocxReportGenerator


def run_app() -> None:
    """Launch the Streamlit web application."""

    st.set_page_config(
        page_title="Meeting Summarizer AI",
        page_icon="🎙️",
        layout="wide",
    )

    # --- Header ---
    st.title("🎙️ Meeting Summarizer AI Agent")
    st.markdown(
        "Upload a meeting recording (MP4, MP3, WAV, M4A, etc.) to get an AI-powered "
        "transcription with speaker identification and a professional summary report."
    )
    st.divider()

    # --- Sidebar Configuration ---
    with st.sidebar:
        st.header("⚙️ Configuration")

        api_key = st.text_input(
            "OpenAI API Key",
            type="password",
            help="Your OpenAI API key. Required for Whisper transcription and GPT summarization.",
            value=st.session_state.get("api_key", ""),
        )
        if api_key:
            st.session_state["api_key"] = api_key

        st.divider()

        gpt_model = st.selectbox(
            "GPT Model",
            options=["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
            index=0,
            help="Model used for speaker diarization and summarization.",
        )

        whisper_model = st.selectbox(
            "Whisper Model",
            options=["whisper-1"],
            index=0,
            help="OpenAI Whisper model for transcription.",
        )

        language = st.text_input(
            "Language (optional)",
            placeholder="e.g., en, es, fr",
            help="ISO-639-1 language code. Leave blank for auto-detection.",
        )

        chunk_duration = st.slider(
            "Chunk Duration (seconds)",
            min_value=60,
            max_value=1800,
            value=600,
            step=60,
            help="Audio is split into chunks of this duration for processing.",
        )

    # --- File Upload ---
    col1, col2 = st.columns([2, 1])

    with col1:
        uploaded_file = st.file_uploader(
            "Upload Meeting Recording",
            type=["mp4", "mp3", "wav", "m4a", "webm", "ogg", "flac", "mpeg", "mpga"],
            help="Supported formats: MP4, MP3, WAV, M4A, WebM, OGG, FLAC",
        )

    with col2:
        if uploaded_file:
            st.metric("File Size", f"{uploaded_file.size / (1024*1024):.1f} MB")
            st.caption(f"Format: {uploaded_file.name.split('.')[-1].upper()}")

    # --- Process Button ---
    if uploaded_file and api_key:
        if st.button("🚀 Process Meeting", type="primary", use_container_width=True):
            _process_file(uploaded_file, api_key, gpt_model, whisper_model, language, chunk_duration)

    elif uploaded_file and not api_key:
        st.warning("Please enter your OpenAI API key in the sidebar to proceed.")

    # --- Display Results ---
    if "result" in st.session_state and st.session_state["result"] is not None:
        _display_results(st.session_state["result"])


def _process_file(uploaded_file, api_key, gpt_model, whisper_model, language, chunk_duration):
    """Run the agent pipeline on the uploaded file."""

    # Save uploaded file to a temp location
    suffix = f".{uploaded_file.name.split('.')[-1]}"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(uploaded_file.getbuffer())
        tmp_path = Path(tmp.name)

    # Build config
    config = AgentConfig(openai_api_key=api_key)
    config.gpt.model = gpt_model
    config.whisper.model = whisper_model
    config.whisper.language = language if language else None
    config.audio.chunk_duration_ms = chunk_duration * 1000

    # Progress display
    progress_bar = st.progress(0, text="Initializing...")
    status_text = st.empty()

    def on_progress(step: str, detail: str, progress: float):
        progress_bar.progress(progress, text=detail)

    # Run agent
    try:
        agent = MeetingSummaryAgent(config)
        agent.on_progress(on_progress)
        result = agent.process(tmp_path)
        st.session_state["result"] = result
        progress_bar.progress(1.0, text="Processing complete!")
        st.success("Meeting processed successfully!")
        st.rerun()
    except Exception as e:
        st.error(f"Error processing file: {e}")
    finally:
        try:
            tmp_path.unlink()
        except OSError:
            pass


def _display_results(result):
    """Display the transcription results in the web UI."""

    st.divider()

    # --- Meeting Details ---
    st.header("📋 Meeting Details")
    meta = result.metadata

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Title", meta.title)
        st.metric("Date", meta.date)
    with col2:
        st.metric("Time", meta.time)
        st.metric("Location", meta.location)
    with col3:
        st.metric("Duration", result.duration_formatted)
        st.metric("Speakers", str(len(result.speakers)))

    # --- Participants ---
    st.header("👥 Participants")
    if result.speakers:
        speaker_data = []
        for s in result.speakers:
            m, sec = divmod(int(s.total_speaking_time), 60)
            speaker_data.append({
                "Speaker": s.label,
                "Speaking Time": f"{m}m {sec}s",
                "Segments": s.segment_count,
            })
        st.table(speaker_data)

    # --- Summary ---
    st.header("📝 Meeting Summary")
    st.markdown(result.summary)

    # --- Transcript ---
    st.header("🎤 Full Transcript")

    with st.expander("View full transcript", expanded=False):
        last_minute = -1
        for seg in result.segments:
            current_minute = int(seg.start // 60)
            if current_minute > last_minute:
                last_minute = current_minute
                st.markdown(f"---\n**Minute {current_minute}**")

            ts = _fmt_ts(seg.start)
            st.markdown(f"`[{ts}]` **{seg.speaker}:** {seg.text}")

    # --- Download Report ---
    st.divider()
    st.header("📥 Download Report")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
        generator = DocxReportGenerator()
        generator.generate(result, tmp.name)
        tmp_path = Path(tmp.name)

    with open(tmp_path, "rb") as f:
        st.download_button(
            label="Download .docx Report",
            data=f.read(),
            file_name=f"{meta.title.replace(' ', '_')}_summary.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            type="primary",
            use_container_width=True,
        )

    try:
        tmp_path.unlink()
    except OSError:
        pass

    # --- Clear Results ---
    if st.button("🔄 Process Another File"):
        st.session_state["result"] = None
        st.rerun()


def _fmt_ts(seconds: float) -> str:
    total = int(seconds)
    h, r = divmod(total, 3600)
    m, s = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"


if __name__ == "__main__":
    run_app()
