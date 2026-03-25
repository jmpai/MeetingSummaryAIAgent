"""DOCX report generator — produces a professional Word document from transcription results."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT

from meeting_summarizer.utils.models import TranscriptionResult


class DocxReportGenerator:
    """Generates a professional .docx meeting summary report."""

    def __init__(self) -> None:
        self.doc = Document()
        self._setup_styles()

    def _setup_styles(self) -> None:
        """Configure document styles for a clean, professional look."""
        style = self.doc.styles["Normal"]
        font = style.font
        font.name = "Calibri"
        font.size = Pt(11)
        font.color.rgb = RGBColor(0x33, 0x33, 0x33)

        pf = style.paragraph_format
        pf.space_after = Pt(6)
        pf.space_before = Pt(0)

    def _add_title(self, text: str) -> None:
        """Add a styled document title."""
        title = self.doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = title.add_run(text)
        run.font.size = Pt(24)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x1A, 0x47, 0x7A)
        title.paragraph_format.space_after = Pt(4)

        # Subtitle line
        subtitle = self.doc.add_paragraph()
        subtitle.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = subtitle.add_run("AI-Generated Meeting Summary")
        run.font.size = Pt(12)
        run.font.italic = True
        run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
        subtitle.paragraph_format.space_after = Pt(18)

    def _add_section_heading(self, text: str) -> None:
        """Add a styled section heading."""
        heading = self.doc.add_paragraph()
        run = heading.add_run(text)
        run.font.size = Pt(14)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0x1A, 0x47, 0x7A)
        heading.paragraph_format.space_before = Pt(18)
        heading.paragraph_format.space_after = Pt(8)

        # Add a thin horizontal line via bottom border
        pf = heading.paragraph_format
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement

        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "4")
        bottom.set(qn("w:space"), "4")
        bottom.set(qn("w:color"), "1A477A")
        pBdr.append(bottom)
        heading._p.get_or_add_pPr().append(pBdr)

    def _add_metadata_table(self, result: TranscriptionResult) -> None:
        """Add a meeting details table."""
        meta = result.metadata
        data = [
            ("Meeting Title", meta.title),
            ("Date", meta.date),
            ("Time", meta.time),
            ("Location", meta.location),
            ("Duration", result.duration_formatted),
            ("Speakers Identified", str(len(result.speakers))),
        ]

        table = self.doc.add_table(rows=len(data), cols=2)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER

        for i, (label, value) in enumerate(data):
            row = table.rows[i]

            # Label cell
            cell_label = row.cells[0]
            cell_label.width = Inches(2.5)
            p = cell_label.paragraphs[0]
            run = p.add_run(label)
            run.font.bold = True
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0x1A, 0x47, 0x7A)

            # Value cell
            cell_value = row.cells[1]
            cell_value.width = Inches(4.0)
            p = cell_value.paragraphs[0]
            run = p.add_run(value)
            run.font.size = Pt(10)

        # Style the table
        self._style_table(table)

    def _add_speakers_section(self, result: TranscriptionResult) -> None:
        """Add the speakers/participants section."""
        self._add_section_heading("Participants")

        if result.speakers:
            table = self.doc.add_table(rows=len(result.speakers) + 1, cols=3)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER

            # Header row
            headers = ["Speaker", "Speaking Time", "Segments"]
            for j, header_text in enumerate(headers):
                cell = table.rows[0].cells[j]
                p = cell.paragraphs[0]
                run = p.add_run(header_text)
                run.font.bold = True
                run.font.size = Pt(10)
                run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

                # Header background
                from docx.oxml.ns import qn
                from docx.oxml import OxmlElement

                shading = OxmlElement("w:shd")
                shading.set(qn("w:fill"), "1A477A")
                shading.set(qn("w:val"), "clear")
                cell._tc.get_or_add_tcPr().append(shading)

            # Data rows
            for i, speaker in enumerate(result.speakers):
                row = table.rows[i + 1]
                row.cells[0].paragraphs[0].add_run(speaker.label).font.size = Pt(10)

                duration = self._format_speaking_time(speaker.total_speaking_time)
                row.cells[1].paragraphs[0].add_run(duration).font.size = Pt(10)
                row.cells[2].paragraphs[0].add_run(str(speaker.segment_count)).font.size = Pt(10)

            self._style_table(table)
        else:
            self.doc.add_paragraph("No speakers could be identified.")

    def _add_summary_section(self, result: TranscriptionResult) -> None:
        """Add the meeting summary section."""
        self._add_section_heading("Meeting Summary")

        for paragraph_text in result.summary.split("\n\n"):
            paragraph_text = paragraph_text.strip()
            if not paragraph_text:
                continue

            if paragraph_text.startswith("Detailed Notes:"):
                self._add_section_heading("Detailed Notes")
                paragraph_text = paragraph_text.replace("Detailed Notes:", "").strip()
                if not paragraph_text:
                    continue

            p = self.doc.add_paragraph()
            run = p.add_run(paragraph_text)
            run.font.size = Pt(11)
            p.paragraph_format.space_after = Pt(8)

    def _add_transcript_section(self, result: TranscriptionResult) -> None:
        """Add the raw transcript with timestamps and minute markers."""
        self._add_section_heading("Full Transcript")

        # Add a note about timestamps
        note = self.doc.add_paragraph()
        run = note.add_run("Timestamps are shown in [MM:SS] or [HH:MM:SS] format. "
                           "Minute markers are indicated with horizontal rules.")
        run.font.size = Pt(9)
        run.font.italic = True
        run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
        note.paragraph_format.space_after = Pt(12)

        last_minute_marker = -1

        for seg in result.segments:
            current_minute = int(seg.start // 60)

            # Add minute marker if we've crossed a minute boundary
            if current_minute > last_minute_marker:
                last_minute_marker = current_minute
                marker = self.doc.add_paragraph()
                marker.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = marker.add_run(f"--- Minute {current_minute} ---")
                run.font.size = Pt(9)
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x1A, 0x47, 0x7A)
                marker.paragraph_format.space_before = Pt(12)
                marker.paragraph_format.space_after = Pt(4)

            # Add transcript line
            p = self.doc.add_paragraph()
            p.paragraph_format.space_after = Pt(3)

            # Timestamp
            ts = self._format_timestamp(seg.start)
            ts_run = p.add_run(f"[{ts}] ")
            ts_run.font.size = Pt(9)
            ts_run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)

            # Speaker name
            speaker_run = p.add_run(f"{seg.speaker}: ")
            speaker_run.font.size = Pt(10)
            speaker_run.font.bold = True
            speaker_run.font.color.rgb = RGBColor(0x1A, 0x47, 0x7A)

            # Text
            text_run = p.add_run(seg.text)
            text_run.font.size = Pt(10)

    def generate(self, result: TranscriptionResult, output_path: str | Path) -> Path:
        """Generate the full .docx report.

        Args:
            result: The TranscriptionResult from the agent pipeline.
            output_path: Where to save the .docx file.

        Returns:
            Path to the saved document.
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Build document sections
        self._add_title(result.metadata.title)
        self._add_section_heading("Meeting Details")
        self._add_metadata_table(result)
        self._add_speakers_section(result)
        self._add_summary_section(result)
        self._add_transcript_section(result)

        # Footer
        self.doc.add_paragraph()
        footer = self.doc.add_paragraph()
        footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = footer.add_run("Generated by Meeting Summarizer AI Agent")
        run.font.size = Pt(8)
        run.font.italic = True
        run.font.color.rgb = RGBColor(0xAA, 0xAA, 0xAA)

        self.doc.save(str(output_path))
        return output_path

    @staticmethod
    def _format_timestamp(seconds: float) -> str:
        total = int(seconds)
        h, r = divmod(total, 3600)
        m, s = divmod(r, 60)
        return f"{h:02d}:{m:02d}:{s:02d}" if h > 0 else f"{m:02d}:{s:02d}"

    @staticmethod
    def _format_speaking_time(seconds: float) -> str:
        total = int(seconds)
        m, s = divmod(total, 60)
        return f"{m}m {s}s"

    @staticmethod
    def _style_table(table) -> None:
        """Apply clean styling to a table."""
        from docx.oxml.ns import qn
        from docx.oxml import OxmlElement

        tbl = table._tbl
        tblPr = tbl.tblPr if tbl.tblPr is not None else OxmlElement("w:tblPr")

        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            element = OxmlElement(f"w:{edge}")
            element.set(qn("w:val"), "single")
            element.set(qn("w:sz"), "4")
            element.set(qn("w:space"), "0")
            element.set(qn("w:color"), "CCCCCC")
            borders.append(element)

        tblPr.append(borders)
