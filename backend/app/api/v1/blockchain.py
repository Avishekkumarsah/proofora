from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.blockchain.service import blockchain_service
from app.core.database import get_db
from app.models.asset import Asset
from app.models.blockchain import BlockchainRecord
from app.models.user import User
from app.schemas.blockchain import (
    BlockchainAnchorRequest,
    BlockchainBatchAnchorRequest,
    BlockchainBatchAnchorResponse,
    BlockchainRecordResponse,
    IndependentBlockchainVerifyResult,
)
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/blockchain", tags=["Blockchain & Cryptographic Commitments"])


@router.post("/anchor", response_model=BlockchainRecordResponse, status_code=status.HTTP_201_CREATED)
def anchor_asset_to_blockchain(
    req: BlockchainAnchorRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Anchor a registered asset version's SHA-256 commitment to the blockchain."""
    asset = db.query(Asset).filter(Asset.id == req.asset_id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    if asset.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    try:
        record = blockchain_service.anchor_version(db, req.asset_id, req.version_id)
        return BlockchainRecordResponse.model_validate(record)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.post("/anchor-batch", response_model=BlockchainBatchAnchorResponse, status_code=status.HTTP_201_CREATED)
def anchor_merkle_batch(
    req: Optional[BlockchainBatchAnchorRequest] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Batch unanchored asset versions into a single Merkle root commitment."""
    try:
        v_ids = req.asset_version_ids if req else None
        return blockchain_service.anchor_merkle_batch(db, current_user.id, v_ids)
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))


@router.get("/records", response_model=List[BlockchainRecordResponse])
def list_blockchain_records(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List anchored blockchain commitments belonging to the authenticated user."""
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
def get_blockchain_record_details(id: str, db: Session = Depends(get_db)):
    """Retrieve a specific blockchain record by ID."""
    record = db.query(BlockchainRecord).filter(BlockchainRecord.id == id).first()
    if not record:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Blockchain record not found.")
    return BlockchainRecordResponse.model_validate(record)


@router.post("/verify", response_model=IndependentBlockchainVerifyResult)
def verify_blockchain_commitment(
    commitment_or_tx: str = Query(..., min_length=4),
    db: Session = Depends(get_db),
):
    """Independently verify a commitment or transaction hash."""
    return blockchain_service.verify_commitment_independently(db, commitment_or_tx)
