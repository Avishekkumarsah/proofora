"""
VERITY Autonomous Comprehensive System Test Suite
Executes end-to-end tests across all core platform modules:
1. Database & System Health Diagnostics
2. Auth & Session Management (Register, Login, Me, Token Decode)
3. Asset Registration & Asymmetric Ed25519 Cryptographic Signatures
4. Version Lineage & Revision Chaining
5. AI Media Forensics (Spectral FFT, ELA, EXIF Inspection, Calibrated Verdict)
6. Verifiable PDF Reports (Forensic Report & Provenance Certificate)
7. Watermarking Engine (2D DCT Invisible, JPEG 80% Robustness, Visible, LSB Stego)
8. Content Matching & Reuse Engine (Exact SHA-256, Perceptual pHash, Document n-grams)
9. Blockchain Provenance Anchoring & Tamper Detection
10. Public 360-Degree Provenance Verification
11. SSRF Network Security & Crawler Defenses
12. Dashboard & Analytics Aggregation
"""

import os
import sys
import io
import time
import uuid
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw
from reportlab.pdfgen import canvas

# Ensure backend is on sys.path
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
backend_dir = os.path.join(root_dir, "backend")
sys.path.insert(0, backend_dir)

from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token,
    verify_provenance_signature,
    get_or_create_server_ed25519_keypair
)
from app.models.user import User
from app.models.asset import Asset, AssetVersion
from app.models.blockchain import BlockchainRecord
from app.models.watermark import Watermark
from app.schemas.user import UserRegister
from app.services.auth_service import register_user, authenticate_user
from app.services.asset_service import register_new_asset, create_asset_version, validate_file_content
from app.forensics.image_analyzer import image_analyzer
from app.reports.generator import report_generator
from app.watermarking.engine import watermark_engine
from app.services.matching_service import matching_service
from app.blockchain.service import blockchain_service
from app.services.monitoring_service import monitoring_service, is_ssrf_safe_url
from app.api.v1.dashboard import get_dashboard_statistics
from app.api.v1.verify import get_public_verification_by_uuid

# ANSI Colors
GREEN = "\033[92m"
RED = "\033[91m"
CYAN = "\033[96m"
YELLOW = "\033[93m"
BOLD = "\033[1m"
RESET = "\033[0m"


