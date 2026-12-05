from typing import Optional
from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.media_utils import validate_file_content
from app.models.user import User
from app.schemas.matching import ReuseCheckResult
from app.services.auth_service import get_current_user
from app.services.matching_service import matching_service

router = APIRouter(prefix="/matches", tags=["Copy Search & Media Comparison"])


@router.post("/compare")
async def compare_two_files_endpoint(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
    _current_user: Optional[User] = Depends(get_current_user),
):
    """
    Directly compare two uploaded files side-by-side.
    Returns SHA-256 identity, perceptual Hamming distance, or hybrid lexical + semantic document similarity.
    """
    bytes_a = await file_a.read()
    bytes_b = await file_b.read()

    mime_a, _ = validate_file_content(bytes_a, file_a.filename or "file_a")
    mime_b, _ = validate_file_content(bytes_b, file_b.filename or "file_b")

    return matching_service.compare_two_files(
        file_a_bytes=bytes_a,
        filename_a=file_a.filename or "file_a",
        mime_a=mime_a,
        file_b_bytes=bytes_b,
        filename_b=file_b.filename or "file_b",
        mime_b=mime_b,
    )


@router.post("/check-reuse", response_model=ReuseCheckResult)
async def check_file_reuse_endpoint(
    file: UploadFile = File(...),
    threshold: float = Query(default=0.45, ge=0.1, le=1.0),
    _current_user: Optional[User] = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Search registered VERITY assets for exact SHA-256 duplicates or modified/cropped/reworded copies.
    """
    file_bytes = await file.read()
    mime_type, _ = validate_file_content(file_bytes, file.filename or "candidate")
    return matching_service.check_file_reuse(
        db=db,
        file_bytes=file_bytes,
        filename=file.filename or "candidate",
        mime_type=mime_type,
        threshold=threshold,
    )
