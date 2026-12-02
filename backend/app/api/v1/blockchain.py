from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.blockchain import BlockchainRecord
from app.models.asset import Asset
from app.schemas.blockchain import (
    BlockchainAnchorRequest,
    BlockchainRecordResponse,
    IndependentBlockchainVerifyResult
)
from app.services.auth_service import get_current_user
from app.blockchain.service import blockchain_service

router = APIRouter(prefix="/blockchain", tags=["Blockchain & Cryptographic Commitments"])


@router.post("/anchor", response_model=BlockchainRecordResponse, status_code=status.HTTP_201_CREATED)
def anchor_asset_to_blockchain(
    req: BlockchainAnchorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Anchor cryptographic hash commitment of registered asset version to the blockchain.
    """
    asset = db.query(Asset).filter(Asset.id == req.asset_id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    if asset.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    try:
        record = blockchain_service.anchor_version(db, req.asset_id, req.version_id)
        return BlockchainRecordResponse.model_validate(record)
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/records", response_model=List[BlockchainRecordResponse])
def list_blockchain_records(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List confirmed blockchain commitments for current user's assets."""
    records = (
        db.query(BlockchainRecord)
        .join(BlockchainRecord.version)
        .join(Asset)
        .filter(Asset.owner_id == current_user.id)
        .order_by(BlockchainRecord.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [BlockchainRecordResponse.model_validate(r) for r in records]


@router.get("/records/{id}", response_model=BlockchainRecordResponse)
def get_blockchain_record_details(
    id: str,
    db: Session = Depends(get_db)
):
    """Retrieve details of a specific blockchain commitment record."""
    record = db.query(BlockchainRecord).filter(BlockchainRecord.id == id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Blockchain record not found.")
    return BlockchainRecordResponse.model_validate(record)


@router.post("/verify", response_model=IndependentBlockchainVerifyResult)
def verify_blockchain_commitment(
    commitment_or_tx: str,
    db: Session = Depends(get_db)
):
    """
    Independently verify a cryptographic commitment or transaction hash against on-chain records.
    """
    result = blockchain_service.verify_commitment_independently(db, commitment_or_tx)
    return result

