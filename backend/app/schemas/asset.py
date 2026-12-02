from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class AuthorshipClaimCreate(BaseModel):
    claim_type: str = Field(default="original_creator", description="e.g. original_creator, authorized_distributor")
    claim_statement: str = Field(default="I assert full authorship and provenance of this content under VERITY terms.")


class AuthorshipClaimResponse(BaseModel):
    id: str
    claim_type: str
    claim_statement: str
    signature: str
    public_key: str
    claim_timestamp: datetime
    status: str

    class Config:
        from_attributes = True


class AssetVersionResponse(BaseModel):
    id: str
    version_number: int
    sha256: str
    parent_version_id: Optional[str] = None
    change_summary: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AssetResponse(BaseModel):
    id: str
    asset_uuid: str
    owner_id: str
    filename: str
    mime_type: str
    file_size: int
    original_sha256: str
    registration_status: str
    created_at: datetime
    versions: List[AssetVersionResponse] = []
    claims: List[AuthorshipClaimResponse] = []

    class Config:
        from_attributes = True


class RegistrationReceipt(BaseModel):
    asset_id: str
    asset_uuid: str
    filename: str
    sha256: str
    registration_date: datetime
    registering_account: str
    claim_type: str
    claim_statement: str
    signature_verification_status: bool
    ed25519_signature: str
    public_key: str
    blockchain_status: str
    transaction_reference: Optional[str] = None
    verification_url: str
    legal_disclaimer: str = (
        "NOTICE: VERITY provides cryptographic timestamping, authorship claim registration, "
        "and content fingerprinting. Registration does NOT independently establish definitive legal ownership."
    )

