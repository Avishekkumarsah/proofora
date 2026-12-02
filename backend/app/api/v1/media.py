import json
from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Response, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.analysis import AnalysisJob
from app.services.auth_service import get_current_user
from app.services.asset_service import validate_file_content
from app.forensics.image_analyzer import image_analyzer
from app.forensics.video_analyzer import video_analyzer
from app.reports.generator import report_generator

router = APIRouter(prefix="/media", tags=["Media Authenticity & Forensics"])


@router.post("/analyze")
async def analyze_media_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Execute AI forensic analysis on image (PNG, JPEG, WEBP) or video (MP4, MOV, WEBM).
    Validates file signatures, runs ELA, frequency domain FFT, metadata inspection, and calibrated detector.
    """
    file_bytes = await file.read()
    mime_type, category = validate_file_content(file_bytes, file.filename or "media")

    job = AnalysisJob(
        user_id=current_user.id,
        job_type="ai_image_forensics" if category == "image" else "video_forensics",
        status="processing",
        model_version=image_analyzer.model_version
    )
    db.add(job)
    db.flush()

    try:
        if category == "image":
            result = image_analyzer.analyze(file_bytes, file.filename or "image.jpg")
            job.result = result.model_dump_json()
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
            return {
                "job_id": job.id,
                "status": job.status,
                "category": "image",
                "result": result
            }
        elif category == "video":
            result = video_analyzer.analyze(file_bytes, file.filename or "video.mp4")
            job.result = result.model_dump_json()
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
            db.commit()
            return {
                "job_id": job.id,
                "status": job.status,
                "category": "video",
                "result": result
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Forensic authenticity analysis is only available for images and videos, not {category}."
            )
    except Exception as e:
        job.status = "failed"
        job.error_message = str(e)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Analysis pipeline error: {str(e)}"
        )


@router.get("/analysis/{id}")
def get_analysis_result(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Retrieve forensic analysis job status and results."""
    job = db.query(AnalysisJob).filter(AnalysisJob.id == id).first()
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis job not found.")
    if job.user_id and job.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    parsed_result = json.loads(job.result) if job.result else None
    return {
        "id": job.id,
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
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List forensic analyses submitted by the current user."""
    jobs = (
        db.query(AnalysisJob)
        .filter(AnalysisJob.user_id == current_user.id)
        .order_by(AnalysisJob.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    results = []
    for j in jobs:
        results.append({
            "id": j.id,
            "job_type": j.job_type,
            "status": j.status,
            "created_at": j.created_at,
            "completed_at": j.completed_at,
            "result_preview": json.loads(j.result) if j.result else None
        })
    return results


@router.get("/analysis/{id}/pdf")
def download_forensic_pdf_report(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Generate and stream professional forensic PDF report."""
    job = db.query(AnalysisJob).filter(AnalysisJob.id == id).first()
    if not job or not job.result:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Analysis job or result not found.")
    if job.user_id and job.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    result_dict = json.loads(job.result)
    pdf_bytes = report_generator.generate_forensic_report(result_dict, filename="Analyzed Media")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="VERITY_Forensic_Report_{job.id[:8]}.pdf"'}
    )

