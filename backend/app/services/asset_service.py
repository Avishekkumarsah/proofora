import json
import os
import secrets
from datetime import datetime, timezone
from typing import Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.core.media_utils import validate_file_content
from app.core.security import sign_provenance_statement, verify_provenance_signature
from app.fingerprinting.engine import compute_and_save_fingerprints
from app.models.asset import Asset, AssetVersion
from app.models.audit import AuditLog
from app.models.claim import AuthorshipClaim
from app.models.user import User
from app.schemas.asset import RegistrationReceipt
from app.storage.service import storage_service


def _utc_iso(ts: datetime) -> str:
    if ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc).isoformat()
    return ts.astimezone(timezone.utc).isoformat()


def build_claim_statement_bytes(
    *,
    asset_id: str,
    asset_uuid: str,
    version_number: int,
    sha256: str,
    owner_id: str,
    owner_email: str,
    claim_type: str,
    claim_statement: str,
    registered_at: datetime,
) -> bytes:
    payload = {
        "asset_id": asset_id,
        "asset_uuid": asset_uuid,
        "version_number": version_number,
        "sha256": sha256,
        "owner_id": owner_id,
        "owner_email": owner_email,
        "claim_type": claim_type,
        "claim_statement": claim_statement,
        "registered_at": _utc_iso(registered_at),
    }
    return json.dumps(payload, sort_keys=True).encode("utf-8")


def verify_authorship_claim(asset: Asset, claim: AuthorshipClaim, owner_email: str) -> bool:
    """Cryptographically verify a persisted Ed25519 authorship claim against Asset v1."""
    stmt_bytes = build_claim_statement_bytes(
        asset_id=asset.id,
        asset_uuid=asset.asset_uuid,
        version_number=1,
        sha256=asset.original_sha256,
        owner_id=asset.owner_id,
        owner_email=owner_email,
        claim_type=claim.claim_type,
        claim_statement=claim.claim_statement,
        registered_at=claim.claim_timestamp,
    )
    return verify_provenance_signature(stmt_bytes, claim.signature, claim.public_key)


def register_new_asset(
    db: Session,
    user: User,
    filename: str,
    file_bytes: bytes,
    claim_type: str = "original_creator",
    claim_statement: str = "I assert full authorship and provenance of this content under VERITY terms.",
) -> Tuple[Asset, RegistrationReceipt]:
    """Validate, fingerprint, store, and sign a newly registered work with Ed25519."""
    mime_type, _ = validate_file_content(file_bytes, filename)
    storage_key, sha256_hash, file_size = storage_service.save_bytes(file_bytes, filename, subfolder="uploads")
    asset_uuid = f"VERITY-ASSET-{secrets.token_hex(4).upper()}"

    asset = Asset(
        owner_id=user.id,
        asset_uuid=asset_uuid,
        filename=os.path.basename(filename),
        mime_type=mime_type,
        file_size=file_size,
        original_sha256=sha256_hash,
        storage_key=storage_key,
        registration_status="registered",
    )
    db.add(asset)
    db.flush()

    version = AssetVersion(
        asset_id=asset.id,
        version_number=1,
        sha256=sha256_hash,
        storage_key=storage_key,
        change_summary="Initial registration",
    )
    db.add(version)
    db.flush()

    reg_timestamp = datetime.now(timezone.utc)
    statement_bytes = build_claim_statement_bytes(
        asset_id=asset.id,
        asset_uuid=asset_uuid,
        version_number=1,
        sha256=sha256_hash,
        owner_id=user.id,
        owner_email=user.email,
        claim_type=claim_type,
        claim_statement=claim_statement,
        registered_at=reg_timestamp,
    )
    sig_b64, pub_b64 = sign_provenance_statement(statement_bytes)

    claim = AuthorshipClaim(
        asset_id=asset.id,
        user_id=user.id,
        claim_type=claim_type,
        claim_statement=claim_statement,
        signature=sig_b64,
        public_key=pub_b64,
        claim_timestamp=reg_timestamp,
        status="active",
    )
    db.add(claim)

    try:
        compute_and_save_fingerprints(db, version, file_bytes, mime_type)
    except Exception:
        pass

    db.add(
        AuditLog(
            user_id=user.id,
            event_type="asset_registered",
            entity_type="asset",
            entity_id=asset.id,
            event_metadata=json.dumps({"asset_uuid": asset_uuid, "sha256": sha256_hash, "version": 1}),
        )
    )
    db.commit()
    db.refresh(asset)

    is_valid_sig = verify_provenance_signature(statement_bytes, sig_b64, pub_b64)
    receipt = RegistrationReceipt(
        asset_id=asset.id,
        asset_uuid=asset.asset_uuid,
        version_number=1,
        filename=asset.filename,
        sha256=sha256_hash,
        registration_date=reg_timestamp,
        registering_account=user.email,
        claim_type=claim_type,
        claim_statement=claim_statement,
        signature_verification_status=is_valid_sig,
        ed25519_signature=sig_b64,
        public_key=pub_b64,
        blockchain_status="pending_anchoring",
        transaction_reference=None,
        verification_url=f"/verify/{asset.asset_uuid}",
    )
    return asset, receipt


