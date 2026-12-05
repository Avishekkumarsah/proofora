import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


class FileFingerprint(Base):
    __tablename__ = "file_fingerprints"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    asset_version_id = Column(String(36), ForeignKey("asset_versions.id"), nullable=False, index=True)
    fingerprint_type = Column(String(50), nullable=False, index=True)
    fingerprint_value = Column(Text, nullable=False)
    algorithm_version = Column(String(20), default="2.0.0", nullable=False)

    version = relationship("AssetVersion", back_populates="fingerprints")


class MatchEvent(Base):
    __tablename__ = "match_events"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    asset_id = Column(String(36), ForeignKey("assets.id"), nullable=False, index=True)
    candidate_asset_id = Column(String(36), ForeignKey("assets.id"), nullable=True, index=True)
    match_type = Column(String(50), nullable=False)
    similarity_score = Column(Float, nullable=False)
    evidence = Column(Text, nullable=True)
    status = Column(String(50), default="new", nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
