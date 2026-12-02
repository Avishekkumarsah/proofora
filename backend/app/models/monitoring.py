import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


class MonitoringSource(Base):
    __tablename__ = "monitoring_sources"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    source_type = Column(String(50), nullable=False)  # "user_submitted_url", "public_feed", "sitemap_crawler"
    source_configuration = Column(Text, nullable=False)  # JSON target settings, URLs, or domains
    enabled = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    discoveries = relationship("DiscoveryEvent", back_populates="source", cascade="all, delete-orphan")


class DiscoveryEvent(Base):
    __tablename__ = "discovery_events"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    source_id = Column(String(36), ForeignKey("monitoring_sources.id"), nullable=True, index=True)
    source_url = Column(String(1000), nullable=False)
    content_hash = Column(String(64), nullable=True, index=True)
    retrieval_status = Column(String(50), nullable=False)  # "success", "failed", "blocked_by_robots", "ssrf_rejected"
    raw_evidence = Column(Text, nullable=True)  # JSON match evidence or response headers
    status = Column(String(50), default="new_detection", nullable=False)  # "new_detection", "awaiting_review", "authorized_use", "suspected_unauthorized_reuse", "false_positive", "resolved"
    discovered_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    source = relationship("MonitoringSource", back_populates="discoveries")