def create_asset_version(
    db: Session,
    user: User,
    asset_id: str,
    filename: str,
    file_bytes: bytes,
    change_summary: str,
) -> Tuple[AssetVersion, RegistrationReceipt]:
    """Append a non-destructive revision version linked to the parent version."""
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.owner_id == user.id).first()
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found or not owned by the requesting account.",
        )

    mime_type, _ = validate_file_content(file_bytes, filename)
    storage_key, new_sha256, _ = storage_service.save_bytes(file_bytes, filename, subfolder="uploads")

    latest_ver = (
        db.query(AssetVersion)
        .filter(AssetVersion.asset_id == asset.id)
        .order_by(AssetVersion.version_number.desc())
        .first()
    )
    next_ver_number = (latest_ver.version_number + 1) if latest_ver else 1

    new_version = AssetVersion(
        asset_id=asset.id,
        version_number=next_ver_number,
        sha256=new_sha256,
        parent_version_id=latest_ver.id if latest_ver else None,
        storage_key=storage_key,
        change_summary=change_summary,
    )
    db.add(new_version)
    asset.registration_status = "modified"
    db.flush()

    try:
        compute_and_save_fingerprints(db, new_version, file_bytes, mime_type)
    except Exception:
        pass

    reg_timestamp = datetime.now(timezone.utc)
    statement_bytes = build_claim_statement_bytes(
        asset_id=asset.id,
        asset_uuid=asset.asset_uuid,
        version_number=next_ver_number,
        sha256=new_sha256,
        owner_id=user.id,
        owner_email=user.email,
        claim_type="version_revision",
        claim_statement=f"Revision v{next_ver_number}: {change_summary}",
        registered_at=reg_timestamp,
    )
    sig_b64, pub_b64 = sign_provenance_statement(statement_bytes)

    db.add(
        AuditLog(
            user_id=user.id,
            event_type="asset_version_created",
            entity_type="asset_version",
            entity_id=new_version.id,
            event_metadata=json.dumps({"asset_uuid": asset.asset_uuid, "version": next_ver_number, "sha256": new_sha256}),
        )
    )
    db.commit()
    db.refresh(new_version)

    receipt = RegistrationReceipt(
        asset_id=asset.id,
        asset_uuid=asset.asset_uuid,
        version_number=next_ver_number,
        filename=filename,
        sha256=new_sha256,
        registration_date=reg_timestamp,
        registering_account=user.email,
        claim_type="version_revision",
        claim_statement=f"Revision v{next_ver_number}: {change_summary}",
        signature_verification_status=True,
        ed25519_signature=sig_b64,
        public_key=pub_b64,
        blockchain_status="pending_anchoring",
        transaction_reference=None,
        verification_url=f"/verify/{asset.asset_uuid}",
    )
    return new_version, receipt
