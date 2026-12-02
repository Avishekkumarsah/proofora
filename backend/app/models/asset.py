import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, BigInteger, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


class Asset(Base):
    __tablename__ = "assets"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    asset_uuid = Column(String(64), unique=True, index=True, nullable=False)  # e.g. VERITY-ASSET-xxxx
    filename = Column(String(255), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size = Column(BigInteger, nullable=False)
    original_sha256 = Column(String(64), index=True, nullable=False)
    storage_key = Column(String(500), nullable=False)
    registration_status = Column(String(50), default="registered", nullable=False)  # "registered", "verified", "modified"
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    versions = relationship("AssetVersion", back_populates="asset", cascade="all, delete-orphan", order_by="AssetVersion.version_number")
    claims = relationship("AuthorshipClaim", back_populates="asset", cascade="all, delete-orphan")


class AssetVersion(Base):
    __tablename__ = "asset_versions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    asset_id = Column(String(36), ForeignKey("assets.id"), nullable=False, index=True)
    version_number = Column(Integer, nullable=False, default=1)
    sha256 = Column(String(64), index=True, nullable=False)
    parent_version_id = Column(String(36), ForeignKey("asset_versions.id"), nullable=True)
    storage_key = Column(String(500), nullable=False)
    change_summary = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    asset = relationship("Asset", back_populates="versions")
    fingerprints = relationship("FileFingerprint", back_populates="version", cascade="all, delete-orphan")
    watermarks = relationship("Watermark", back_populates="version", cascade="all, delete-orphan")
    blockchain_records = relationship("BlockchainRecord", back_populates="version", cascade="all, delete-orphan")

