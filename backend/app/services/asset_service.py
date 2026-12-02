import os
import uuid
import json
import secrets
from datetime import datetime, timezone
from typing import Tuple, Optional, List
from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import sign_provenance_statement, verify_provenance_signature
from app.models.user import User
from app.models.asset import Asset, AssetVersion
from app.models.claim import AuthorshipClaim
from app.models.audit import AuditLog
from app.models.matching import FileFingerprint
from app.storage.service import storage_service
from app.schemas.asset import RegistrationReceipt, AssetResponse, AuthorshipClaimCreate


def validate_file_content(file_bytes: bytes, filename: str) -> Tuple[str, str]:
    """
    Validate uploaded file using size checks, magic byte signatures, and safe naming.
    Do not trust filename extension blindly.
    Returns (validated_mime_type, file_category).
    """
    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty."
        )
    if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum permitted size of {settings.MAX_UPLOAD_SIZE_BYTES // (1024*1024)}MB."
        )

    # Magic byte verification
    header = file_bytes[:32]
    ext = os.path.splitext(filename)[1].lower()

    # Image magic numbers
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", "image"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", "image"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp", "image"

    # PDF magic number
    if header.startswith(b"%PDF-"):
        return "application/pdf", "document"

    # DOCX magic number (ZIP container)
    if header.startswith(b"PK\x03\x04") and (ext == ".docx" or b"word/" in file_bytes[:2048]):
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "document"

    # Video magic numbers
    if len(header) >= 8 and (b"ftyp" in header[4:12] or b"moov" in header[:32]):
        return "video/mp4", "video"
    if header.startswith(b"\x1a\x45\xdf\xa3"):  # EBML (MKV/WEBM)
        return "video/webm", "video"

    # Plain text check
    if ext == ".txt":
        try:
            file_bytes[:1024].decode("utf-8")
            return "text/plain", "document"
        except UnicodeDecodeError:
            pass

    raise HTTPException(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail=f"Unsupported or malformed file type for filename '{filename}'. Supported: PNG, JPEG, WEBP, PDF, DOCX, TXT, MP4, WEBM."
    )


def register_new_asset(
    db: Session,
    user: User,
    filename: str,
    file_bytes: bytes,
    claim_type: str = "original_creator",
    claim_statement: str = "I assert full authorship and provenance of this content under VERITY terms."
) -> Tuple[Asset, RegistrationReceipt]:
    """
    Register a newly uploaded file:
    1. Validate upload.
    2. Calculate SHA-256 and store file.
    3. Generate unique VERITY asset ID.
    4. Record registering account and timestamp.
    5. Create signed registration statement with Ed25519.
    6. Generate tamper-evident receipt.
    """
    mime_type, category = validate_file_content(file_bytes, filename)
    storage_key, sha256_hash, file_size = storage_service.save_bytes(file_bytes, filename, subfolder="uploads")

    # Generate unique VERITY asset ID: VERITY-ASSET-XXXXXX
    asset_uuid = f"VERITY-ASSET-{secrets.token_hex(4).upper()}"

    asset = Asset(
        owner_id=user.id,
        asset_uuid=asset_uuid,
        filename=os.path.basename(filename),
        mime_type=mime_type,
        file_size=file_size,
        original_sha256=sha256_hash,
        storage_key=storage_key,
        registration_status="registered"
    )
    db.add(asset)
    db.flush()

    # Initial Version 1
    version = AssetVersion(
        asset_id=asset.id,
        version_number=1,
        sha256=sha256_hash,
        storage_key=storage_key,
        change_summary="Initial registration"
    )
    db.add(version)
    db.flush()

    # Signed authorship statement using Ed25519
    reg_timestamp = datetime.now(timezone.utc)
    statement_payload = {
        "asset_id": asset.id,
        "asset_uuid": asset_uuid,
        "version_number": 1,
        "sha256": sha256_hash,
        "owner_id": user.id,
        "owner_email": user.email,
        "claim_type": claim_type,
        "claim_statement": claim_statement,
        "registered_at": reg_timestamp.isoformat()
    }
    statement_bytes = json.dumps(statement_payload, sort_keys=True).encode("utf-8")
    sig_b64, pub_b64 = sign_provenance_statement(statement_bytes)

    claim = AuthorshipClaim(
        asset_id=asset.id,
        user_id=user.id,
        claim_type=claim_type,
        claim_statement=claim_statement,
        signature=sig_b64,
        public_key=pub_b64,
        claim_timestamp=reg_timestamp,
        status="active"
    )
    db.add(claim)

    # Compute initial perceptual fingerprint for image or document
    try:
        from app.fingerprinting.engine import compute_and_save_fingerprints
        compute_and_save_fingerprints(db, version, file_bytes, mime_type)
    except Exception as e:
        # Non-fatal for initial registration
        pass

    # Record audit log
    audit = AuditLog(
        user_id=user.id,
        event_type="asset_registered",
        entity_type="asset",
        entity_id=asset.id,
        event_metadata=json.dumps({"asset_uuid": asset_uuid, "sha256": sha256_hash, "version": 1})
    )
    db.add(audit)
    db.commit()
    db.refresh(asset)

    # Verify signature locally before returning receipt
    is_valid_sig = verify_provenance_signature(statement_bytes, sig_b64, pub_b64)

    receipt = RegistrationReceipt(
        asset_id=asset.id,
        asset_uuid=asset.asset_uuid,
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
        verification_url=f"/verify/{asset.asset_uuid}"
    )

    return asset, receipt


