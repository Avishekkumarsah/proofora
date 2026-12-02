import html
import json
import re
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.models.analysis import AnalysisJob
from app.services.auth_service import get_optional_current_user
from app.core.media_utils import validate_file_content
from app.services.url_fetcher import _safe_fetch_url
from app.fingerprinting.engine import extract_text_from_bytes
from app.forensics.image_analyzer import image_analyzer
from app.forensics.video_analyzer import video_analyzer
from app.ml.text_detector import text_analyzer
from app.reports.generator import report_generator

router = APIRouter(prefix="/media", tags=["AI Content Detection & Forensics"])


class TextAnalyzeRequest(BaseModel):
    text: str = Field(min_length=20, max_length=150000)
    title: Optional[str] = "Pasted Text"


class UrlAnalyzeRequest(BaseModel):
    url: str = Field(min_length=8, max_length=2000)


def _extract_html_readable_text(raw_html: str) -> str:
    cleaned = re.sub(r"(?is)<(script|style|noscript|svg).*?>.*?</\1>", " ", raw_html)
    paragraphs = re.findall(r"(?is)<(?:p|h1|h2|h3|article|li)[^>]*>(.*?)</(?:p|h1|h2|h3|article|li)>", cleaned)
    source = " ".join(paragraphs) if paragraphs else re.sub(r"(?is)<[^>]+>", " ", cleaned)
    unescaped = html.unescape(re.sub(r"(?is)<[^>]+>", " ", source))
    return re.sub(r"\s+", " ", unescaped).strip()


@router.post("/analyze")
async def analyze_media_file(
    file: UploadFile = File(...),
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Execute AI detection on an uploaded image (PNG, JPEG, WEBP, GIF, BMP, TIFF),
    video (MP4, MOV, WEBM, AVI, MKV), or document (PDF, DOCX, TXT).
    Works with or without authentication.
    """
    file_bytes = await file.read()
    mime_type, category = validate_file_content(file_bytes, file.filename or "media")

    job_type = (
        "ai_image_forensics" if category == "image"
        else "video_forensics" if category == "video"
        else "ai_text_forensics"
    )
    job = AnalysisJob(
        user_id=current_user.id if current_user else None,
        filename=file.filename or "Analyzed Content",
        job_type=job_type,
        status="processing",
        model_version=image_analyzer.model_version
    )
    db.add(job)
    db.flush()

    try:
        if category == "image":
            result = image_analyzer.analyze(file_bytes, file.filename or "image.jpg")
        elif category == "video":
            result = video_analyzer.analyze(file_bytes, file.filename or "video.mp4")
        elif category == "document":
            extracted_text = extract_text_from_bytes(file_bytes, mime_type)
            if not extracted_text or len(extracted_text.strip()) < 20:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Could not extract enough readable text from this document for AI text analysis (minimum ~20 characters)."
                )
            result = text_analyzer.analyze(extracted_text)
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported content category '{category}'."
            )

        job.result = result.model_dump_json()
        job.model_version = getattr(result, "ml_model_used", None) or image_analyzer.model_version
        job.status = "completed"
        job.completed_at = datetime.now(timezone.utc)
        db.commit()
        return {
            "job_id": job.id,
            "status": job.status,
            "category": category,
            "filename": job.filename,
            "result": result
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as e:
        job.status = "failed"
        job.error_message = str(e)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Analysis pipeline error: {str(e)}"
        )


@router.post("/analyze-text")
def analyze_raw_text(
    req: TextAnalyzeRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Detect whether pasted text is AI-generated or human-written."""
    job = AnalysisJob(
        user_id=current_user.id if current_user else None,
        filename=req.title or "Pasted Text",
        job_type="ai_text_forensics",
        status="processing",
        model_version="2.0.0"
    )
    db.add(job)
    db.flush()

    result = text_analyzer.analyze(req.text)
    job.result = result.model_dump_json()
    job.model_version = result.ml_model_used or "StylometricBurstinessAnalyzer"
    job.status = "completed"
    job.completed_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "job_id": job.id,
        "status": job.status,
        "category": "document",
        "filename": job.filename,
        "result": result
    }


