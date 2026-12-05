import io
import os
import zipfile
from typing import Tuple
from fastapi import HTTPException, status
from app.core.config import settings

_EXECUTABLE_SIGNATURES = (
    (b"MZ", "Windows PE executable"),
    (b"\x7fELF", "Linux ELF executable"),
    (b"\xca\xfe\xba\xbe", "Mach-O universal binary"),
    (b"\xcf\xfa\xed\xfe", "Mach-O binary"),
    (b"#!/", "Shell script"),
)


def scan_file_safety(file_bytes: bytes, filename: str) -> None:
    """
    Scan uploaded payload for malware/executable signatures, active PDF scripts,
    and ZIP-bomb expansion anomalies inside OOXML containers.
    """
    header = file_bytes[:64]
    for sig, label in _EXECUTABLE_SIGNATURES:
        if header.startswith(sig):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Security check rejected file '{filename}': {label} payload detected.",
            )

    # Reject active JavaScript / Launch actions embedded inside PDF documents
    if header.startswith(b"%PDF-"):
        sample = file_bytes[:262144]
        if b"/JavaScript" in sample or b"/JS " in sample or b"/Launch" in sample:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Security check rejected PDF '{filename}': embedded active script or launch action detected.",
            )

    # Guard DOCX/ZIP containers against zip-bomb uncompressed expansion ratios
    if header.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(file_bytes)) as zf:
                total_uncompressed = sum(info.file_size for info in zf.infolist())
                if total_uncompressed > settings.MAX_UPLOAD_SIZE_BYTES * 2 or (
                    len(file_bytes) > 0 and total_uncompressed / max(len(file_bytes), 1) > 100
                ):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Security check rejected archive '{filename}': abnormal compression ratio.",
                    )
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Malformed compressed document container '{filename}'.",
            )


def validate_file_content(file_bytes: bytes, filename: str) -> Tuple[str, str]:
    """
    Validate uploaded file using size checks, safety/malware heuristics,
    magic byte signatures, and safe naming.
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

    scan_file_safety(file_bytes, filename)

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
