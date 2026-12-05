import hashlib
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session
from app.blockchain.service import blockchain_service
from app.core.database import get_db
from app.core.media_utils import validate_file_content
from app.models.asset import Asset, AssetVersion
from app.models.blockchain import BlockchainRecord
from app.models.claim import AuthorshipClaim
from app.models.user import User
from app.reports.generator import report_generator
from app.services.asset_service import verify_authorship_claim
from app.services.matching_service import matching_service

router = APIRouter(prefix="/verify", tags=["Public Provenance Verification"])


def _mask_email(email: str) -> str:
    """Partially mask email addresses on public verification outputs."""
    if not email or "@" not in email:
        return "Verified Account"
    local, domain = email.split("@", 1)
    prefix = local[:2] if len(local) > 2 else local[:1]
    return f"{prefix}***@{domain}"


def _verify_bytes_payload(db: Session, file_bytes: bytes, filename: str) -> Dict[str, Any]:
    mime_type, _ = validate_file_content(file_bytes, filename or "verify_file")
    query_sha256 = hashlib.sha256(file_bytes).hexdigest()

    result: Dict[str, Any] = {
        "filename": filename,
        "sha256": query_sha256,
        "exact_match_found": False,
        "asset": None,
        "version": None,
        "claims": [],
        "signature_verified": False,
        "blockchain_anchored": False,
        "blockchain_record": None,
        "perceptual_matches": [],
        "verdict_summary": "No registered provenance record found for this file.",
        "disclaimer": (
            "Verification checks cryptographic SHA-256 digests, Ed25519 signatures, and blockchain "
            "commitments. Similar copies flagged via perceptual/semantic matching require human review."
        ),
    }

    exact_ver = db.query(AssetVersion).filter(AssetVersion.sha256 == query_sha256).first()
    if exact_ver:
        asset = exact_ver.asset
        owner = db.query(User).filter(User.id == asset.owner_id).first()
        owner_email = owner.email if owner else ""

        result["exact_match_found"] = True
        result["asset"] = {
            "id": asset.id,
            "asset_uuid": asset.asset_uuid,
            "filename": asset.filename,
            "created_at": asset.created_at,
            "registration_status": asset.registration_status,
        }
        result["version"] = {
            "version_number": exact_ver.version_number,
            "sha256": exact_ver.sha256,
            "created_at": exact_ver.created_at,
            "change_summary": exact_ver.change_summary,
        }

        claims = db.query(AuthorshipClaim).filter(AuthorshipClaim.asset_id == asset.id).all()
        claim_entries: List[Dict[str, Any]] = []
        all_valid = len(claims) > 0
        for c in claims:
            sig_ok = verify_authorship_claim(asset, c, owner_email)
            all_valid = all_valid and sig_ok
            claim_entries.append({
                "claim_type": c.claim_type,
                "statement": c.claim_statement,
                "public_key": c.public_key,
                "status": c.status,
                "signature_valid": sig_ok,
                "timestamp": c.claim_timestamp,
            })

        result["claims"] = claim_entries
        result["signature_verified"] = bool(claims and all_valid)

        bc = db.query(BlockchainRecord).filter(BlockchainRecord.asset_version_id == exact_ver.id).first()
        if bc:
            bc_check = blockchain_service.verify_commitment_independently(db, bc.commitment)
            result["blockchain_anchored"] = bc_check.verified
            result["blockchain_record"] = {
                "network": bc.network,
                "tx_hash": bc.transaction_hash,
                "commitment": bc.commitment,
                "block_number": bc.block_number,
                "merkle_root": bc_check.merkle_root,
                "verified": bc_check.verified,
                "status": bc.confirmation_status,
            }

        if result["signature_verified"]:
            result["verdict_summary"] = "Cryptographically verified exact registered match."
        else:
            result["verdict_summary"] = "Exact file hash matched, but Ed25519 claim signature failed verification."
        return result

    reuse = matching_service.check_file_reuse(
        db=db,
        file_bytes=file_bytes,
        filename=filename or "verify_file",
        mime_type=mime_type,
        threshold=0.45,
    )
    if reuse.total_candidates_found > 0:
        masked_matches = []
        for m in reuse.matches:
            item = m.model_dump()
            item["registering_account"] = _mask_email(item.get("registering_account", ""))
            masked_matches.append(item)
        result["perceptual_matches"] = masked_matches
        top = reuse.matches[0]
        result["verdict_summary"] = (
            f"Possible reuse of registered work {top.matching_asset_uuid} "
            f"({top.similarity_score * 100:.1f}% similarity via {top.matching_technique})."
        )

    return result


