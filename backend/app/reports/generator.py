import io
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from xml.sax.saxutils import escape as xml_escape
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
    KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch


class ReportGenerator:
    def __init__(self):
        self._init_styles()

    def _init_styles(self):
        self.styles = getSampleStyleSheet()
        
        # Primary palette
        self.navy = colors.HexColor("#0B132B")
        self.electric_blue = colors.HexColor("#00E5FF")
        self.charcoal = colors.HexColor("#1C2541")
        self.gray_text = colors.HexColor("#4A5568")
        self.light_bg = colors.HexColor("#F7FAFC")
        self.border_gray = colors.HexColor("#E2E8F0")

        self.title_style = ParagraphStyle(
            "VerityTitle",
            parent=self.styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            textColor=self.navy,
            spaceAfter=6
        )

        self.subtitle_style = ParagraphStyle(
            "VeritySubtitle",
            parent=self.styles["Normal"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=self.gray_text,
            spaceAfter=15
        )

        self.h2_style = ParagraphStyle(
            "VerityH2",
            parent=self.styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=17,
            textColor=self.navy,
            spaceBefore=12,
            spaceAfter=6
        )

        self.body_style = ParagraphStyle(
            "VerityBody",
            parent=self.styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=self.charcoal
        )

        self.disclaimer_style = ParagraphStyle(
            "VerityDisclaimer",
            parent=self.styles["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=8,
            leading=11,
            textColor=self.gray_text
        )

    def generate_forensic_report(self, result_dict: Dict[str, Any], filename: str) -> bytes:
        """Generate official PDF forensic report for image or video analysis."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )
        elements = []

        report_id = f"VRT-RPT-{uuid.uuid4().hex[:8].upper()}"
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        # Header Table
        header_data = [
            [
                Paragraph("<b>VERITY</b> DIGITAL FORENSICS", self.title_style),
                Paragraph(f"<b>REPORT ID:</b> {report_id}<br/><b>DATE:</b> {ts}", self.body_style)
            ]
        ]
        t_header = Table(header_data, colWidths=[4.0 * inch, 3.5 * inch])
        t_header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ]))
        elements.append(t_header)
        elements.append(HRFlowable(width="100%", thickness=1.5, color=self.navy, spaceBefore=6, spaceAfter=12))

        # Overview Table
        verdict = result_dict.get("verdict") or result_dict.get("overall_verdict", "Inconclusive")
        ai_prob = result_dict.get("ai_probability")
        if ai_prob is None:
            ai_prob = result_dict.get("average_ai_confidence", 0.0)
        confidence = result_dict.get("confidence_score")
        if confidence is None:
            confidence = max(float(ai_prob), 1.0 - float(ai_prob))
        sha256 = result_dict.get("exact_sha256", "N/A")

        model_label = result_dict.get("ml_model_used") or result_dict.get("model_name", "VERITY Forensic Engine")
        summary_data = [
            ["Target File / Source", Paragraph(xml_escape(str(filename)), self.body_style)],
            ["Overall Verdict", Paragraph(f"<b>{xml_escape(str(verdict))}</b>", self.body_style)],
            ["Estimated AI Likelihood", f"{float(ai_prob) * 100:.1f}% AI / {(1.0 - float(ai_prob)) * 100:.1f}% Human"],
            ["Verdict Confidence", f"{float(confidence) * 100:.1f}%"],
            ["SHA-256 Digest", Paragraph(xml_escape(str(sha256)), self.body_style)],
            ["Model Pipeline", Paragraph(xml_escape(str(model_label)), self.body_style)],
        ]
        t_summary = Table(summary_data, colWidths=[2.2 * inch, 5.3 * inch])
        t_summary.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), self.light_bg),
            ("TEXTCOLOR", (0, 0), (-1, -1), self.charcoal),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, self.border_gray),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(Paragraph("Executive Findings", self.h2_style))
        elements.append(t_summary)
        elements.append(Spacer(1, 12))

        # Forensic Details
        elements.append(Paragraph("Forensic Signal Analysis", self.h2_style))
        details_data = [
            ["Metric", "Value", "Interpretation"]
        ]

        if result_dict.get("ml_ai_probability") is not None:
            ml_p = float(result_dict["ml_ai_probability"])
            details_data.append([
                "Neural AI Classifier",
                f"{ml_p * 100:.1f}% AI likelihood",
                Paragraph(xml_escape(str(result_dict.get("ml_model_used") or "Pretrained Transformer")), self.body_style),
            ])
        if "ela_analysis" in result_dict:
            ela = result_dict["ela_analysis"]
            details_data.append([
                "Error Level Analysis (ELA)",
                f"Mean: {ela.get('mean_difference', 0):.2f}",
                "Potential local tampering" if ela.get("potential_tampering_detected") else "Uniform compression levels"
            ])
        if "frequency_analysis" in result_dict:
            freq = result_dict["frequency_analysis"]
            details_data.append([
                "Frequency Energy Ratio",
                f"{freq.get('spectral_energy_ratio', 0):.3f}",
                "High-frequency roll-off" if freq.get("high_frequency_drop") else "Normal photographic spectrum"
            ])
            details_data.append([
                "Grid / Checkerboard Score",
                f"{freq.get('checkerboard_grid_artifact_score', 0):.2f}",
                "Generative upsampling artifacts" if freq.get("checkerboard_grid_artifact_score", 0) > 2.5 else "Clean spectral grid"
            ])
        if "metadata_analysis" in result_dict:
            meta = result_dict["metadata_analysis"]
            details_data.append([
                "EXIF Camera Info",
                f"{meta.get('camera_make') or 'None'} {meta.get('camera_model') or ''}".strip() or "None",
                "EXIF intact" if meta.get("exif_present") else "EXIF stripped / absent"
            ])
        if "duration_seconds" in result_dict:
            details_data.append([
                "Video Duration & Resolution",
                f"{result_dict.get('duration_seconds', 0)}s • {result_dict.get('resolution', 'N/A')}",
                f"Estimated frames: {result_dict.get('total_frames_estimated', 0)}"
            ])
            details_data.append([
                "Keyframes Sampled",
                f"{result_dict.get('frames_sampled_count', 0)} frames",
                f"Interval: {result_dict.get('sampling_interval_seconds', 1.0)}s"
            ])
            details_data.append([
                "Temporal Consistency",
                f"{float(result_dict.get('temporal_consistency_score', 1.0)) * 100:.1f}%",
                "Inter-frame perceptual hash continuity"
            ])
            susp = result_dict.get("suspicious_timestamps", [])
            details_data.append([
                "Flagged Timestamps",
                f"{len(susp)} timestamp(s)",
                ", ".join(f"{t}s" for t in susp[:8]) if susp else "None flagged in sampled frames"
            ])
        if "word_count" in result_dict:
            details_data.append([
                "Text Volume",
                f"{result_dict.get('word_count', 0)} words / {result_dict.get('sentence_count', 0)} sentences",
                "Extracted text corpus analyzed"
            ])
            details_data.append([
                "Burstiness & Lexical Richness",
                f"Burstiness: {result_dict.get('burstiness_score', 0):.2f} | TTR: {result_dict.get('lexical_diversity', 0):.2f}",
                "Low burstiness indicates uniform LLM sentence cadence"
            ])
            hits = result_dict.get("llm_pattern_hits", [])
            details_data.append([
                "LLM Discourse Markers",
                f"{len(hits)} matched phrase(s)",
                Paragraph(xml_escape(", ".join(hits[:5]) if hits else "None detected"), self.body_style)
            ])

        t_details = Table(details_data, colWidths=[2.2 * inch, 2.0 * inch, 3.3 * inch])
        t_details.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), self.navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.5, self.border_gray),
            ("PADDING", (0, 0), (-1, -1), 4),
        ]))
        elements.append(t_details)
        elements.append(Spacer(1, 12))

        key_findings = result_dict.get("key_findings") or []
        gen_markers = result_dict.get("generator_markers_found") or []
        if gen_markers or key_findings:
            elements.append(Paragraph("Key Findings & Signal Rationale", self.h2_style))
            for marker in gen_markers:
                elements.append(Paragraph(f"• <b>AI Signature:</b> {xml_escape(str(marker))}", self.body_style))
                elements.append(Spacer(1, 3))
            for finding in key_findings:
                elements.append(Paragraph(f"• {xml_escape(str(finding))}", self.body_style))
                elements.append(Spacer(1, 3))
            elements.append(Spacer(1, 9))

        # Limitations & Legal Disclaimer
        elements.append(Paragraph("Limitations & Methodology", self.h2_style))
        limits = result_dict.get("limitations", [
            "Forensics provides probabilistic evaluations; it is not absolute proof.",
            "Re-compression and filters can disguise or create artificial signals."
        ])
        for lim in limits:
            elements.append(Paragraph(f"• {xml_escape(str(lim))}", self.body_style))
            elements.append(Spacer(1, 3))

        elements.append(Spacer(1, 12))
        disclaimer_text = (
            "LEGAL DISCLAIMER: VERITY forensic reports are generated using algorithmic, statistical, "
            "and signal processing techniques. Technical observations do NOT constitute legal proof of "
            "authorship, authenticity, copyright infringement, or origin. Decisions should not rely solely on automated results."
        )
        elements.append(Paragraph(disclaimer_text, self.disclaimer_style))

        doc.build(elements)
        buffer.seek(0)
        return buffer.read()


report_generator = ReportGenerator()

