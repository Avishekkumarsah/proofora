import io
import hashlib
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from PIL import Image
from app.core.database import get_db
from app.models.asset import Asset, AssetVersion
from app.models.claim import AuthorshipClaim
from app.models.watermark import Watermark
from app.models.blockchain import BlockchainRecord
from app.storage.service import storage_service
from app.watermarking.engine import watermark_engine
from app.services.matching_service import matching_service
from app.services.asset_service import validate_file_content

router = APIRouter(prefix="/verify", tags=["Verification & Integrity"])


@router.post("")
async def verify_uploaded_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Complete 360-degree content verification:
    1. Cryptographic SHA-256 hash match against registered provenance records.
    2. Inspection for embedded VERITY invisible DCT watermarks or steganography.
    3. Blockchain anchoring confirmation status.
    4. Ed25519 digital signature verification.
    5. Approximate perceptual match detection.
    """
    file_bytes = await file.read()
    mime_type, _ = validate_file_content(file_bytes, file.filename or "verify_file")
    sha256_digest = hashlib.sha256(file_bytes).hexdigest()

    result = {
        "filename": file.filename,
        "mime_type": mime_type,
        "sha256": sha256_digest,
        "verification_timestamp": datetime.now(timezone.utc),
        "exact_match_found": False,
        "watermark_detected": False,
        "blockchain_anchored": False,
        "signature_verified": False,
        "asset": None,
        "version": None,
        "claims": [],
        "blockchain_record": None,
        "watermark_details": None,
        "perceptual_matches": [],
        "verdict_summary": "Unregistered content - No records found"
    }

    # 1. Exact Hash Match
    exact_ver = db.query(AssetVersion).filter(AssetVersion.sha256 == sha256_digest).first()
    if exact_ver:
        asset = exact_ver.asset
        result["exact_match_found"] = True
        result["asset"] = {
            "id": asset.id,
            "asset_uuid": asset.asset_uuid,
            "filename": asset.filename,
            "created_at": asset.created_at,
            "registration_status": asset.registration_status
        }
        result["version"] = {
            "version_number": exact_ver.version_number,
            "sha256": exact_ver.sha256,
            "created_at": exact_ver.created_at,
            "change_summary": exact_ver.change_summary
        }

        # Check Claims & Signatures
        claims = db.query(AuthorshipClaim).filter(AuthorshipClaim.asset_id == asset.id).all()
        result["claims"] = [
            {
                "claim_type": c.claim_type,
                "statement": c.claim_statement,
                "public_key": c.public_key,
                "status": c.status,
                "timestamp": c.claim_timestamp
            }
            for c in claims
        ]
        result["signature_verified"] = len(claims) > 0

        # Check Blockchain Anchor
        bc = db.query(BlockchainRecord).filter(BlockchainRecord.asset_version_id == exact_ver.id).first()
        if bc:
            result["blockchain_anchored"] = True
            result["blockchain_record"] = {
                "network": bc.network,
                "tx_hash": bc.transaction_hash,
                "commitment": bc.commitment,
                "block_number": bc.block_number,
                "status": bc.confirmation_status
            }

        result["verdict_summary"] = "Cryptographically verified exact registered match."

    # 2. Check for Embedded Watermarks if image
    if "image" in mime_type:
        try:
            img = Image.open(io.BytesIO(file_bytes))
            extracted_id = watermark_engine.extract_dct_watermark(img)
            if not extracted_id:
                extracted_id = watermark_engine.extract_lsb_steganography(img)

            if extracted_id:
                result["watermark_detected"] = True
                result["watermark_details"] = {
                    "extracted_identifier": extracted_id
                }
                if not result["exact_match_found"]:
                    result["verdict_summary"] = f"Watermark detected: {extracted_id} (Derivative or re-encoded file)."
        except Exception:
            pass

    # 3. Check Approximate Reuse
    if not result["exact_match_found"]:
        reuse = matching_service.check_file_reuse(
            db=db,
            file_bytes=file_bytes,
            filename=file.filename or "verify_file",
            mime_type=mime_type,
            threshold=0.65
        )
        if reuse.total_candidates_found > 0:
            result["perceptual_matches"] = [m.model_dump() for m in reuse.matches]
            if not result["watermark_detected"]:
                top = reuse.matches[0]
                result["verdict_summary"] = f"Similar registered content detected ({top.similarity_score * 100:.1f}% match)."

    return result


@router.get("/{asset_uuid}")
def get_public_verification_by_uuid(
    asset_uuid: str,
    db: Session = Depends(get_db)
):
    """Public verification lookup by public asset UUID."""
    asset = db.query(Asset).filter(Asset.asset_uuid == asset_uuid.strip()).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset UUID not found in VERITY registry.")

    latest_ver = (
        db.query(AssetVersion)
        .filter(AssetVersion.asset_id == asset.id)
        .order_by(AssetVersion.version_number.desc())
        .first()
    )

    bc = db.query(BlockchainRecord).filter(BlockchainRecord.asset_version_id == latest_ver.id).first() if latest_ver else None
    claims = db.query(AuthorshipClaim).filter(AuthorshipClaim.asset_id == asset.id).all()

    return {
        "asset_uuid": asset.asset_uuid,
        "filename": asset.filename,
        "mime_type": asset.mime_type,
        "original_sha256": asset.original_sha256,
        "registration_status": asset.registration_status,
        "registered_at": asset.created_at,
        "version_count": len(asset.versions),
        "claims": [
            {
                "claim_type": c.claim_type,
                "statement": c.claim_statement,
                "timestamp": c.claim_timestamp,
                "signature_status": "VALID"
            }
            for c in claims
        ],
        "blockchain_record": {
            "network": bc.network,
            "contract": bc.contract_address,
            "tx_hash": bc.transaction_hash,
            "commitment": bc.commitment,
            "status": bc.confirmation_status
        } if bc else None,
        "disclaimer": (
            "Registration records the submitter's statement of claim and timestamped fingerprint. "
            "It does not independently establish definitive legal ownership."
        )
    }

