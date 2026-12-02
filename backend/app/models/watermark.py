import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


class Watermark(Base):
    __tablename__ = "watermarks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    asset_version_id = Column(String(36), ForeignKey("asset_versions.id"), nullable=False, index=True)
    watermark_id = Column(String(64), unique=True, index=True, nullable=False)  # e.g. VERITY-WM-xxxx
    algorithm = Column(String(50), nullable=False)  # "dct_frequency", "visible_overlay", "lsb_steganography", "pdf_provenance"
    algorithm_version = Column(String(20), default="1.0.0", nullable=False)
    payload_hash = Column(String(64), nullable=False)
    payload_data = Column(Text, nullable=False)  # JSON metadata payload
    storage_key = Column(String(500), nullable=False)  # Path/key to watermarked file
    status = Column(String(50), default="active", nullable=False)  # "active", "detected", "archived"
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    version = relationship("AssetVersion", back_populates="watermarks")

