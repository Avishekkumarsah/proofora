from fastapi import APIRouter, UploadFile, File
from app.core.media_utils import validate_file_content
from app.services.matching_service import matching_service

router = APIRouter(prefix="/matches", tags=["Side-by-Side Media Comparison"])


@router.post("/compare")
async def compare_two_files_endpoint(
    file_a: UploadFile = File(...),
    file_b: UploadFile = File(...),
):
    """
    Directly compare two uploaded files side-by-side.
    Returns SHA-256 differences, perceptual hamming distance, or document lexical overlap.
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
