import json
from typing import Dict, Any, List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_db
from app.models.user import User
from app.models.asset import Asset, AssetVersion
from app.models.analysis import AnalysisJob
from app.models.watermark import Watermark
from app.models.blockchain import BlockchainRecord
from app.models.monitoring import DiscoveryEvent
from app.models.audit import AuditLog, Notification
from app.services.auth_service import get_current_user

router = APIRouter(prefix="/dashboard", tags=["Dashboard & Analytics"])


@router.get("/stats")
def get_dashboard_statistics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieve real aggregated statistics and activity metrics for the user dashboard.
    No hardcoded demo numbers.
    """
    is_admin = (current_user.role == "admin")

    # Base queries scoped to user or system for admin
    asset_q = db.query(Asset) if is_admin else db.query(Asset).filter(Asset.owner_id == current_user.id)
    total_assets = asset_q.count()

    total_images_registered = asset_q.filter(Asset.mime_type.like("%image%")).count()
    total_videos_registered = asset_q.filter(Asset.mime_type.like("%video%")).count()
    total_docs_registered = asset_q.filter(
        (Asset.mime_type.like("%pdf%")) |
        (Asset.mime_type.like("%word%")) |
        (Asset.mime_type.like("%text%"))
    ).count()

    # Forensics analysis jobs
    analysis_q = db.query(AnalysisJob) if is_admin else db.query(AnalysisJob).filter(AnalysisJob.user_id == current_user.id)
    images_analyzed = analysis_q.filter(AnalysisJob.job_type == "ai_image_forensics").count()
    videos_analyzed = analysis_q.filter(AnalysisJob.job_type == "video_forensics").count()

    # Content protection / watermarks
    user_asset_ids = [a.id for a in db.query(Asset.id).filter(Asset.owner_id == current_user.id).all()]
    if is_admin:
        watermarked_count = db.query(Watermark).count()
        blockchain_anchored_count = db.query(BlockchainRecord).count()
        reuse_alerts_count = db.query(DiscoveryEvent).filter(DiscoveryEvent.status.in_(["new_detection", "suspected_unauthorized_reuse"])).count()
    else:
        version_ids = [v.id for v in db.query(AssetVersion.id).filter(AssetVersion.asset_id.in_(user_asset_ids)).all()]
        watermarked_count = db.query(Watermark).filter(Watermark.asset_version_id.in_(version_ids)).count() if version_ids else 0
        blockchain_anchored_count = db.query(BlockchainRecord).filter(BlockchainRecord.asset_version_id.in_(version_ids)).count() if version_ids else 0
        reuse_alerts_count = db.query(DiscoveryEvent).filter(DiscoveryEvent.status.in_(["new_detection", "suspected_unauthorized_reuse"])).count()

    # Recent Audit Log Activity
    recent_logs = (
        db.query(AuditLog)
        .filter(AuditLog.user_id == current_user.id)
        .order_by(AuditLog.created_at.desc())
        .limit(10)
        .all()
    )

    activities = []
    for log in recent_logs:
        activities.append({
            "id": log.id,
            "event_type": log.event_type,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "metadata": json.loads(log.event_metadata) if log.event_metadata else {},
            "timestamp": log.created_at
        })

    # Recent Notifications
    recent_notifs = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(5)
        .all()
    )

    notifications_list = [
        {
            "id": n.id,
            "type": n.type,
            "title": n.title,
            "message": n.message,
            "read": n.read_at is not None,
            "timestamp": n.created_at
        }
        for n in recent_notifs
    ]

    return {
        "overview": {
            "total_registered_assets": total_assets,
            "images_registered": total_images_registered,
            "videos_registered": total_videos_registered,
            "documents_registered": total_docs_registered,
            "images_analyzed": images_analyzed,
            "videos_analyzed": videos_analyzed,
            "protected_watermarked_assets": watermarked_count,
            "blockchain_anchored_commitments": blockchain_anchored_count,
            "potential_reuse_alerts": reuse_alerts_count
        },
        "recent_activities": activities,
        "notifications": notifications_list
    }

