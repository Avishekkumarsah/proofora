import io
import json
import uuid
import pytest
import numpy as np
from PIL import Image
from reportlab.pdfgen import canvas
from app.core.database import SessionLocal, init_db
from app.models.user import User
from app.models.asset import Asset, AssetVersion
from app.models.monitoring import DiscoveryEvent
from app.models.audit import Notification
from app.services.auth_service import register_user, authenticate_user
from app.services.asset_service import register_new_asset, create_asset_version
from app.services.matching_service import matching_service
from app.forensics.image_analyzer import image_analyzer
from app.watermarking.engine import watermark_engine
from app.blockchain.service import blockchain_service
from app.reports.generator import report_generator
from app.services.monitoring_service import monitoring_service
from app.schemas.user import UserRegister


@pytest.fixture(scope="module")
def db_session():
    init_db()
    session = SessionLocal()
    yield session
    session.close()


def test_acceptance_a_user_registration_and_login(db_session):
    """
    TEST A: User registration
    1. User creates an account.
    2. User logs in.
    3. Dashboard displays the correct account.
    """
    email = f"creator_{uuid.uuid4().hex[:6]}@verity.org"
    reg_data = UserRegister(email=email, password="SecurePassword123!", display_name="Creator Alice")
    user = register_user(db_session, reg_data)
    assert user.id is not None
    assert user.email == email

    auth_user = authenticate_user(db_session, email, "SecurePassword123!")
    assert auth_user is not None
    assert auth_user.id == user.id
    assert auth_user.display_name == "Creator Alice"


