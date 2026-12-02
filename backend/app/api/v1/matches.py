from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.matching import MatchEvent
from app.models.asset import Asset
from app.schemas.matching import ReuseCheckResult, MatchItemResult
from app.services.auth_service import get_current_user
from app.services.asset_service import validate_file_content
from app.services.matching_service import matching_service

router = APIRouter(prefix="/matches", tags=["Content Matching & Reuse Detection"])


@router.post("/check", response_model=ReuseCheckResult)
async def check_content_reuse(
    file: UploadFile = File(...),
    threshold: float = Form(default=0.70),
    db: Session = Depends(get_db)
):
    """
    Check an uploaded candidate file against all registered assets.
    Detects bit-level SHA-256 exact copies, perceptual image variations, and document n-gram overlaps.
    """
    file_bytes = await file.read()
    mime_type, _ = validate_file_content(file_bytes, file.filename or "candidate")

    result = matching_service.check_file_reuse(
        db=db,
        file_bytes=file_bytes,
        filename=file.filename or "candidate",
        mime_type=mime_type,
        threshold=threshold
    )
    return result


@router.post("/compare")
async def compare_two_files_endpoint(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...)
):
    """
    Directly compare two uploaded files side-by-side.
    Returns SHA-256 differences, perceptual hamming distance, or document lexical overlap.
    """
    bytes_a = await file_a.read()
    bytes_b = await file_b.read()

    mime_a, _ = validate_file_content(bytes_a, file_a.filename or "file_a")
    mime_b, _ = validate_file_content(bytes_b, file_b.filename or "file_b")

    comparison = matching_service.compare_two_files(
        file_a_bytes=bytes_a,
        filename_a=file_a.filename or "file_a",
        mime_a=mime_a,
        file_b_bytes=bytes_b,
        filename_b=file_b.filename or "file_b",
        mime_b=mime_b
    )
    return comparison


@router.get("/events")
def list_user_match_events(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List match events detected on assets owned by current user."""
    user_asset_ids = [a.id for a in db.query(Asset.id).filter(Asset.owner_id == current_user.id).all()]
    events = (
        db.query(MatchEvent)
        .filter(MatchEvent.asset_id.in_(user_asset_ids))
        .order_by(MatchEvent.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return events

