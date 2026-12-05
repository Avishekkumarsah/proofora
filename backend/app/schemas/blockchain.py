from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, ConfigDict


class BlockchainAnchorRequest(BaseModel):
    asset_id: str
    version_id: Optional[str] = None


class BlockchainBatchAnchorRequest(BaseModel):
    asset_version_ids: Optional[List[str]] = None


class BlockchainRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    asset_version_id: str
    network: str
    contract_address: str
    transaction_hash: str
    commitment: str
    block_number: Optional[int] = None
    confirmation_status: str
    created_at: datetime


class BlockchainBatchAnchorResponse(BaseModel):
    merkle_root: str
    batch_id: str
    anchored_count: int
    network: str
    contract_address: str
    transaction_hash: str
    block_number: int
    records: List[BlockchainRecordResponse]


class IndependentBlockchainVerifyResult(BaseModel):
    verified: bool
    network: str
    contract_address: str
    transaction_hash: str
    commitment_on_chain: str
    expected_commitment: str
    block_number: Optional[int]
    timestamp: datetime
    merkle_root: Optional[str] = None
    merkle_proof_valid: Optional[bool] = None
    message: str
    disclaimer: str = (
        "Cryptographic blockchain verification confirms the timestamped existence and immutability "
        "of the specific hash or Merkle commitment on-chain. It does not independently prove real-world authorship."
    )
