import io
import uuid
import numpy as np
from PIL import Image
from app.core.database import SessionLocal
from app.schemas.user import UserRegister
from app.services.asset_service import create_asset_version, register_new_asset, verify_authorship_claim
from app.services.auth_service import register_user


def test_asset_registration_ed25519_and_version_lineage():
    db = SessionLocal()
    asset = None
    user = None
    try:
        user = register_user(
            db,
            UserRegister(
                email=f"asset_{uuid.uuid4().hex[:8]}@verity.org",
                password="StrongPassword!123",
                display_name="Asset Author",
            ),
        )
        arr = np.random.randint(30, 210, (140, 140, 3), dtype=np.uint8)
        buf1 = io.BytesIO()
        Image.fromarray(arr, "RGB").save(buf1, "PNG")

        asset, receipt = register_new_asset(
            db=db,
            user=user,
            filename="original_artwork.png",
            file_bytes=buf1.getvalue(),
            claim_type="original_creator",
            claim_statement="Original digital painting v1",
        )
        assert asset.asset_uuid.startswith("VERITY-ASSET-")
        assert receipt.signature_verification_status is True
        assert verify_authorship_claim(asset, asset.claims[0], user.email) is True

        # Tampering claim statement must invalidate Ed25519 signature verification
        orig_stmt = asset.claims[0].claim_statement
        asset.claims[0].claim_statement = "Forged statement"
        assert verify_authorship_claim(asset, asset.claims[0], user.email) is False
        asset.claims[0].claim_statement = orig_stmt

        # Append v2 revision without overwriting v1
        buf2 = io.BytesIO()
        Image.fromarray(np.clip(arr.astype(int) + 4, 0, 255).astype(np.uint8), "RGB").save(buf2, "PNG")
        v2, v2_receipt = create_asset_version(
            db=db,
            user=user,
            asset_id=asset.id,
            filename="original_artwork_v2.png",
            file_bytes=buf2.getvalue(),
            change_summary="Color balance adjustment",
        )
        assert v2.version_number == 2
        assert v2_receipt.version_number == 2
        db.refresh(asset)
        assert len(asset.versions) == 2
    finally:
        if asset is not None:
            db.delete(asset)
        if user is not None:
            db.delete(user)
        db.commit()
        db.close()
