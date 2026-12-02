import time
import json
import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import SessionLocal
from app.models.analysis import AnalysisJob
from app.storage.service import storage_service
from app.forensics.image_analyzer import image_analyzer
from app.forensics.video_analyzer import video_analyzer

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("VerityWorker")


def process_analysis_job(job_id: str):
    """Worker task executing asynchronous media analysis."""
    db: Session = SessionLocal()
    try:
        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if not job or job.status != "pending":
            return

        job.status = "processing"
        db.commit()
        logger.info(f"Processing job {job.id} (type: {job.job_type})")

        # Resolve asset
        if not job.asset:
            job.status = "failed"
            job.error_message = "No asset associated with job."
            db.commit()
            return

        file_bytes = storage_service.get_bytes(job.asset.storage_key)

        if job.job_type == "ai_image_forensics":
            res = image_analyzer.analyze(file_bytes, job.asset.filename)
            job.result = res.model_dump_json()
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
        elif job.job_type == "video_forensics":
            res = video_analyzer.analyze(file_bytes, job.asset.filename)
            job.result = res.model_dump_json()
            job.status = "completed"
            job.completed_at = datetime.now(timezone.utc)
        else:
            job.status = "failed"
            job.error_message = f"Unsupported worker task type: {job.job_type}"

        db.commit()
        logger.info(f"Job {job.id} completed successfully.")
    except Exception as e:
        logger.error(f"Job {job_id} processing failed: {str(e)}")
        if job:
            job.status = "failed"
            job.error_message = str(e)
            db.commit()
    finally:
        db.close()


def run_worker_loop():
    """Polling runner loop for background jobs."""
    logger.info("VERITY Worker engine started. Listening for pending tasks...")
    while True:
        try:
            db: Session = SessionLocal()
            pending_jobs = (
                db.query(AnalysisJob)
                .filter(AnalysisJob.status == "pending")
                .limit(5)
                .all()
            )
            for j in pending_jobs:
                process_analysis_job(j.id)
            db.close()
        except Exception as e:
            logger.error(f"Worker loop error: {str(e)}")
        time.sleep(2)


if __name__ == "__main__":
    run_worker_loop()

