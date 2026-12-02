import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from app.core.database import Base


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    asset_id = Column(String(36), ForeignKey("assets.id"), nullable=True, index=True)
    job_type = Column(String(50), nullable=False)  # "ai_image_forensics", "video_forensics", "watermark_detection", "reuse_matching"
    status = Column(String(50), default="pending", nullable=False)  # "pending", "processing", "completed", "failed"
    result = Column(Text, nullable=True)  # JSON formatted results
    error_message = Column(Text, nullable=True)
    model_version = Column(String(50), default="verity-forensics-v1", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime, nullable=True)