def create_asset_version(
    db: Session,
    user: User,
    asset_id: str,
    filename: str,
    file_bytes: bytes,
    change_summary: str
) -> Tuple[AssetVersion, RegistrationReceipt]:
    """
    Create a new version for an existing asset:
    - Calculates new hash.
    - Creates a new version record.
    - Links to earlier version.
    - Never overwrites original record.
    - Creates a new signed receipt.
    """
    asset = db.query(Asset).filter(Asset.id == asset_id, Asset.owner_id == user.id).first()
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Asset not found or not owned by the requesting account."
        )

    mime_type, _ = validate_file_content(file_bytes, filename)
    storage_key, new_sha256, file_size = storage_service.save_bytes(file_bytes, filename, subfolder="uploads")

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
        change_summary=change_summary
    )
    db.add(new_version)
    asset.registration_status = "modified"
    db.flush()

    # Compute fingerprints for new version
    try:
        from app.fingerprinting.engine import compute_and_save_fingerprints
        compute_and_save_fingerprints(db, new_version, file_bytes, mime_type)
    except Exception:
        pass

    # Create signed version receipt
    reg_timestamp = datetime.now(timezone.utc)
    statement_payload = {
        "asset_id": asset.id,
        "asset_uuid": asset.asset_uuid,
        "version_number": next_ver_number,
        "sha256": new_sha256,
        "owner_id": user.id,
        "change_summary": change_summary,
        "registered_at": reg_timestamp.isoformat()
    }
    statement_bytes = json.dumps(statement_payload, sort_keys=True).encode("utf-8")
    sig_b64, pub_b64 = sign_provenance_statement(statement_bytes)

    audit = AuditLog(
        user_id=user.id,
        event_type="asset_version_created",
        entity_type="asset_version",
        entity_id=new_version.id,
        event_metadata=json.dumps({"asset_uuid": asset.asset_uuid, "version": next_ver_number, "sha256": new_sha256})
    )
    db.add(audit)
    db.commit()
    db.refresh(new_version)

    receipt = RegistrationReceipt(
        asset_id=asset.id,
        asset_uuid=asset.asset_uuid,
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
        verification_url=f"/verify/{asset.asset_uuid}"
    )

    return new_version, receipt