@router.post("/analyze-url")
def analyze_public_url(
    req: UrlAnalyzeRequest,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """
    Fetch an image, video, PDF, or webpage article from any public URL (with SSRF defense)
    and detect whether it is AI-generated.
    """
    headers = {
        "User-Agent": "VERITY-AI-Detector/2.0 (+https://verity-provenance.org)"
    }
    file_bytes, mime_type, err_status, err_msg = _safe_fetch_url(
        req.url.strip(),
        headers=headers,
        max_bytes=settings.MAX_UPLOAD_SIZE_BYTES
    )
    if err_status is not None or file_bytes is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=err_msg or f"Could not retrieve URL ({err_status})."
        )

    lower_mime = mime_type.lower()
    url_name = req.url.split("?")[0].rstrip("/").split("/")[-1] or "remote_url"

    if "html" in lower_mime:
        extracted = _extract_html_readable_text(file_bytes.decode("utf-8", errors="ignore"))
        if len(extracted) < 40:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Webpage did not contain enough readable article text to analyze. If this is an image/video page, paste the direct media URL."
            )
        category = "document"
        result = text_analyzer.analyze(extracted)
        job_type = "ai_text_forensics"
    else:
        guessed_ext = ""
        if "image/" in lower_mime and "." not in url_name:
            guessed_ext = "." + lower_mime.split("/")[-1].split(";")[0]
        elif "video/" in lower_mime and "." not in url_name:
            guessed_ext = ".mp4"
        elif "pdf" in lower_mime and "." not in url_name:
            guessed_ext = ".pdf"
        elif "text/plain" in lower_mime and "." not in url_name:
            guessed_ext = ".txt"

        validated_mime, category = validate_file_content(file_bytes, url_name + guessed_ext)
        if category == "image":
            result = image_analyzer.analyze(file_bytes, url_name)
            job_type = "ai_image_forensics"
        elif category == "video":
            result = video_analyzer.analyze(file_bytes, url_name + (guessed_ext or ".mp4"))
            job_type = "video_forensics"
        else:
            extracted_text = extract_text_from_bytes(file_bytes, validated_mime)
            if len(extracted_text.strip()) < 20:
                raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient text in remote document.")
            result = text_analyzer.analyze(extracted_text)
            job_type = "ai_text_forensics"

    job = AnalysisJob(
        user_id=current_user.id if current_user else None,
        filename=req.url[:250],
        job_type=job_type,
        status="completed",
        model_version=getattr(result, "ml_model_used", None) or image_analyzer.model_version,
        result=result.model_dump_json(),
        completed_at=datetime.now(timezone.utc)
    )
    db.add(job)
    db.commit()

    return {
        "job_id": job.id,
        "status": job.status,
        "category": category,
        "filename": job.filename,
        "result": result
    }


@router.get("/analysis/{id}")
def get_analysis_result(
    id: str,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve forensic analysis job status and results."""
    job = db.query(AnalysisJob).filter(AnalysisJob.id == id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis job not found.")
    if job.user_id and (not current_user or (job.user_id != current_user.id and current_user.role != "admin")):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    parsed_result = json.loads(job.result) if job.result else None
    return {
        "id": job.id,
        "filename": job.filename,
        "job_type": job.job_type,
        "status": job.status,
        "model_version": job.model_version,
        "created_at": job.created_at,
        "completed_at": job.completed_at,
        "error_message": job.error_message,
        "result": parsed_result
    }


@router.get("/analysis")
def list_user_analyses(
    skip: int = 0,
    limit: int = 25,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """List forensic analyses for the signed-in user, or recent public checks when unauthenticated."""
    query = db.query(AnalysisJob)
    if current_user:
        query = query.filter((AnalysisJob.user_id == current_user.id) | (AnalysisJob.user_id.is_(None)))
    else:
        query = query.filter(AnalysisJob.user_id.is_(None))

    jobs = (
        query
        .order_by(AnalysisJob.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [
        {
            "id": j.id,
            "filename": j.filename,
            "job_type": j.job_type,
            "status": j.status,
            "created_at": j.created_at,
            "completed_at": j.completed_at,
            "result_preview": json.loads(j.result) if j.result else None
        }
        for j in jobs
    ]


@router.get("/analysis/{id}/pdf")
def download_forensic_pdf_report(
    id: str,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Generate and stream professional forensic PDF report."""
    job = db.query(AnalysisJob).filter(AnalysisJob.id == id).first()
    if not job or not job.result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis job or result not found.")
    if job.user_id and (not current_user or (job.user_id != current_user.id and current_user.role != "admin")):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    result_dict = json.loads(job.result)
    pdf_bytes = report_generator.generate_forensic_report(
        result_dict,
        filename=job.filename or "Analyzed Content"
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="VERITY_Forensic_Report_{job.id[:8]}.pdf"'}
    )


@router.delete("/analysis/{id}")
def delete_analysis_job(
    id: str,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: Session = Depends(get_db)
):
    """Delete an analysis history entry."""
    job = db.query(AnalysisJob).filter(AnalysisJob.id == id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis job not found.")
    if job.user_id and (not current_user or (job.user_id != current_user.id and current_user.role != "admin")):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    db.delete(job)
    db.commit()
    return {"message": "Analysis record deleted."}