def test_acceptance_b_register_an_image(db_session):
    """
    TEST B: Register an image
    1. User uploads an image.
    2. System validates it.
    3. System generates SHA-256.
    4. System creates an asset ID.
    5. System stores the registration.
    6. User sees a registration receipt.
    """
    user = db_session.query(User).first()
    arr = np.random.randint(60, 200, (150, 150, 3), dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    file_bytes = buf.getvalue()

    asset, receipt = register_new_asset(
        db=db_session,
        user=user,
        filename="nature_photo.png",
        file_bytes=file_bytes,
        claim_type="original_creator",
        claim_statement="Original photograph captured by test creator."
    )

    assert asset.asset_uuid.startswith("VERITY-ASSET-")
    assert len(receipt.sha256) == 64
    assert receipt.signature_verification_status is True
    assert receipt.registering_account == user.email


def test_acceptance_c_protect_an_image(db_session):
    """
    TEST C: Protect an image
    1. User selects a registered image.
    2. System embeds an invisible watermark.
    3. System returns the protected image.
    4. User downloads the result.
    5. User uploads the protected image again.
    6. System detects and verifies the watermark.
    """
    arr = np.random.randint(50, 220, (256, 256, 3), dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")
    asset_uuid = f"VERITY-ASSET-{uuid.uuid4().hex[:8].upper()}"

    # Embed invisible DCT watermark
    wm_img = watermark_engine.embed_dct_watermark(img, asset_uuid)

    # Save and reload bytes
    buf = io.BytesIO()
    wm_img.save(buf, "PNG")
    downloaded_bytes = buf.getvalue()

    # Re-upload candidate and detect
    reloaded_img = Image.open(io.BytesIO(downloaded_bytes))
    extracted = watermark_engine.extract_dct_watermark(reloaded_img)

    assert extracted == asset_uuid


def test_acceptance_d_detect_reuse(db_session):
    """
    TEST D: Detect reuse
    1. User registers an original image.
    2. Another test account uploads the exact same image.
    3. System identifies the exact match.
    4. A transformed version is uploaded.
    5. System attempts perceptual matching.
    6. System displays the comparison evidence.
    """
    user = db_session.query(User).first()
    arr = np.random.randint(50, 200, (180, 180, 3), dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    orig_bytes = buf.getvalue()

    asset, _ = register_new_asset(db_session, user, "original_art.png", orig_bytes)

    # 1. Exact match
    exact_res = matching_service.check_file_reuse(db_session, orig_bytes, "exact_copy.png", "image/png")
    assert exact_res.is_exact_match is True
    assert exact_res.matches[0].matching_asset_id == asset.id

    # 2. Transformed version (minor pixel alteration)
    trans_arr = np.clip(arr.astype(int) + 4, 0, 255).astype(np.uint8)
    trans_img = Image.fromarray(trans_arr, "RGB")
    t_buf = io.BytesIO()
    trans_img.save(t_buf, "PNG")
    trans_bytes = t_buf.getvalue()

    approx_res = matching_service.check_file_reuse(db_session, trans_bytes, "trans.png", "image/png")
    assert approx_res.total_candidates_found >= 1
    assert approx_res.matches[0].matching_asset_id == asset.id
    assert approx_res.matches[0].similarity_score >= 0.80


def test_acceptance_e_document_reuse(db_session):
    """
    TEST E: Document reuse
    1. User registers a PDF.
    2. Another account uploads an identical PDF.
    3. Exact matching succeeds.
    4. A modified PDF is uploaded.
    5. Text similarity identifies matching passages.
    """
    user = db_session.query(User).first()

    # Generate synthetic PDF with reportlab
    buf = io.BytesIO()
    c = canvas.Canvas(buf)
    sample_text = (
        "The quick brown fox jumps over the lazy dog in the digital forensics laboratory. "
        "Verity provenance platform registers cryptographic tokens for original creators."
    )
    c.drawString(100, 700, sample_text)
    c.save()
    pdf_bytes = buf.getvalue()

    asset, _ = register_new_asset(db_session, user, "research_paper.pdf", pdf_bytes)

    # Exact match check
    exact_res = matching_service.check_file_reuse(db_session, pdf_bytes, "duplicate.pdf", "application/pdf")
    assert exact_res.is_exact_match is True
    assert exact_res.matches[0].matching_asset_id == asset.id

    # Modified PDF with slight additional text
    buf2 = io.BytesIO()
    c2 = canvas.Canvas(buf2)
    c2.drawString(100, 700, sample_text + " Supplementary appendix notes.")
    c2.save()
    mod_pdf_bytes = buf2.getvalue()

    mod_res = matching_service.check_file_reuse(db_session, mod_pdf_bytes, "revised.pdf", "application/pdf")
    assert mod_res.total_candidates_found >= 1
    assert any(m.matching_asset_id == asset.id for m in mod_res.matches)
    assert mod_res.matches[0].similarity_score >= 0.60


def test_acceptance_f_ai_image_analysis(db_session):
    """
    TEST F: AI image analysis
    1. User uploads an image.
    2. Analysis job is created.
    3. Results are returned with calibrated verdict.
    4. User downloads the PDF report.
    """
    arr = np.random.randint(60, 200, (200, 200, 3), dtype=np.uint8)
    img = Image.fromarray(arr, "RGB")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    file_bytes = buf.getvalue()

    result = image_analyzer.analyze(file_bytes, "inspection_candidate.png")
    assert result.verdict in [
        "Likely AI-generated",
        "Possible manipulation",
        "No strong indicators detected",
        "Inconclusive"
    ]
    assert 0.0 <= result.confidence_score <= 1.0

    pdf_bytes = report_generator.generate_forensic_report(result.model_dump(), "inspection_candidate.png")
    assert len(pdf_bytes) > 1000
    assert pdf_bytes.startswith(b"%PDF-")


def test_acceptance_g_blockchain_verification(db_session):
    """
    TEST G: Blockchain verification
    1. User registers an asset.
    2. Registration commitment is created.
    3. Transaction is submitted.
    4. Transaction is confirmed.
    5. Independent verification succeeds.
    6. Modified commitment verification fails.
    """
    user = db_session.query(User).first()
    asset = db_session.query(Asset).filter(Asset.owner_id == user.id).first()

    record = blockchain_service.anchor_version(db_session, asset.id)
    assert record.confirmation_status == "anchored"

    # True verification
    valid_res = blockchain_service.verify_commitment_independently(db_session, record.commitment)
    assert valid_res.verified is True
    assert valid_res.commitment_on_chain == record.commitment

    # Tampered commitment must fail
    tampered_commitment = "0x" + "f" * 64
    invalid_res = blockchain_service.verify_commitment_independently(db_session, tampered_commitment)
    assert invalid_res.verified is False


def test_acceptance_h_potential_internet_reuse(db_session):
    """
    TEST H: Potential internet reuse
    1. User submits candidate target URL.
    2. Monitoring service validates SSRF safety.
    3. Retrieval or candidate comparison generates alert.
    4. User reviews evidence.
    """
    user = db_session.query(User).first()

    # SSRF protection verification
    unsafe_res = monitoring_service.check_url_for_matches(
        db=db_session,
        user=user,
        target_url="http://127.0.0.1:8000/admin"
    )
    assert unsafe_res["success"] is False
    assert unsafe_res["retrieval_status"] == "ssrf_rejected"
