from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, HttpUrl


class CheckURLRequest(BaseModel):
    target_url: str
    match_threshold: float = 0.70


class MonitoringSourceCreate(BaseModel):
    source_type: str  # "user_submitted_url", "public_feed"
    source_configuration: Dict[str, Any]
    enabled: bool = True


class MonitoringAlertResponse(BaseModel):
    discovery_id: str
    source_url: str
    discovered_at: datetime
    retrieval_status: str
    content_hash: Optional[str] = None
    status: str  # "new_detection", "awaiting_review", "authorized_use", "suspected_unauthorized_reuse", "false_positive", "resolved"
    matched_asset_id: Optional[str] = None
    matched_asset_uuid: Optional[str] = None
    similarity_score: Optional[float] = None
    match_technique: Optional[str] = None
    evidence: Optional[Dict[str, Any]] = None

