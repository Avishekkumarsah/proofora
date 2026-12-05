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
from reportlab.graphics.shapes import Drawing, String
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.charts.legends import Legend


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
        sha256 = result_dict.get("exact_sha256") or "N/A"
        ai_pct = round(min(100.0, max(0.0, float(ai_prob) * 100.0)), 1)
        human_pct = round(max(0.0, 100.0 - ai_pct), 1)

        v_low = str(verdict).lower()
        if "ai-generated" in v_low:
            banner_bg = colors.HexColor("#FEE2E2")
            banner_border = colors.HexColor("#EF4444")
            banner_fg = colors.HexColor("#991B1B")
            primary_slice_color = colors.HexColor("#E11D48")
        elif "inconclusive" in v_low or "manipulated" in v_low or "mixed" in v_low:
            banner_bg = colors.HexColor("#FEF3C7")
            banner_border = colors.HexColor("#F59E0B")
            banner_fg = colors.HexColor("#92400E")
            primary_slice_color = colors.HexColor("#D97706")
        else:
            banner_bg = colors.HexColor("#DCFCE7")
            banner_border = colors.HexColor("#10B981")
            banner_fg = colors.HexColor("#065F46")
            primary_slice_color = colors.HexColor("#E11D48")

        verdict_banner = Table(
            [[
                Paragraph(
                    f"<b>VERDICT: {xml_escape(str(verdict).upper())}</b> &nbsp;•&nbsp; {ai_pct:.1f}% AI / {human_pct:.1f}% Human",
                    ParagraphStyle("BannerText", parent=self.body_style, fontSize=10, textColor=banner_fg),
                )
            ]],
            colWidths=[7.5 * inch],
        )
        verdict_banner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), banner_bg),
            ("BOX", (0, 0), (-1, -1), 1.0, banner_border),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        elements.append(verdict_banner)
        elements.append(Spacer(1, 10))

        model_label = result_dict.get("ml_model_used") or result_dict.get("model_name", "VERITY Forensic Engine")
        summary_data = [
            ["Target File", Paragraph(xml_escape(str(filename)), self.body_style)],
            ["Verdict", Paragraph(f"<b>{xml_escape(str(verdict))}</b>", self.body_style)],
            ["Likelihood Split", f"{ai_pct:.1f}% AI / {human_pct:.1f}% Human"],
            ["Confidence", f"{float(confidence) * 100:.1f}%"],
            ["SHA-256", Paragraph(xml_escape(str(sha256)), self.body_style)],
            ["Model Pipeline", Paragraph(xml_escape(str(model_label)), self.body_style)],
        ]
        t_summary = Table(summary_data, colWidths=[1.35 * inch, 3.3 * inch])
        t_summary.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), self.light_bg),
            ("TEXTCOLOR", (0, 0), (-1, -1), self.charcoal),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.5, self.border_gray),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))

        pie_drawing = self._build_likelihood_pie_drawing(
            primary_pct=ai_pct,
            secondary_pct=human_pct,
            primary_label=f"AI ({ai_pct:.1f}%)",
            secondary_label=f"Human ({human_pct:.1f}%)",
            primary_color=primary_slice_color,
            secondary_color=colors.HexColor("#10B981"),
            title="Probability Split (%)",
        )
        top_split = Table([[t_summary, pie_drawing]], colWidths=[4.75 * inch, 2.75 * inch])
        top_split.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        elements.append(Paragraph("Executive Findings & Percentage Breakdown", self.h2_style))
        elements.append(top_split)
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

    def _build_likelihood_pie_drawing(
        self,
        primary_pct: float,
        secondary_pct: float,
        primary_label: str,
        secondary_label: str,
        primary_color,
        secondary_color,
        title: str = "Likelihood Split (%)",
    ) -> Drawing:
        """Create a crisp ReportLab vector Pie Chart showing percentage split."""
        d = Drawing(195, 145)
        d.add(String(10, 132, title, fontName="Helvetica-Bold", fontSize=9, fillColor=self.navy))

        p_val = max(0.5, float(primary_pct))
        s_val = max(0.5, float(secondary_pct))

        pie = Pie()
        pie.x = 14
        pie.y = 32
        pie.width = 86
        pie.height = 86
        pie.data = [p_val, s_val]
        pie.labels = [f"{primary_pct:.1f}%", f"{secondary_pct:.1f}%"]
        pie.simpleLabels = True
        pie.sideLabels = False
        pie.slices.strokeWidth = 1.5
        pie.slices.strokeColor = colors.white
        pie.slices[0].fillColor = primary_color
        pie.slices[0].fontName = "Helvetica-Bold"
        pie.slices[0].fontSize = 8
        pie.slices[0].fontColor = colors.white
        pie.slices[1].fillColor = secondary_color
        pie.slices[1].fontName = "Helvetica-Bold"
        pie.slices[1].fontSize = 8
        pie.slices[1].fontColor = colors.white
        d.add(pie)

        legend = Legend()
        legend.x = 112
        legend.y = 92
        legend.dx = 8
        legend.dy = 8
        legend.fontName = "Helvetica-Bold"
        legend.fontSize = 8
        legend.boxAnchor = "nw"
        legend.columnMaximum = 2
        legend.yGap = 5
        legend.colorNamePairs = [
            (primary_color, primary_label),
            (secondary_color, secondary_label),
        ]
        d.add(legend)
        return d

    def _p(self, value: Any, bold: bool = False) -> Paragraph:
        text = xml_escape(str(value if value is not None else "N/A"))
        return Paragraph(f"<b>{text}</b>" if bold else text, self.body_style)

    def _short_hash(self, value: Any, head: int = 12, tail: int = 10) -> str:
        s = str(value or "N/A")
        return f"{s[:head]}...{s[-tail:]}" if len(s) > head + tail + 3 else s

    def _format_ts(self, value: Any) -> str:
        if value is None:
            return "N/A"
        s = str(value).replace("T", " ").split(".")[0].split("+")[0].strip()
        return f"{s} UTC" if s else "N/A"

    def _friendly_network(self, value: Any) -> str:
        net = str(value or "evm_local")
        if net in ("evm_local_simulator", "evm_local"):
            return "VERITY EVM Ledger"
        return net

    def _styled_kv_table(self, rows: list) -> Table:
        table = Table(rows, colWidths=[2.3 * inch, 5.2 * inch])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), self.light_bg),
            ("TEXTCOLOR", (0, 0), (0, -1), self.navy),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, self.border_gray),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        return table

    def generate_verification_report(self, verify_data: Dict[str, Any]) -> bytes:
        """Generate an official PDF Provenance & Copy Verification Report for Public Verify."""
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36,
        )
        elements = []

        report_id = f"VRT-VRF-{uuid.uuid4().hex[:8].upper()}"
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        header_data = [
            [
                Paragraph("<b>VERITY</b> PROVENANCE VERIFICATION", self.title_style),
                Paragraph(f"<b>REPORT ID:</b> {report_id}<br/><b>DATE:</b> {ts}", self.body_style),
            ]
        ]
        t_header = Table(header_data, colWidths=[4.2 * inch, 3.3 * inch])
        t_header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ]))
        elements.append(t_header)
        elements.append(HRFlowable(width="100%", thickness=1.5, color=self.navy, spaceBefore=6, spaceAfter=12))

        is_uuid_lookup = "asset_uuid" in verify_data and "exact_match_found" not in verify_data
        matches = verify_data.get("perceptual_matches") or []
        exact_match = bool(verify_data.get("exact_match_found"))
        sig_ok = bool(verify_data.get("signature_verified"))
        claims = verify_data.get("claims") or []
        uuid_all_valid = bool(claims) and all(c.get("signature_status") == "VALID" for c in claims)

        if is_uuid_lookup:
            outcome = "Registered Provenance Record Verified" if uuid_all_valid else "Provenance Record Found (Check Signature)"
            match_pct = 100.0 if uuid_all_valid else 0.0
            banner_bg = colors.HexColor("#DCFCE7") if uuid_all_valid else colors.HexColor("#FEF3C7")
            banner_border = colors.HexColor("#10B981") if uuid_all_valid else colors.HexColor("#F59E0B")
            banner_fg = colors.HexColor("#065F46") if uuid_all_valid else colors.HexColor("#92400E")
            pie_p_color = colors.HexColor("#10B981") if uuid_all_valid else colors.HexColor("#D97706")
            pie_s_color = colors.HexColor("#CBD5E1")
            p_lbl, s_lbl = f"Verified ({match_pct:.1f}%)", f"Unverified ({100 - match_pct:.1f}%)"
        elif exact_match and sig_ok:
            outcome = "Verified Original Work (Exact Cryptographic Match)"
            match_pct = 100.0
            banner_bg = colors.HexColor("#DCFCE7")
            banner_border = colors.HexColor("#10B981")
            banner_fg = colors.HexColor("#065F46")
            pie_p_color = colors.HexColor("#10B981")
            pie_s_color = colors.HexColor("#CBD5E1")
            p_lbl, s_lbl = "Authentic (100.0%)", "Modified (0.0%)"
        elif exact_match:
            outcome = "Exact Hash Match — Signature Verification Failed"
            match_pct = 0.0
            banner_bg = colors.HexColor("#FEE2E2")
            banner_border = colors.HexColor("#EF4444")
            banner_fg = colors.HexColor("#991B1B")
            pie_p_color = colors.HexColor("#E11D48")
            pie_s_color = colors.HexColor("#CBD5E1")
            p_lbl, s_lbl = "Failed (100.0%)", "Verified (0.0%)"
            match_pct = 100.0
        elif matches:
            outcome = "Modified / Similar Copy Found"
            match_pct = round(float(matches[0].get("similarity_score", 0.0)) * 100.0, 1)
            banner_bg = colors.HexColor("#FEF3C7")
            banner_border = colors.HexColor("#F59E0B")
            banner_fg = colors.HexColor("#92400E")
            pie_p_color = colors.HexColor("#D97706")
            pie_s_color = colors.HexColor("#94A3B8")
            p_lbl = f"Matched ({match_pct:.1f}%)"
            s_lbl = f"Modified ({max(0.0, 100.0 - match_pct):.1f}%)"
        else:
            outcome = "No Registered Record Found"
            match_pct = 0.0
            banner_bg = colors.HexColor("#F1F5F9")
            banner_border = colors.HexColor("#94A3B8")
            banner_fg = colors.HexColor("#334155")
            pie_p_color = colors.HexColor("#10B981")
            pie_s_color = colors.HexColor("#64748B")
            p_lbl, s_lbl = "Matched (0.0%)", "Unregistered (100.0%)"

        verdict_banner = Table(
            [[
                Paragraph(
                    f"<b>OUTCOME: {xml_escape(outcome.upper())}</b>",
                    ParagraphStyle("VrfBannerText", parent=self.body_style, fontSize=10, textColor=banner_fg),
                )
            ]],
            colWidths=[7.5 * inch],
        )
        verdict_banner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), banner_bg),
            ("BOX", (0, 0), (-1, -1), 1.0, banner_border),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        elements.append(verdict_banner)
        elements.append(Spacer(1, 10))

        # Clean 3-Pillar Status Strip
        bc_ok = bool((verify_data.get("blockchain_record") or {}).get("verified", False))
        id_ok = bool(is_uuid_lookup or exact_match)
        sig_pass = bool(uuid_all_valid if is_uuid_lookup else sig_ok)
        id_text = "PASS: Exact Match" if id_ok else ("SIMILAR COPY" if matches else "UNREGISTERED")
        sig_text = "PASS: Ed25519 Valid" if sig_pass else ("FAILED" if claims else "N/A")
        bc_text = f"PASS: Block #{(verify_data.get('blockchain_record') or {}).get('block_number')}" if bc_ok else "NOT ANCHORED"

        trust_strip = Table(
            [[
                Paragraph(f"<b>1. File Identity:</b> {xml_escape(id_text)}", self.body_style),
                Paragraph(f"<b>2. Digital Signature:</b> {xml_escape(sig_text)}", self.body_style),
                Paragraph(f"<b>3. Blockchain Proof:</b> {xml_escape(bc_text)}", self.body_style),
            ]],
            colWidths=[2.5 * inch, 2.5 * inch, 2.5 * inch],
        )
        trust_strip.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), self.light_bg),
            ("GRID", (0, 0), (-1, -1), 0.5, self.border_gray),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        elements.append(trust_strip)
        elements.append(Spacer(1, 10))

        # 1. Verification Summary + Pie Chart side by side
        elements.append(Paragraph("1. Verification Summary & Integrity Split", self.h2_style))
        asset_info = verify_data.get("asset") or {}
        checked_name = str(verify_data.get("filename") or verify_data.get("asset_uuid") or "Uploaded File")
        summary_rows = [
            ["Outcome", self._p(outcome, bold=True)],
            ["Target File", self._p(checked_name)],
        ]
        if is_uuid_lookup:
            summary_rows.extend([
                ["Receipt ID", self._p(f"{verify_data.get('asset_uuid')} ({verify_data.get('version_count', 1)} version)", bold=True)],
                ["File SHA-256", self._p(self._short_hash(verify_data.get("original_sha256")))],
            ])
        else:
            summary_rows.append(["File SHA-256", self._p(self._short_hash(verify_data.get("sha256")))])
            if exact_match and asset_info:
                ver_info = verify_data.get("version") or {}
                summary_rows.append([
                    "Receipt ID",
                    self._p(f"{asset_info.get('asset_uuid')} (v{ver_info.get('version_number', 1)})", bold=True),
                ])
                reg_name = str(asset_info.get("filename") or "")
                if reg_name and reg_name != checked_name:
                    summary_rows.append(["Registered As", self._p(reg_name)])

        t_summary = Table(summary_rows, colWidths=[1.35 * inch, 3.3 * inch])
        t_summary.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), self.light_bg),
            ("TEXTCOLOR", (0, 0), (0, -1), self.navy),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.5, self.border_gray),
            ("PADDING", (0, 0), (-1, -1), 5),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        pie_drawing = self._build_likelihood_pie_drawing(
            primary_pct=match_pct,
            secondary_pct=round(max(0.0, 100.0 - match_pct), 1),
            primary_label=p_lbl,
            secondary_label=s_lbl,
            primary_color=pie_p_color,
            secondary_color=pie_s_color,
            title="Verification Match (%)",
        )
        top_split = Table([[t_summary, pie_drawing]], colWidths=[4.75 * inch, 2.75 * inch])
        top_split.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 0),
            ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ]))
        elements.append(top_split)
        elements.append(Spacer(1, 12))

        # 2. Authorship Claims & Signatures (exact match or UUID lookup)
        claims = verify_data.get("claims") or []
        if claims:
            elements.append(Paragraph("2. Digital Authorship Proof (Ed25519)", self.h2_style))
            claim_rows = []
            for idx, c in enumerate(claims, start=1):
                prefix = f"#{idx} " if len(claims) > 1 else ""
                status_label = c.get("signature_status") or ("VALID" if c.get("signature_valid") else "INVALID")
                claim_rows.extend([
                    [f"{prefix}Author Role", self._p(str(c.get("claim_type", "original_creator")).replace("_", " ").title())],
                    [f"{prefix}Signature", self._p(f"Ed25519: {status_label}", bold=True)],
                    [f"{prefix}Statement", self._p(c.get("statement", ""))],
                    [f"{prefix}Registered At", self._p(self._format_ts(c.get("timestamp")))],
                ])
            elements.append(self._styled_kv_table(claim_rows))
            elements.append(Spacer(1, 12))

        # 3. Matched Registered Works (for modified/edited/paraphrased copies)
        if matches:
            elements.append(Paragraph("2. Matching Registered Work(s)", self.h2_style))
            match_table_data = [["Registered Asset", "Similarity", "Match Method", "Registered Date"]]
            for m in matches:
                match_table_data.append([
                    self._p(f"{m.get('matching_filename')} ({m.get('matching_asset_uuid')} v{m.get('matching_version_number', 1)})"),
                    self._p(f"{float(m.get('similarity_score', 0)) * 100:.1f}%", bold=True),
                    self._p(m.get("matching_technique", "Similarity Check")),
                    self._p(self._format_ts(m.get("registered_at"))),
                ])
            t_matches = Table(match_table_data, colWidths=[2.6 * inch, 0.9 * inch, 2.5 * inch, 1.5 * inch])
            t_matches.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), self.navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.5, self.border_gray),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            elements.append(t_matches)
            elements.append(Spacer(1, 12))

        # 4. Blockchain Anchoring Proof
        bc = verify_data.get("blockchain_record")
        if bc:
            elements.append(Paragraph("3. Blockchain Anchoring Proof", self.h2_style))
            bc_rows = [
                ["On-Chain Status", self._p("Confirmed & Consistent" if bc.get("verified", True) else "Verification Mismatch", bold=True)],
                ["Ledger Network", self._p(self._friendly_network(bc.get("network")))],
                ["Block Height", self._p(f"#{bc.get('block_number')}" if bc.get("block_number") is not None else "Pending")],
                ["Commitment", self._p(self._short_hash(bc.get("commitment")))],
                ["Transaction", self._p(self._short_hash(bc.get("tx_hash")))],
            ]
            if bc.get("merkle_root"):
                bc_rows.append(["Merkle Root", self._p(self._short_hash(bc.get("merkle_root")))])
            elements.append(self._styled_kv_table(bc_rows))
            elements.append(Spacer(1, 12))

        # 5. Notice & Methodology Limits
        elements.append(Paragraph("Methodology & Legal Limits", self.h2_style))
        notes = [
            verify_data.get("disclaimer", "Cryptographic checks verify hash and signature presence, not legal copyright."),
            "Perceptual and semantic similarity scores indicate probable reuse and require human review before any formal claim.",
        ]
        for note in notes:
            elements.append(Paragraph(f"• {xml_escape(str(note))}", self.body_style))
            elements.append(Spacer(1, 3))

        doc.build(elements)
        buffer.seek(0)
        return buffer.read()


report_generator = ReportGenerator()

