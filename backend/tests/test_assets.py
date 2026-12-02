import io
import pytest
import numpy as np
from PIL import Image
from app.core.database import SessionLocal, init_db
from app.models.user import User
from app.services.asset_service import register_new_asset, create_asset_version, validate_file_content
from app.core.security import verify_provenance_signature


@pytest.fixture(scope="module")
def db():
    init_db()
    session = SessionLocal()
    user = session.query(User).first()
    yield session, user
    session.close()


def test_file_validation_magic_bytes():
    # Valid PNG
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 50
    mime, cat = validate_file_content(png_bytes, "test.png")
    assert mime == "image/png"
    assert cat == "image"

    # Valid JPEG
    jpg_bytes = b"\xff\xd8\xff\xe0" + b"\x00" * 50
    mime, cat = validate_file_content(jpg_bytes, "test.jpg")
    assert mime == "image/jpeg"
    assert cat == "image"

    # Valid PDF
    pdf_bytes = b"%PDF-1.7\n" + b"\x00" * 50
    mime, cat = validate_file_content(pdf_bytes, "doc.pdf")
    assert mime == "application/pdf"
    assert cat == "document"


def test_asset_registration_and_ed25519_receipt(db):
    session, user = db

    img_arr = np.random.randint(50, 200, (128, 128, 3), dtype=np.uint8)
    img = Image.fromarray(img_arr, "RGB")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    file_bytes = buf.getvalue()

    asset, receipt = register_new_asset(
        db=session,
        user=user,
        filename="artwork_test.png",
        file_bytes=file_bytes,
        claim_type="original_creator",
        claim_statement="Full author rights claimed."
    )

    assert asset.id is not None
    assert asset.asset_uuid.startswith("VERITY-ASSET-")
    assert receipt.signature_verification_status is True
    assert len(receipt.ed25519_signature) > 20
    assert len(receipt.public_key) > 20

    # Test version revision
    v2_arr = np.random.randint(50, 200, (128, 128, 3), dtype=np.uint8)
    v2_img = Image.fromarray(v2_arr, "RGB")
    v2_buf = io.BytesIO()
    v2_img.save(v2_buf, "PNG")
    v2_bytes = v2_buf.getvalue()

    version2, v2_receipt = create_asset_version(
        db=session,
        user=user,
        asset_id=asset.id,
        filename="artwork_test_v2.png",
        file_bytes=v2_bytes,
        change_summary="Enhanced color grading"
    )

    assert version2.version_number == 2
    assert version2.parent_version_id is not None
    assert version2.sha256 != asset.original_sha256
    assert v2_receipt.signature_verification_status is True

