import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, BigInteger, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.core.database import Base


class BlockchainRecord(Base):
    __tablename__ = "blockchain_records"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    asset_version_id = Column(String(36), ForeignKey("asset_versions.id"), nullable=False, index=True)
    network = Column(String(50), default="evm_local", nullable=False)  # "evm_local", "sepolia", "polygon", "arbitrum"
    contract_address = Column(String(64), nullable=False)
    transaction_hash = Column(String(66), unique=True, index=True, nullable=False)
    commitment = Column(String(66), index=True, nullable=False)  # 32-byte hex commitment (0x...)
    block_number = Column(BigInteger, nullable=True)
    confirmation_status = Column(String(50), default="anchored", nullable=False)  # "anchored", "pending", "failed", "independently_verified"
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    version = relationship("AssetVersion", back_populates="blockchain_records")