def generate_natural_test_image(width=256, height=256) -> bytes:
    # Use continuous gradient / textured image typical of natural media
    arr = np.random.randint(60, 200, (height, width, 3), dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_test_pdf(text: str) -> bytes:
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    c.setFont("Helvetica", 11)
    c.drawString(72, 720, text[:100])
    if len(text) > 100:
        c.drawString(72, 700, text[100:200])
    c.save()
    return buf.getvalue()


def run_tests():
    print(f"\n{BOLD}{CYAN}=================================================================================={RESET}")
    print(f"{BOLD}{CYAN}      VERITY PLATFORM - COMPREHENSIVE END-TO-END VERIFICATION SUITE              {RESET}")
    print(f"{BOLD}{CYAN}=================================================================================={RESET}\n")

    test_results = []
    
    # 1. Database & Config
    t0 = time.time()
    try:
        init_db()
        db = SessionLocal()
        user_count = db.query(User).count()
        dt = (time.time() - t0) * 1000
        test_results.append(("1. System Health & DB Connectivity", True, f"SQLite connected, {user_count} accounts found", dt))
    except Exception as e:
        test_results.append(("1. System Health & DB Connectivity", False, str(e), 0))
        return

    # 2. Authentication & Cryptographic Hashing
    t0 = time.time()
    try:
        raw_pw = "VeritySecure2026!#"
        hp = hash_password(raw_pw)
        assert verify_password(raw_pw, hp), "Password verify failed"
        assert not verify_password("WrongPw", hp), "Wrong password accepted"

        test_email = f"autotest_{uuid.uuid4().hex[:6]}@verity.org"
        user = register_user(db, UserRegister(email=test_email, password=raw_pw, display_name="Auto Tester"))
        assert user.id is not None, "User id is None"

        auth_user = authenticate_user(db, test_email, raw_pw)
        assert auth_user is not None and auth_user.id == user.id, "Auth failed"

        token = create_access_token(subject=user.id, role=user.role)
        decoded = decode_access_token(token)
        assert decoded["sub"] == user.id and decoded["role"] == user.role, "JWT decode mismatch"

        dt = (time.time() - t0) * 1000
        test_results.append(("2. Auth, Password Hash & JWT", True, f"User {user.email} verified, Token issued & decoded", dt))
    except Exception as e:
        test_results.append(("2. Auth, Password Hash & JWT", False, str(e), 0))

    # 3. Asset Registration & Ed25519 Receipt
    t0 = time.time()
    try:
        img_bytes = generate_natural_test_image(256, 256)
        claim_stmt = "Author assertions verified under cryptographic provenance protocol."
        asset, receipt = register_new_asset(
            db=db,
            user=user,
            filename="master_artwork.png",
            file_bytes=img_bytes,
            claim_type="original_creator",
            claim_statement=claim_stmt
        )
        assert asset.asset_uuid.startswith("VERITY-ASSET-"), f"Bad asset uuid: {asset.asset_uuid}"
        assert receipt.signature_verification_status is True, "Ed25519 signature invalid"
        assert len(receipt.sha256) == 64, "SHA-256 length mismatch"

        # Independent verify with exact JSON statement payload
        expected_payload = {
            "asset_id": asset.id,
            "asset_uuid": asset.asset_uuid,
            "version_number": 1,
            "sha256": receipt.sha256,
            "owner_id": user.id,
            "owner_email": user.email,
            "claim_type": "original_creator",
            "claim_statement": claim_stmt,
            "registered_at": receipt.registration_date.isoformat()
        }
        stmt_bytes = json.dumps(expected_payload, sort_keys=True).encode("utf-8")
        is_sig_valid = verify_provenance_signature(stmt_bytes, receipt.ed25519_signature, receipt.public_key)
        assert is_sig_valid, "Independent Ed25519 signature check failed"

        dt = (time.time() - t0) * 1000
        test_results.append(("3. Asset Registration & Ed25519 Signature", True, f"Asset: {asset.asset_uuid}, Ed25519 verified", dt))
    except Exception as e:
        test_results.append(("3. Asset Registration & Ed25519 Signature", False, str(e), 0))

    # 4. Version Chaining & Lineage
    t0 = time.time()
    try:
        v2_bytes = generate_natural_test_image(256, 256)
        v2, v2_receipt = create_asset_version(
            db=db,
            user=user,
            asset_id=asset.id,
            filename="master_artwork_v2.png",
            file_bytes=v2_bytes,
            change_summary="Modified geometric color scheme"
        )
        assert v2.version_number == 2, "Version number not 2"
        assert v2.parent_version_id is not None, "Parent version link missing"
        assert v2.sha256 != asset.original_sha256, "SHA-256 collision with parent"
        assert v2_receipt.signature_verification_status is True, "V2 receipt sig failed"

        dt = (time.time() - t0) * 1000
        test_results.append(("4. Version Lineage & Revision Chaining", True, f"v2 linked to parent version ({v2.parent_version_id[:8]}...)", dt))
    except Exception as e:
        test_results.append(("4. Version Lineage & Revision Chaining", False, str(e), 0))

    # 5. AI Media Forensics
    t0 = time.time()
    try:
        forensic_res = image_analyzer.analyze(img_bytes, "master_artwork.png")
        assert forensic_res.verdict in [
            "Likely AI-generated",
            "Possible manipulation",
            "No strong indicators detected",
            "Inconclusive"
        ], f"Unexpected verdict: {forensic_res.verdict}"
        assert 0.0 <= forensic_res.confidence_score <= 1.0
        assert forensic_res.frequency_analysis.spectral_energy_ratio > 0
        assert forensic_res.ela_analysis.ela_computed is True

        dt = (time.time() - t0) * 1000
        test_results.append(("5. AI Spectral & ELA Forensics", True, f"Verdict: '{forensic_res.verdict}', Conf: {forensic_res.confidence_score:.2f}", dt))
    except Exception as e:
        test_results.append(("5. AI Spectral & ELA Forensics", False, str(e), 0))

    # 6. PDF Report Generation
    t0 = time.time()
    try:
        pdf_forensic = report_generator.generate_forensic_report(forensic_res.model_dump(), "master_artwork.png")
        assert len(pdf_forensic) > 1000 and pdf_forensic.startswith(b"%PDF-"), "Forensic PDF invalid"

        pdf_receipt = report_generator.generate_registration_receipt_pdf(receipt.model_dump())
        assert len(pdf_receipt) > 1000 and pdf_receipt.startswith(b"%PDF-"), "Receipt PDF invalid"

        dt = (time.time() - t0) * 1000
        test_results.append(("6. Verifiable PDF Reports", True, f"Forensic: {len(pdf_forensic)}B, Certificate: {len(pdf_receipt)}B", dt))
    except Exception as e:
        test_results.append(("6. Verifiable PDF Reports", False, str(e), 0))

    # 7. Watermarking Engine
    t0 = time.time()
    try:
        # Generate clean test image for DCT watermark embedding
        wm_arr = np.random.randint(50, 200, (256, 256, 3), dtype=np.uint8)
        pil_img = Image.fromarray(wm_arr, "RGB")
        wm_tag = f"VERITY-WM-{uuid.uuid4().hex[:6].upper()}"

        # 2D DCT Embedding & Extraction
        dct_wm_img = watermark_engine.embed_dct_watermark(pil_img, wm_tag)
        recovered_tag = watermark_engine.extract_dct_watermark(dct_wm_img)
        assert recovered_tag == wm_tag, f"DCT recovery failed: expected {wm_tag}, got {recovered_tag}"

        # Robustness against 80% JPEG re-compression
        jpg_buf = io.BytesIO()
        dct_wm_img.save(jpg_buf, format="JPEG", quality=80)
        jpg_buf.seek(0)
        recompressed_img = Image.open(jpg_buf)
        recovered_from_jpeg = watermark_engine.extract_dct_watermark(recompressed_img)
        assert recovered_from_jpeg == wm_tag, f"Watermark lost after 80% JPEG: got {recovered_from_jpeg}"

        # Visible watermark
        vis_img = watermark_engine.embed_visible_watermark(pil_img, "VERITY COPYRIGHT PROTECTED", opacity=0.4)
        assert vis_img.size == pil_img.size, "Visible watermark altered image dimensions"

        # LSB Steganography
        stego_msg = "AUTHENTICATED_METADATA_SECRET_TOKEN"
        steg_img = watermark_engine.embed_lsb_steganography(pil_img, stego_msg)
        recovered_stego = watermark_engine.extract_lsb_steganography(steg_img)
        assert recovered_stego == stego_msg, "LSB steganography extraction failed"

        dt = (time.time() - t0) * 1000
        test_results.append(("7. Watermarking (DCT, JPEG-80%, LSB)", True, f"Tag '{wm_tag}' robust to JPEG-80%, LSB stego verified", dt))
    except Exception as e:
        test_results.append(("7. Watermarking (DCT, JPEG-80%, LSB)", False, str(e), 0))

    # 8. Content Matching & Reuse Engine
    t0 = time.time()
    try:
        # Exact SHA-256 match
        exact_res = matching_service.check_file_reuse(db, img_bytes, "exact_copy.png", "image/png")
        assert exact_res.is_exact_match is True, "Exact copy not detected"
        assert exact_res.matches[0].similarity_score == 1.0, "Exact score not 1.0"

        # Approximate Perceptual Matching
        mod_arr = np.clip(np.array(Image.open(io.BytesIO(img_bytes)), dtype=int) + 3, 0, 255).astype(np.uint8)
        mod_buf = io.BytesIO()
        Image.fromarray(mod_arr, "RGB").save(mod_buf, "PNG")
        mod_bytes = mod_buf.getvalue()

        approx_res = matching_service.check_file_reuse(db, mod_bytes, "variant.png", "image/png")
        assert approx_res.total_candidates_found >= 1, "Approximate match failed"
        assert approx_res.matches[0].similarity_score >= 0.85, "Similarity score below 0.85"

        # Document N-Gram Shingling
        doc_text_orig = "Cryptographic provenance protocols establish immutable ownership records for digital media and academic research papers across distributed networks."
        pdf_orig = generate_test_pdf(doc_text_orig)
        doc_asset, _ = register_new_asset(db, user, "academic_paper.pdf", pdf_orig)

        doc_text_mod = doc_text_orig + " Further experimental appendices verify tamper resistance."
        pdf_mod = generate_test_pdf(doc_text_mod)
        doc_res = matching_service.check_file_reuse(db, pdf_mod, "academic_revised.pdf", "application/pdf")
        assert doc_res.total_candidates_found >= 1, "Document reuse not detected"
        assert doc_res.matches[0].similarity_score >= 0.60, "Document similarity score below threshold"

        dt = (time.time() - t0) * 1000
        test_results.append(("8. Content Matching (Exact, pHash, n-gram)", True, f"Exact (1.0), pHash ({approx_res.matches[0].similarity_score}), Doc ({doc_res.matches[0].similarity_score})", dt))
    except Exception as e:
        test_results.append(("8. Content Matching (Exact, pHash, n-gram)", False, str(e), 0))

    # 9. Blockchain Anchoring & Tamper-Rejection
    t0 = time.time()
    try:
        bc_record = blockchain_service.anchor_version(db, asset.id)
        assert bc_record.confirmation_status == "anchored", "Blockchain status not anchored"
        assert bc_record.commitment.startswith("0x"), "Commitment missing 0x prefix"

        # Independent verification
        valid_res = blockchain_service.verify_commitment_independently(db, bc_record.commitment)
        assert valid_res.verified is True, "Independent blockchain verification failed"
        assert valid_res.commitment_on_chain == bc_record.commitment

        # Rejection of tampered commitment
        tampered_commitment = "0x" + "deadbeef" * 8
        invalid_res = blockchain_service.verify_commitment_independently(db, tampered_commitment)
        assert invalid_res.verified is False, "Tampered commitment falsely accepted"

        dt = (time.time() - t0) * 1000
        test_results.append(("9. Blockchain Anchoring & Tamper Proof", True, f"Block #{bc_record.block_number}, Tampered Rejected", dt))
    except Exception as e:
        test_results.append(("9. Blockchain Anchoring & Tamper Proof", False, str(e), 0))

    # 10. Public 360-Degree Verification
    t0 = time.time()
    try:
        pub_data = get_public_verification_by_uuid(asset.asset_uuid, db)
        assert pub_data["asset_uuid"] == asset.asset_uuid, "UUID mismatch in public verify"
        assert pub_data["blockchain_record"] is not None, "Blockchain record not linked in public verify"
        assert len(pub_data["disclaimer"]) > 10, "Legal disclaimer missing"

        dt = (time.time() - t0) * 1000
        test_results.append(("10. Public 360-Degree Verification", True, f"Verified UUID {asset.asset_uuid} with blockchain proof", dt))
    except Exception as e:
        test_results.append(("10. Public 360-Degree Verification", False, str(e), 0))

    # 11. SSRF Defense & Security Bounds
    t0 = time.time()
    try:
        # Loopback URL
        safe1, msg1 = is_ssrf_safe_url("http://127.0.0.1:8000/internal")
        assert not safe1, "Loopback 127.0.0.1 not blocked"

        # Localhost
        safe2, msg2 = is_ssrf_safe_url("http://localhost:5173/admin")
        assert not safe2, "Localhost hostname not blocked"

        # AWS Link-Local metadata
        safe3, msg3 = is_ssrf_safe_url("http://169.254.169.254/latest/meta-data")
        assert not safe3, "AWS metadata 169.254.169.254 not blocked"

        # File scheme
        safe4, msg4 = is_ssrf_safe_url("file:///etc/shadow")
        assert not safe4, "file:// protocol not blocked"

        # Service level SSRF test
        res_ssrf = monitoring_service.check_url_for_matches(db, user, "http://127.0.0.1:8080/secret")
        assert res_ssrf["success"] is False and res_ssrf["retrieval_status"] == "ssrf_rejected"

        dt = (time.time() - t0) * 1000
        test_results.append(("11. SSRF & URL Crawler Defenses", True, "Loopback, localhost, 169.254.169.254 & file:// safely rejected", dt))
    except Exception as e:
        test_results.append(("11. SSRF & URL Crawler Defenses", False, str(e), 0))

    # 12. Dashboard & Analytics Aggregation
    t0 = time.time()
    try:
        dash_data = get_dashboard_statistics(current_user=user, db=db)
        overview = dash_data["overview"]
        assert "total_registered_assets" in overview, "Missing total_registered_assets in dashboard"
        assert "blockchain_anchored_commitments" in overview, "Missing blockchain_anchored_commitments"
        assert overview["total_registered_assets"] >= 1, "Total assets should be >= 1"

        dt = (time.time() - t0) * 1000
        test_results.append(("12. Dashboard & Analytics Metrics", True, f"Assets: {overview['total_registered_assets']}, Anchored: {overview['blockchain_anchored_commitments']}", dt))
    except Exception as e:
        test_results.append(("12. Dashboard & Analytics Metrics", False, str(e), 0))

    # Print Formatted Results
    print(f"{BOLD}{'TEST CASE':<44} | {'STATUS':<9} | {'LATENCY':<8} | {'DETAILS'}{RESET}")
    print("-" * 100)
    all_passed = True
    for name, success, details, latency in test_results:
        status_str = f"{GREEN}PASSED{RESET}" if success else f"{RED}FAILED{RESET}"
        if not success:
            all_passed = False
        print(f"{name:<44} | {status_str:<9} | {latency:>6.1f}ms | {details}")

    print(f"\n{BOLD}{CYAN}=================================================================================={RESET}")
    if all_passed:
        print(f"{BOLD}{GREEN}ALL {len(test_results)} CORE MODULE END-TO-END TESTS COMPLETED WITH 100% SUCCESS.{RESET}")
    else:
        print(f"{BOLD}{RED}SOME TESTS FAILED.{RESET}")
    print(f"{BOLD}{CYAN}=================================================================================={RESET}\n")


if __name__ == "__main__":
    run_tests()
