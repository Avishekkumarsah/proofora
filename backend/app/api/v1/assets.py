from typing import List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.asset import Asset, AssetVersion
from app.models.user import User
from app.schemas.asset import AssetResponse
from app.services.asset_service import create_asset_version, register_new_asset
from app.services.auth_service import get_current_user
from app.storage.service import storage_service

router = APIRouter(prefix="/assets", tags=["Asset Registration & Digital Authorship"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_asset_endpoint(
    file: UploadFile = File(...),
    claim_type: str = Form(default="original_creator"),
    claim_statement: str = Form(default="I assert full authorship and provenance of this content under VERITY terms."),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Register a file, store fingerprints, and return an Ed25519 signed authorship receipt."""
    file_bytes = await file.read()
    asset, receipt = register_new_asset(
        db=db,
        user=current_user,
        filename=file.filename or "uploaded_file",
        file_bytes=file_bytes,
        claim_type=claim_type,
        claim_statement=claim_statement,
    )
    return {
        "asset": AssetResponse.model_validate(asset),
        "receipt": receipt,
    }


@router.get("", response_model=List[AssetResponse])
def list_assets(
    skip: int = 0,
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List assets registered by the currently authenticated user."""
    assets = (
        db.query(Asset)
        .filter(Asset.owner_id == current_user.id)
        .order_by(Asset.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    return [AssetResponse.model_validate(a) for a in assets]


@router.get("/{id}", response_model=AssetResponse)
def get_asset_details(
    id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve full registered asset metadata, Ed25519 authorship claims, and version history."""
    asset = db.query(Asset).filter(Asset.id == id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    if asset.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied to this asset.")
    return AssetResponse.model_validate(asset)


@router.post("/{id}/versions")
async def create_new_version_endpoint(
    id: str,
    file: UploadFile = File(...),
    change_summary: str = Form(default="Updated content"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a revised version linked to the parent version without overwriting history."""
    file_bytes = await file.read()
    version, receipt = create_asset_version(
        db=db,
        user=current_user,
        asset_id=id,
        filename=file.filename or "updated_file",
        file_bytes=file_bytes,
        change_summary=change_summary,
    )
    return {
        "version_id": version.id,
        "version_number": version.version_number,
        "sha256": version.sha256,
        "receipt": receipt,
    }


@router.get("/{id}/download")
def download_asset(
    id: str,
    version_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Download registered asset bytes."""
    asset = db.query(Asset).filter(Asset.id == id).first()
    if not asset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Asset not found.")
    if asset.owner_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    storage_key = asset.storage_key
    if version_id:
        ver = db.query(AssetVersion).filter(AssetVersion.id == version_id, AssetVersion.asset_id == id).first()
        if ver:
            storage_key = ver.storage_key

    file_bytes = storage_service.get_bytes(storage_key)
    return Response(
        content=file_bytes,
        media_type=asset.mime_type,
        headers={"Content-Disposition": f'attachment; filename="{asset.filename}"'},
    )
