import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from app.core.database import Base


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=True, index=True)
    filename = Column(String(255), nullable=True)
    job_type = Column(String(50), nullable=False)  # "ai_image_forensics", "video_forensics", "ai_text_forensics"
    status = Column(String(50), default="pending", nullable=False)
    result = Column(Text, nullable=True)  # JSON formatted results
    error_message = Column(Text, nullable=True)
    model_version = Column(String(120), default="2.0.0", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    completed_at = Column(DateTime, nullable=True)
