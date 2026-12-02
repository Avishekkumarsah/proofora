import io
import json
import secrets
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Response, status
from sqlalchemy.orm import Session
from PIL import Image
from app.core.database import get_db
from app.models.user import User
from app.models.asset import Asset, AssetVersion
from app.models.watermark import Watermark
from app.models.audit import AuditLog
from app.schemas.watermark import (
    WatermarkEmbedRequest,
    WatermarkEmbedResponse,
    WatermarkDetectResult
)
from app.services.auth_service import get_current_user
from app.services.asset_service import validate_file_content
from app.storage.service import storage_service
from app.watermarking.engine import watermark_engine
from app.watermarking.document_video import add_video_watermark, add_pdf_provenance_watermark

router = APIRouter(prefix="/protection", tags=["Watermarking & Content Protection"])


@router.post("/watermark", response_model=WatermarkEmbedResponse)
def embed_watermark_endpoint(
    req: WatermarkEmbedRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Embed visible, invisible (DCT frequency domain), or combined watermark into an asset.
    Stores the protected derivative and registers the watermark commitment.
    """
    asset = db.query(Asset).filter(Asset.id == req.asset_id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    if asset.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this asset.")

    latest_version = (
        db.query(AssetVersion)
        .filter(AssetVersion.asset_id == asset.id)
        .order_by(AssetVersion.version_number.desc())
        .first()
    )
    if not latest_version:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Asset has no recorded versions.")

    raw_bytes = storage_service.get_bytes(latest_version.storage_key)
    watermark_code = f"VERITY-WM-{secrets.token_hex(4).upper()}"
    watermarked_bytes = raw_bytes
    mime_type = asset.mime_type
    download_ext = ".png"

    if "image" in mime_type:
        img = Image.open(io.BytesIO(raw_bytes))
        # Embed DCT invisible watermark
        if req.algorithm in ["dct_frequency", "combined"]:
            img = watermark_engine.embed_dct_watermark(img, asset.asset_uuid)
        # Embed visible watermark if requested
        if req.algorithm in ["visible_overlay", "combined"]:
            img = watermark_engine.embed_visible_watermark(
                image=img,
                text=req.visible_text or f"VERITY • {asset.asset_uuid}",
                opacity=req.visible_opacity or 0.35,
                position=req.visible_position or "bottom_right",
                color_hex=req.visible_color or "#00E5FF"
            )
        out_buf = io.BytesIO()
        img.save(out_buf, "PNG")
        watermarked_bytes = out_buf.getvalue()
        download_ext = ".png"

    elif "video" in mime_type:
        watermarked_bytes = add_video_watermark(
            raw_bytes,
            watermark_text=req.visible_text or f"VERITY PROTECTED • {asset.asset_uuid}"
        )
        download_ext = ".mp4"

    elif "pdf" in mime_type:
        watermarked_bytes = add_pdf_provenance_watermark(
            raw_bytes,
            watermark_text=req.visible_text or f"VERITY REGISTERED: {asset.asset_uuid}"
        )
        download_ext = ".pdf"

    # Save to storage
    out_filename = f"watermarked_{asset.asset_uuid}{download_ext}"
    wm_storage_key, wm_sha256, wm_size = storage_service.save_bytes(
        watermarked_bytes,
        out_filename,
        subfolder="watermarked"
    )

    payload_info = {
        "watermark_code": watermark_code,
        "asset_uuid": asset.asset_uuid,
        "algorithm": req.algorithm,
        "visible_text": req.visible_text,
        "embedded_at": datetime.now(timezone.utc).isoformat()
    }

    wm_record = Watermark(
        asset_version_id=latest_version.id,
        watermark_id=watermark_code,
        algorithm=req.algorithm,
        algorithm_version="1.0.0",
        payload_hash=wm_sha256,
        payload_data=json.dumps(payload_info),
        storage_key=wm_storage_key,
        status="active"
    )
    db.add(wm_record)

    audit = AuditLog(
        user_id=current_user.id,
        event_type="watermark_embedded",
        entity_type="watermark",
        entity_id=wm_record.id,
        event_metadata=json.dumps({"watermark_id": watermark_code, "asset_uuid": asset.asset_uuid})
    )
    db.add(audit)
    db.commit()
    db.refresh(wm_record)

    return WatermarkEmbedResponse(
        watermark_id=watermark_code,
        asset_id=asset.id,
        version_id=latest_version.id,
        algorithm=req.algorithm,
        algorithm_version="1.0.0",
        payload_hash=wm_sha256,
        watermarked_storage_key=wm_storage_key,
        download_filename=out_filename,
        created_at=wm_record.created_at,
        message="Watermark successfully generated and embedded into asset."
    )


@router.post("/detect", response_model=WatermarkDetectResult)
async def detect_watermark_endpoint(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Inspect an uploaded file for embedded VERITY invisible DCT watermarks,
    LSB steganography, or registered file hashes.
    """
    file_bytes = await file.read()
    mime_type, _ = validate_file_content(file_bytes, file.filename or "candidate")

    detected = False
    detected_algo = None
    extracted_id = None
    resolved_asset = None
    confidence = 0.0

    if "image" in mime_type:
        try:
            img = Image.open(io.BytesIO(file_bytes))
            # 1. Check DCT invisible watermark
            dct_result = watermark_engine.extract_dct_watermark(img)
            if dct_result and "VERITY" in dct_result:
                detected = True
                detected_algo = "dct_frequency"
                extracted_id = dct_result
                confidence = 0.95

            # 2. Check LSB steganography if DCT was negative
            if not detected:
                steg_result = watermark_engine.extract_lsb_steganography(img)
                if steg_result:
                    detected = True
                    detected_algo = "lsb_steganography"
                    extracted_id = steg_result
                    confidence = 0.90
        except Exception:
            pass

    # Resolve registered asset if extracted_id matches an asset_uuid
    if extracted_id:
        resolved_asset = db.query(Asset).filter(Asset.asset_uuid == extracted_id.strip()).first()
        if not resolved_asset:
            # Check if extracted_id is a watermark code
            wm_entry = db.query(Watermark).filter(Watermark.watermark_id == extracted_id.strip()).first()
            if wm_entry and wm_entry.version:
                resolved_asset = wm_entry.version.asset

    return WatermarkDetectResult(
        watermark_detected=detected,
        algorithm_identified=detected_algo,
        extracted_identifier=extracted_id,
        payload_verified=(resolved_asset is not None),
        resolved_asset_id=resolved_asset.id if resolved_asset else None,
        resolved_asset_uuid=resolved_asset.asset_uuid if resolved_asset else None,
        confidence_score=confidence,
        detection_details={
            "filename": file.filename,
            "mime_type": mime_type,
            "resolved_match": resolved_asset.filename if resolved_asset else None
        },
        timestamp=datetime.now(timezone.utc)
    )


@router.get("/watermarked/{watermark_id}/download")
def download_watermarked_asset(
    watermark_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Download watermarked file copy."""
    wm = db.query(Watermark).filter(Watermark.watermark_id == watermark_id).first()
    if not wm:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Watermark record not found.")

    file_bytes = storage_service.get_bytes(wm.storage_key)
    return Response(
        content=file_bytes,
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="verity_{watermark_id}.png"'}
    )

