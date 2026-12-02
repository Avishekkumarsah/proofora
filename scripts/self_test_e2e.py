"""
VERITY Autonomous Comprehensive End-to-End Self-Test Suite
Directly validates all 10 platform modules and end-to-end user journeys:
1. System Health & Database Diagnostics
2. Authentication (User Login & JWT Verification)
3. Asset Registration & Ed25519 Cryptographic Receipt (Module B)
4. Version Chaining & Provenance History (Module B)
5. AI Media Forensics (FFT, ELA, EXIF, Calibrated Verdicts) (Module A)
6. Forensic PDF Report Generation (Module A)
7. Invisible DCT Watermarking & Extraction (Module C)
8. Content Matching: Exact SHA-256 & Perceptual pHash (Module D)
9. Document Reuse: PDF n-gram Shingling & Jaccard Matching (Module D)
10. Blockchain Provenance Anchoring & Tamper-Detection (Module F)
11. Public 360-Degree Content Verification (Module G)
12. Analytical Dashboard & Audit Metrics (Module I)
"""

import sys
import os
import io
import time
import uuid
import hashlib
from datetime import datetime, timezone
import numpy as np
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas

# Add backend directory to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from app.core.database import SessionLocal, init_db
from app.core.security import verify_password, create_access_token, decode_access_token
from app.models.user import User
from app.models.asset import Asset, AssetVersion
from app.models.watermark import Watermark
from app.models.blockchain import BlockchainRecord
from app.services.auth_service import authenticate_user, register_user
from app.schemas.user import UserRegister
from app.services.asset_service import register_new_asset, create_asset_version
from app.forensics.image_analyzer import image_analyzer
from app.reports.generator import report_generator
from app.watermarking.engine import watermark_engine
from app.services.matching_service import matching_service
from app.blockchain.service import blockchain_service
from app.services.monitoring_service import monitoring_service
from app.api.v1.dashboard import get_dashboard_statistics
from app.api.v1.verify import get_public_verification_by_uuid

# ANSI color codes
GREEN = "\033[92m"
RED = "\033[91m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
RESET = "\033[0m"
BOLD = "\033[1m"


