import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.monitoring import MonitoringSource, DiscoveryEvent
from app.schemas.monitoring import (
    CheckURLRequest,
    MonitoringSourceCreate,
    MonitoringAlertResponse
)
from app.services.auth_service import get_current_user
from app.services.monitoring_service import monitoring_service

router = APIRouter(prefix="/monitoring", tags=["Internet Monitoring & Discovery"])


@router.post("/check-url")
def check_url_endpoint(
    req: CheckURLRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Check a publicly accessible URL for potential matching registered content.
    Includes strict SSRF mitigation and robots header compliance.
    """
    result = monitoring_service.check_url_for_matches(
        db=db,
        user=current_user,
        target_url=req.target_url,
        match_threshold=req.match_threshold
    )
    return result


@router.post("/sources", status_code=status.HTTP_201_CREATED)
def create_monitoring_source(
    req: MonitoringSourceCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Register a new URL or feed source for scheduled monitoring."""
    source = MonitoringSource(
        user_id=current_user.id,
        source_type=req.source_type,
        source_configuration=json.dumps(req.source_configuration),
        enabled=req.enabled
    )
    db.add(source)
    db.commit()
    db.refresh(source)
    return {
        "id": source.id,
        "source_type": source.source_type,
        "enabled": source.enabled,
        "created_at": source.created_at
    }


@router.get("/sources")
def list_monitoring_sources(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List monitoring sources configured by the user."""
    sources = (
        db.query(MonitoringSource)
        .filter(MonitoringSource.user_id == current_user.id)
        .order_by(MonitoringSource.created_at.desc())
        .all()
    )
    return [
        {
            "id": s.id,
            "source_type": s.source_type,
            "source_configuration": json.loads(s.source_configuration) if s.source_configuration else {},
            "enabled": s.enabled,
            "created_at": s.created_at
        }
        for s in sources
    ]


@router.get("/alerts")
def list_monitoring_alerts(
    skip: int = 0,
    limit: int = 50,
    status_filter: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List internet discovery alerts and potential reuse detections."""
    query = db.query(DiscoveryEvent).order_by(DiscoveryEvent.discovered_at.desc())
    if status_filter:
        query = query.filter(DiscoveryEvent.status == status_filter)

    discoveries = query.offset(skip).limit(limit).all()
    alerts = []
    for d in discoveries:
        evidence = json.loads(d.raw_evidence) if d.raw_evidence else {}
        matches = evidence.get("matches", [])
        top_match = matches[0] if matches else None

        alerts.append({
            "discovery_id": d.id,
            "source_url": d.source_url,
            "discovered_at": d.discovered_at,
            "retrieval_status": d.retrieval_status,
            "content_hash": d.content_hash,
            "status": d.status,
            "matched_asset_id": top_match.get("matching_asset_id") if top_match else None,
            "matched_asset_uuid": top_match.get("matching_asset_uuid") if top_match else None,
            "similarity_score": top_match.get("similarity_score") if top_match else None,
            "match_technique": top_match.get("matching_technique") if top_match else None,
            "evidence": top_match.get("evidence") if top_match else None
        })
    return alerts


@router.patch("/alerts/{id}/status")
def update_alert_status(
    id: str,
    new_status: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Update lifecycle review status:
    'new_detection', 'awaiting_review', 'authorized_use', 'suspected_unauthorized_reuse', 'false_positive', 'resolved'
    """
    valid_statuses = [
        "new_detection", "awaiting_review", "authorized_use",
        "suspected_unauthorized_reuse", "false_positive", "resolved"
    ]
    if new_status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )

    alert = db.query(DiscoveryEvent).filter(DiscoveryEvent.id == id).first()
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found.")

    alert.status = new_status
    db.commit()
    return {"message": f"Alert status updated to {new_status}."}

