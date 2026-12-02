import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.core.database import Base


class AuthorshipClaim(Base):
    __tablename__ = "authorship_claims"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    asset_id = Column(String(36), ForeignKey("assets.id"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    claim_type = Column(String(50), default="original_creator", nullable=False)  # "original_creator", "authorized_distributor", "co_author"
    claim_statement = Column(Text, nullable=False)
    signature = Column(Text, nullable=False)  # Base64 Ed25519 signature
    public_key = Column(String(255), nullable=False)  # Base64 public key
    claim_timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    status = Column(String(50), default="active", nullable=False)  # "active", "superseded", "revoked"

    asset = relationship("Asset", back_populates="claims")

