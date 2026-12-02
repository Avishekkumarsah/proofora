import io
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional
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
        confidence = result_dict.get("confidence_score") or result_dict.get("average_ai_confidence", 0.0)
        sha256 = result_dict.get("exact_sha256", "N/A")

        summary_data = [
            ["Target File", filename],
            ["Overall Assessment", verdict],
            ["Confidence Score", f"{float(confidence) * 100:.1f}%"],
            ["SHA-256 Digest", sha256],
            ["Model Pipeline", result_dict.get("model_name", "VERITY Forensic Engine v1")]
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

        # Limitations & Legal Disclaimer
        elements.append(Paragraph("Limitations & Methodology", self.h2_style))
        limits = result_dict.get("limitations", [
            "Forensics provides probabilistic evaluations; it is not absolute proof.",
            "Re-compression and filters can disguise or create artificial signals."
        ])
        for lim in limits:
            elements.append(Paragraph(f"• {lim}", self.body_style))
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

    def generate_registration_receipt_pdf(self, receipt_dict: Dict[str, Any]) -> bytes:
        """Generate cryptographic registration certificate & receipt PDF."""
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

        report_id = f"VRT-CRT-{uuid.uuid4().hex[:8].upper()}"
        ts = receipt_dict.get("registration_date")
        if isinstance(ts, datetime):
            ts = ts.strftime("%Y-%m-%d %H:%M:%S UTC")
        elif not ts:
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

        header_data = [
            [
                Paragraph("<b>VERITY</b> PROVENANCE CERTIFICATE", self.title_style),
                Paragraph(f"<b>CERTIFICATE:</b> {report_id}<br/><b>TIMESTAMP:</b> {ts}", self.body_style)
            ]
        ]
        t_header = Table(header_data, colWidths=[4.2 * inch, 3.3 * inch])
        t_header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "RIGHT"),
        ]))
        elements.append(t_header)
        elements.append(HRFlowable(width="100%", thickness=1.5, color=self.navy, spaceBefore=6, spaceAfter=12))

        cert_data = [
            ["Asset Identifier", receipt_dict.get("asset_uuid", "")],
            ["Filename", receipt_dict.get("filename", "")],
            ["SHA-256 Digest", receipt_dict.get("sha256", "")],
            ["Registering Account", receipt_dict.get("registering_account", "")],
            ["Claim Classification", receipt_dict.get("claim_type", "original_creator")],
            ["Authorship Claim", receipt_dict.get("claim_statement", "")],
            ["Signature Scheme", "Ed25519 Asymmetric Digital Signature"],
            ["Signature Status", "VALID & VERIFIED" if receipt_dict.get("signature_verification_status") else "UNVERIFIED"],
            ["Ed25519 Public Key", receipt_dict.get("public_key", "")[:44] + "..."],
            ["Blockchain Status", receipt_dict.get("blockchain_status", "pending_anchoring")],
            ["Transaction Ref", receipt_dict.get("transaction_reference") or "Available upon on-chain anchoring"]
        ]
        t_cert = Table(cert_data, colWidths=[2.2 * inch, 5.3 * inch])
        t_cert.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), self.light_bg),
            ("TEXTCOLOR", (0, 0), (-1, -1), self.charcoal),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.5, self.border_gray),
            ("PADDING", (0, 0), (-1, -1), 5),
        ]))
        elements.append(Paragraph("Registration & Cryptographic Provenance Record", self.h2_style))
        elements.append(t_cert)
        elements.append(Spacer(1, 15))

        elements.append(Paragraph("Cryptographic Signature Payload", self.h2_style))
        sig_str = receipt_dict.get("ed25519_signature", "")
        elements.append(Paragraph(f"<b>Signature:</b> <font face='Courier' size=7>{sig_str}</font>", self.body_style))
        elements.append(Spacer(1, 15))

        disclaimer_text = (
            "NOTICE & LEGAL LIMITATIONS: This document constitutes a timestamped cryptographic registration "
            "statement recorded within the VERITY platform. Registration records the submitter's statement of "
            "claim and file fingerprint at a specific timestamp. VERITY does NOT independently adjudicate, "
            "guarantee, or confer legal copyright or proprietary intellectual property ownership."
        )
        elements.append(Paragraph(disclaimer_text, self.disclaimer_style))

        doc.build(elements)
        buffer.seek(0)
        return buffer.read()


report_generator = ReportGenerator()

