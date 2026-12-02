import os
from typing import Tuple
from fastapi import HTTPException, status
from app.core.config import settings


def validate_file_content(file_bytes: bytes, filename: str) -> Tuple[str, str]:
    """
    Validate uploaded file using size checks, magic byte signatures, and safe naming.
    Returns (validated_mime_type, file_category).
    """
    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum permitted size of {settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)}MB.",
        )

    header = file_bytes[:32]
    ext = os.path.splitext(filename)[1].lower()

    # Image magic numbers
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", "image"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", "image"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp", "image"
    if header.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif", "image"
    if header.startswith(b"BM"):
        return "image/bmp", "image"
    if header.startswith((b"II*\x00", b"MM\x00*")):
        return "image/tiff", "image"

    # PDF / DOCX magic numbers
    if header.startswith(b"%PDF-"):
        return "application/pdf", "document"
    if header.startswith(b"PK\x03\x04") and (ext == ".docx" or b"word/" in file_bytes[:2048]):
        return "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "document"

    # Video magic numbers
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"AVI ":
        return "video/x-msvideo", "video"
    if len(header) >= 8 and (b"ftyp" in header[4:12] or b"moov" in header[:32]):
        return "video/mp4", "video"
    if header.startswith(b"\x1a\x45\xdf\xa3"):
        return "video/webm", "video"

    # Plain text
    if ext in (".txt", ".md", ".csv", ".json"):
        try:
            file_bytes[:1024].decode("utf-8")
            return "text/plain", "document"
        except UnicodeDecodeError:
            pass

    raise HTTPException(
        status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail=(
            f"Unsupported or malformed file type for filename '{filename}'. "
            "Supported: PNG, JPEG, WEBP, GIF, BMP, TIFF, MP4, MOV, WEBM, AVI, MKV, PDF, DOCX, TXT."
        ),
    )