def create_test_image(width=300, height=300, color=(50, 100, 200)) -> bytes:
    img = Image.new("RGB", (width, height), color=color)
    draw = ImageDraw.Draw(img)
    for i in range(10, width, 25):
        draw.line([(i, 0), (i, height)], fill=(70, 120, 220), width=2)
    for j in range(10, height, 25):
        draw.line([(0, j), (width, j)], fill=(70, 120, 220), width=2)
    draw.rectangle([50, 50, 250, 250], outline=(255, 255, 255), width=3)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def create_modified_image(base_png_bytes: bytes) -> bytes:
    img = Image.open(io.BytesIO(base_png_bytes))
    img = img.point(lambda p: int(p * 0.95))
    draw = ImageDraw.Draw(img)
    draw.ellipse([80, 80, 140, 140], outline=(255, 215, 0), width=4)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def create_sample_pdf(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.drawString(100, 700, text)
    c.save()
    return buf.getvalue()


def run_full_self_test():
    print(f"\n{BOLD}{CYAN}======================================================================{RESET}")
    print(f"{BOLD}{CYAN}      VERITY COMPREHENSIVE END-TO-END SYSTEM SELF-TEST               {RESET}")
    print(f"{BOLD}{CYAN}======================================================================{RESET}\n")

    init_db()
    db = SessionLocal()
    results = []

    try:
        # -------------------------------------------------------------
        # STEP 1: System Health & Database Diagnostics
        # -------------------------------------------------------------
        t0 = time.time()
        user_count = db.query(User).count()
        dt = (time.time() - t0) * 1000
        assert user_count > 0, "No seeded users found in database"
        results.append(("1. System Health & DB Connectivity", "SUCCESS", f"Connected to DB, {user_count} accounts found", dt))
        print(f"[{GREEN}PASS{RESET}] 1. System Health & DB Connectivity ({dt:.1f}ms) -> {user_count} accounts found")

        # -------------------------------------------------------------
        # STEP 2: Authentication & JWT Verification
        # -------------------------------------------------------------
        t0 = time.time()
        auth_user = authenticate_user(db, "creator@verity.org", "VerityCreatorPass2026!")
        assert auth_user is not None, "Authentication failed for creator"
        token = create_access_token(subject=auth_user.id, role=auth_user.role)
        decoded = decode_access_token(token)
        assert decoded["sub"] == auth_user.id
        assert decoded["role"] == auth_user.role
        dt = (time.time() - t0) * 1000
        results.append(("2. Creator Authentication & JWT", "SUCCESS", f"User: {auth_user.email}, Role: {auth_user.role}, Token valid", dt))
        print(f"[{GREEN}PASS{RESET}] 2. Creator Authentication & JWT ({dt:.1f}ms) -> Logged in as: {auth_user.email}")

        # -------------------------------------------------------------
        # STEP 3: Asset Registration with Ed25519 Receipt (Module B)
        # -------------------------------------------------------------
        t0 = time.time()
        orig_img_bytes = create_test_image(width=300, height=300, color=(40, 90, 180))
        expected_sha256 = hashlib.sha256(orig_img_bytes).hexdigest()

        asset, receipt = register_new_asset(
            db=db,
            user=auth_user,
            filename="masterpiece_v1.png",
            file_bytes=orig_img_bytes,
            claim_type="original_creator",
            claim_statement="Authentic autonomous creation registered under VERITY terms."
        )
        dt = (time.time() - t0) * 1000
        asset_id = asset.id
        asset_uuid = asset.asset_uuid

        assert asset.original_sha256 == expected_sha256
        assert receipt.signature_verification_status is True
        assert len(receipt.ed25519_signature) > 30
        assert receipt.registering_account == auth_user.email
        results.append(("3. Asset Registration & Ed25519 Receipt", "SUCCESS", f"UUID: {asset_uuid}, SHA256: {expected_sha256[:12]}...", dt))
        print(f"[{GREEN}PASS{RESET}] 3. Asset Registration ({dt:.1f}ms) -> UUID: {asset_uuid}, Signature verified: True")

        # -------------------------------------------------------------
        # STEP 4: Version Chaining & History Linkage (Module B)
        # -------------------------------------------------------------
        t0 = time.time()
        v2_bytes = create_modified_image(orig_img_bytes)
        v2_sha256 = hashlib.sha256(v2_bytes).hexdigest()

        v2_version, v2_receipt = create_asset_version(
            db=db,
            user=auth_user,
            asset_id=asset_id,
            filename="masterpiece_v2.png",
            file_bytes=v2_bytes,
            change_summary="Added security overlay and high-contrast color adjustments."
        )
        dt = (time.time() - t0) * 1000
        assert v2_version.version_number == 2
        assert v2_version.sha256 == v2_sha256
        assert v2_receipt.signature_verification_status is True
        results.append(("4. Version Chaining & History Linkage", "SUCCESS", f"Version: v{v2_version.version_number}, SHA256: {v2_sha256[:12]}...", dt))
        print(f"[{GREEN}PASS{RESET}] 4. Version Chaining ({dt:.1f}ms) -> v{v2_version.version_number} linked to parent asset")

        # -------------------------------------------------------------
        # STEP 5: AI Media Forensics & ELA / FFT Analysis (Module A)
        # -------------------------------------------------------------
        t0 = time.time()
        forensic_res = image_analyzer.analyze(orig_img_bytes, "suspect_artwork.png")
        dt = (time.time() - t0) * 1000

        assert forensic_res.verdict in [
            "Likely AI-generated",
            "Possible manipulation",
            "No strong indicators detected",
            "Inconclusive"
        ]
        assert forensic_res.frequency_analysis.spectral_energy_ratio is not None
        assert forensic_res.ela_analysis.ela_computed is True
        assert forensic_res.metadata_analysis is not None
        results.append(("5. AI Media Forensics Pipeline", "SUCCESS", f"Verdict: {forensic_res.verdict}, Conf: {forensic_res.confidence_score:.2f}", dt))
        print(f"[{GREEN}PASS{RESET}] 5. AI Forensics Analysis ({dt:.1f}ms) -> Verdict: '{forensic_res.verdict}', Spectral Energy: {forensic_res.frequency_analysis.spectral_energy_ratio:.2f}")

        # -------------------------------------------------------------
        # STEP 6: PDF Forensic Report Download (Module A)
        # -------------------------------------------------------------
        t0 = time.time()
        pdf_bytes = report_generator.generate_forensic_report(forensic_res.model_dump(), "suspect_artwork.png")
        dt = (time.time() - t0) * 1000
        assert pdf_bytes.startswith(b"%PDF-")
        assert len(pdf_bytes) > 1000
        results.append(("6. Forensic PDF Report Generation", "SUCCESS", f"Generated PDF size: {len(pdf_bytes)} bytes", dt))
        print(f"[{GREEN}PASS{RESET}] 6. PDF Report Generation ({dt:.1f}ms) -> Generated {len(pdf_bytes)} bytes valid PDF")

        # -------------------------------------------------------------
        # STEP 7: Invisible DCT Watermarking & Extraction (Module C)
        # -------------------------------------------------------------
        t0 = time.time()
        target_img = Image.open(io.BytesIO(orig_img_bytes))
        wm_code = f"VERITY-WM-{uuid.uuid4().hex[:6].upper()}"
        watermarked_img = watermark_engine.embed_dct_watermark(target_img, wm_code, alpha=32.0)

        buf = io.BytesIO()
        watermarked_img.save(buf, "PNG")
        watermarked_bytes = buf.getvalue()

        # Re-open and extract
        reloaded_img = Image.open(io.BytesIO(watermarked_bytes))
        extracted_code = watermark_engine.extract_dct_watermark(reloaded_img)
        dt_wm = (time.time() - t0) * 1000
        assert extracted_code == wm_code, f"Extracted '{extracted_code}' != '{wm_code}'"
        results.append(("7. Watermark Embedding & Recovery", "SUCCESS", f"Recovered: {extracted_code}", dt_wm))
        print(f"[{GREEN}PASS{RESET}] 7. Invisible Watermarking ({dt_wm:.1f}ms) -> Embedded & successfully recovered: {extracted_code}")

        # -------------------------------------------------------------
        # STEP 8: Exact & Perceptual Matching (Module D)
        # -------------------------------------------------------------
        t0 = time.time()
        # 8a: Exact match query
        exact_res = matching_service.check_file_reuse(db, orig_img_bytes, "exact_query.png", "image/png", threshold=0.70)
        assert exact_res.is_exact_match is True
        assert any(m.matching_asset_id == asset_id for m in exact_res.matches)

        # 8b: Perceptual match query
        mod_res = matching_service.check_file_reuse(db, v2_bytes, "modified_query.png", "image/png", threshold=0.70)
        dt = (time.time() - t0) * 1000
        assert mod_res.total_candidates_found >= 1
        top_match = mod_res.matches[0]
        results.append(("8. Content Matching & Reuse Engine", "SUCCESS", f"Candidates: {mod_res.total_candidates_found}, Top: {top_match.similarity_score*100:.1f}%", dt))
        print(f"[{GREEN}PASS{RESET}] 8. Match & Reuse Engine ({dt:.1f}ms) -> Found {mod_res.total_candidates_found} matches (Top: {top_match.similarity_score*100:.1f}%)")

        # -------------------------------------------------------------
        # STEP 9: Document Reuse via N-Gram Token Shingling (Module D)
        # -------------------------------------------------------------
        t0 = time.time()
        sample_doc_text = (
            "VERITY content provenance architecture integrates cryptographic hashing and digital signatures. "
            "Original authorship statements are registered and committed on-chain."
        )
        doc1_bytes = create_sample_pdf(sample_doc_text)
        doc_asset, _ = register_new_asset(db, auth_user, "whitepaper_v1.pdf", doc1_bytes)

        # Revised document with overlapping passages
        doc2_bytes = create_sample_pdf(sample_doc_text + " Supplementary notes on decentralized storage.")
        doc_match_res = matching_service.check_file_reuse(db, doc2_bytes, "whitepaper_v2.pdf", "application/pdf", threshold=0.60)
        dt = (time.time() - t0) * 1000
        assert doc_match_res.total_candidates_found >= 1
        doc_top = doc_match_res.matches[0]
        assert doc_top.similarity_score >= 0.60
        results.append(("9. Document N-Gram Shingling Reuse", "SUCCESS", f"Similarity: {doc_top.similarity_score*100:.1f}%, Passages identified", dt))
        print(f"[{GREEN}PASS{RESET}] 9. Document N-Gram Matching ({dt:.1f}ms) -> Match detected with {doc_top.similarity_score*100:.1f}% similarity")

        # -------------------------------------------------------------
        # STEP 10: Blockchain Provenance Anchoring & Verification (Module F)
        # -------------------------------------------------------------
        t0 = time.time()
        bc_record = blockchain_service.anchor_version(db, asset_id, v2_version.id)
        tx_hash = bc_record.transaction_hash
        assert tx_hash.startswith("0x")
        assert bc_record.confirmation_status == "anchored"

        # Independent on-chain verification
        verify_bc = blockchain_service.verify_commitment_independently(db, bc_record.commitment)
        assert verify_bc.verified is True
        assert verify_bc.commitment_on_chain == bc_record.commitment

        # Tampered commitment verification must fail
        tampered_commitment = "0x" + "a" * 64
        tampered_bc = blockchain_service.verify_commitment_independently(db, tampered_commitment)
        assert tampered_bc.verified is False

        dt = (time.time() - t0) * 1000
        results.append(("10. Blockchain Anchoring & On-Chain Proof", "SUCCESS", f"Tx: {tx_hash[:16]}..., Block #{verify_bc.block_number}, Tamper Rejected", dt))
        print(f"[{GREEN}PASS{RESET}] 10. Blockchain Anchoring ({dt:.1f}ms) -> Confirmed on-chain in Block #{verify_bc.block_number}")

        # -------------------------------------------------------------
        # STEP 11: Public 360-Degree Verification (Module G)
        # -------------------------------------------------------------
        t0 = time.time()
        pub_record = get_public_verification_by_uuid(asset_uuid=asset_uuid, db=db)
        assert pub_record["asset_uuid"] == asset_uuid
        assert pub_record["blockchain_record"]["tx_hash"] == tx_hash
        assert "disclaimer" in pub_record
        assert len(pub_record["claims"]) >= 1

        dt = (time.time() - t0) * 1000
        results.append(("11. Public 360-Degree Verification", "SUCCESS", f"UUID: {asset_uuid[:12]}..., Blockchain linked, Disclaimer included", dt))
        print(f"[{GREEN}PASS{RESET}] 11. Public Verification ({dt:.1f}ms) -> UUID and blockchain commitments verified publicly")

        # -------------------------------------------------------------
        # STEP 12: Analytical Dashboard & Audit Metrics (Module I)
        # -------------------------------------------------------------
        t0 = time.time()
        stats = get_dashboard_statistics(current_user=auth_user, db=db)
        dt = (time.time() - t0) * 1000
        overview = stats["overview"]
        assert overview["total_registered_assets"] >= 1
        assert overview["blockchain_anchored_commitments"] >= 1
        assert len(stats["recent_activities"]) > 0
        results.append(("12. Analytical Dashboard & Audit Metrics", "SUCCESS", f"Assets: {overview['total_registered_assets']}, Anchored: {overview['blockchain_anchored_commitments']}", dt))
        print(f"[{GREEN}PASS{RESET}] 12. Dashboard Analytics ({dt:.1f}ms) -> {overview['total_registered_assets']} assets, {overview['blockchain_anchored_commitments']} blockchain records")

    finally:
        db.close()

    print(f"\n{BOLD}{CYAN}======================================================================{RESET}")
    print(f"{BOLD}{CYAN}                      SELF-TEST RESULTS SUMMARY                       {RESET}")
    print(f"{BOLD}{CYAN}======================================================================{RESET}")
    print(f"{BOLD}{'TEST CASE':<44} | {'STATUS':<9} | {'LATENCY':<8} | {'DETAILS'}{RESET}")
    print("-" * 90)
    for name, status_str, detail, latency in results:
        color = GREEN if status_str == "SUCCESS" else RED
        print(f"{name:<44} | {color}{status_str:<9}{RESET} | {latency:>6.1f}ms | {detail}")
    print(f"{BOLD}{CYAN}======================================================================{RESET}")
    print(f"{BOLD}{GREEN}ALL 12 END-TO-END WORKFLOWS PASSED WITH 100% SUCCESS.{RESET}\n")


if __name__ == "__main__":
    run_full_self_test()
