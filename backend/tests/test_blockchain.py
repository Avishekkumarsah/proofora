import io
import uuid
import numpy as np
from PIL import Image
from app.blockchain.service import blockchain_service, build_merkle_tree, verify_merkle_proof
from app.core.database import SessionLocal
from app.models.asset import AssetVersion
from app.schemas.user import UserRegister
from app.services.asset_service import register_new_asset
from app.services.auth_service import register_user


def test_blockchain_anchoring_merkle_batch_and_tamper_detection():
    db = SessionLocal()
    assets = []
    user = None
    try:
        user = register_user(
            db,
            UserRegister(
                email=f"bc_{uuid.uuid4().hex[:8]}@verity.org",
                password="StrongPassword!123",
                display_name="Chain Author",
            ),
        )
        for idx in range(2):
            arr = np.random.randint(40 + idx * 10, 200, (128, 128, 3), dtype=np.uint8)
            buf = io.BytesIO()
            Image.fromarray(arr, "RGB").save(buf, "PNG")
            asset, _ = register_new_asset(db, user, f"work_{idx}.png", buf.getvalue())
            assets.append(asset)

        batch = blockchain_service.anchor_merkle_batch(db, user.id)
        assert batch.anchored_count == 2
        assert batch.merkle_root.startswith("0x")
        assert len(batch.records) == 2

        first_comm = batch.records[0].commitment
        verify_ok = blockchain_service.verify_commitment_independently(db, first_comm)
        assert verify_ok.verified is True
        assert verify_ok.merkle_root == batch.merkle_root
        assert verify_ok.merkle_proof_valid is True

        # Mutate underlying version hash -> independent verifier must catch tampering
        ver = db.query(AssetVersion).filter(AssetVersion.id == batch.records[0].asset_version_id).first()
        assert ver is not None
        orig_sha = ver.sha256
        ver.sha256 = "f" * 64
        db.commit()

        tamper_check = blockchain_service.verify_commitment_independently(db, first_comm)
        assert tamper_check.verified is False
        assert "TAMPER" in tamper_check.message

        ver.sha256 = orig_sha
        db.commit()

        # Direct Merkle tree test
        c1 = "0x" + "aa" * 32
        c2 = "0x" + "bb" * 32
        root, proofs = build_merkle_tree([c1, c2])
        assert verify_merkle_proof(c1, proofs[c1], root) is True
        assert verify_merkle_proof("0x" + "cc" * 32, proofs[c1], root) is False
    finally:
        for a in assets:
            db.delete(a)
        if user is not None:
            db.delete(user)
        db.commit()
        db.close()