def _build_uuid_payload(db: Session, asset_uuid: str) -> Dict[str, Any]:
    asset = db.query(Asset).filter(Asset.asset_uuid == asset_uuid.strip()).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset UUID not found in VERITY registry.")

    owner = db.query(User).filter(User.id == asset.owner_id).first()
    owner_email = owner.email if owner else ""

    latest_ver = (
        db.query(AssetVersion)
        .filter(AssetVersion.asset_id == asset.id)
        .order_by(AssetVersion.version_number.desc())
        .first()
    )

    bc = (
        db.query(BlockchainRecord)
        .filter(BlockchainRecord.asset_version_id == latest_ver.id)
        .first()
        if latest_ver
        else None
    )
    bc_check = blockchain_service.verify_commitment_independently(db, bc.commitment) if bc else None

    claims = db.query(AuthorshipClaim).filter(AuthorshipClaim.asset_id == asset.id).all()
    verified_claims = []
    for c in claims:
        sig_ok = verify_authorship_claim(asset, c, owner_email)
        verified_claims.append({
            "claim_type": c.claim_type,
            "statement": c.claim_statement,
            "public_key": c.public_key,
            "signature": c.signature,
            "timestamp": c.claim_timestamp,
            "signature_status": "VALID" if sig_ok else "INVALID (TAMPERED)",
        })

    return {
        "asset_uuid": asset.asset_uuid,
        "filename": asset.filename,
        "mime_type": asset.mime_type,
        "original_sha256": asset.original_sha256,
        "registration_status": asset.registration_status,
        "registered_at": asset.created_at,
        "version_count": len(asset.versions),
        "claims": verified_claims,
        "blockchain_record": {
            "network": bc.network,
            "contract": bc.contract_address,
            "tx_hash": bc.transaction_hash,
            "commitment": bc.commitment,
            "block_number": bc.block_number,
            "merkle_root": bc_check.merkle_root if bc_check else None,
            "verified": bc_check.verified if bc_check else False,
            "status": bc.confirmation_status,
        } if bc else None,
        "disclaimer": (
            "Registration records the submitter's statement of claim and timestamped fingerprint. "
            "It does not independently establish definitive legal ownership."
        ),
    }


@router.post("/file")
async def verify_uploaded_file_provenance(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Public 360-degree provenance verification for any uploaded file."""
    file_bytes = await file.read()
    return _verify_bytes_payload(db, file_bytes, file.filename or "verify_file")


@router.post("/file/pdf")
async def download_file_verification_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Generate and stream a PDF Provenance & Copy Verification Report for an uploaded file."""
    file_bytes = await file.read()
    verify_data = _verify_bytes_payload(db, file_bytes, file.filename or "verify_file")
    pdf_bytes = report_generator.generate_verification_report(verify_data)
    safe_tag = (verify_data.get("sha256") or "report")[:8]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="VERITY_Verification_Report_{safe_tag}.pdf"'},
    )


@router.get("/{asset_uuid}")
def get_public_verification_by_uuid(asset_uuid: str, db: Session = Depends(get_db)):
    """Public verification lookup by VERITY asset UUID (e.g. VERITY-ASSET-XXXX)."""
    return _build_uuid_payload(db, asset_uuid)


@router.get("/{asset_uuid}/pdf")
def download_uuid_verification_pdf(asset_uuid: str, db: Session = Depends(get_db)):
    """Generate and stream a PDF Provenance Certificate for a VERITY asset UUID."""
    verify_data = _build_uuid_payload(db, asset_uuid)
    pdf_bytes = report_generator.generate_verification_report(verify_data)
    clean_uuid = verify_data["asset_uuid"]
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="VERITY_Provenance_{clean_uuid}.pdf"'},
    )
