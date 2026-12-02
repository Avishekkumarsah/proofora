from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel


class BlockchainAnchorRequest(BaseModel):
    asset_id: str
    version_id: Optional[str] = None


class BlockchainRecordResponse(BaseModel):
    id: str
    asset_version_id: str
    network: str
    contract_address: str
    transaction_hash: str
    commitment: str
    block_number: Optional[int] = None
    confirmation_status: str
    created_at: datetime

    class Config:
        from_attributes = True


class IndependentBlockchainVerifyResult(BaseModel):
    verified: bool
    network: str
    contract_address: str
    transaction_hash: str
    commitment_on_chain: str
    expected_commitment: str
    block_number: Optional[int]
    timestamp: datetime
    message: str
    disclaimer: str = (
        "Cryptographic blockchain verification confirms the timestamped existence and immutability "
        "of the specific hash commitment on-chain. It does not independently prove real-world authorship."
    )

