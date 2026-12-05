import io
import uuid
from fastapi import UploadFile
from app.api.v1 import matches, verify
from app.blockchain.service import blockchain_service
from app.core.database import SessionLocal
from app.schemas.user import UserRegister
from app.services.asset_service import register_new_asset
from app.services.auth_service import register_user


class _SyncUploadFile(UploadFile):
    async def read(self, size: int = -1) -> bytes:
        return self.file.read(size)


def _run_sync_coro(coro):
    try:
        while True:
            coro.send(None)
    except StopIteration as exc:
        return exc.value


def test_public_verification_and_semantic_reuse_lookup():
    db = SessionLocal()
    asset = None
    user = None
    try:
        user = register_user(
            db,
            UserRegister(
                email=f"verify_{uuid.uuid4().hex[:8]}@verity.org",
                password="StrongPassword!123",
                display_name="Verifier User",
            ),
        )
        orig_doc = (
            b"VERITY digital provenance system combines Ed25519 digital signatures, "
            b"perceptual image hashing, and blockchain commitment proofs to detect reused media."
        )
        asset, _ = register_new_asset(db, user, "provenance_paper.txt", orig_doc)
        blockchain_service.anchor_version(db, asset.id)

        # Public lookup by asset UUID
        pub_uuid = verify.get_public_verification_by_uuid(asset.asset_uuid, db=db)
        assert pub_uuid["claims"][0]["signature_status"] == "VALID"
        assert pub_uuid["blockchain_record"]["verified"] is True

        # Public file upload exact verification
        pub_exact = _run_sync_coro(
            verify.verify_uploaded_file_provenance(
                file=_SyncUploadFile(filename="provenance_paper.txt", file=io.BytesIO(orig_doc)),
                db=db,
            )
        )
        assert pub_exact["exact_match_found"] is True
        assert pub_exact["signature_verified"] is True
        assert pub_exact["blockchain_anchored"] is True

        # Paraphrased / reworded text check against registered works
        reworded = (
            b"A digital provenance system combines Ed25519 signatures, perceptual image hashing, "
            b"and blockchain commitments for detecting reused media content."
        )
        reuse = _run_sync_coro(
            matches.check_file_reuse_endpoint(
                file=_SyncUploadFile(filename="reworded.txt", file=io.BytesIO(reworded)),
                threshold=0.40,
                db=db,
            )
        )
        assert reuse.total_candidates_found >= 1
        assert reuse.matches[0].matching_asset_uuid == asset.asset_uuid

        # Public Verification PDF reports (UUID + Exact File + Modified Copy)
        uuid_pdf = verify.download_uuid_verification_pdf(asset.asset_uuid, db=db)
        assert uuid_pdf.media_type == "application/pdf"
        assert bytes(uuid_pdf.body).startswith(b"%PDF-")

        exact_pdf = _run_sync_coro(
            verify.download_file_verification_pdf(
                file=_SyncUploadFile(filename="provenance_paper.txt", file=io.BytesIO(orig_doc)),
                db=db,
            )
        )
        assert exact_pdf.media_type == "application/pdf"
        assert bytes(exact_pdf.body).startswith(b"%PDF-")

        reworded_pdf = _run_sync_coro(
            verify.download_file_verification_pdf(
                file=_SyncUploadFile(filename="reworded.txt", file=io.BytesIO(reworded)),
                db=db,
            )
        )
        assert reworded_pdf.media_type == "application/pdf"
        assert bytes(reworded_pdf.body).startswith(b"%PDF-")
    finally:
        if asset is not None:
            db.delete(asset)
        if user is not None:
            db.delete(user)
        db.commit()
        db.close()
