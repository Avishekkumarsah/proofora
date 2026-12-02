from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class MatchItemResult(BaseModel):
    matching_asset_id: str
    matching_asset_uuid: str
    matching_version_number: int
    match_type: str  # "exact_sha256", "perceptual_hash", "document_overlap", "watermark_match"
    similarity_score: float  # 0.0 to 1.0 (1.0 = exact)
    matching_technique: str
    matched_regions: Optional[List[str]] = None
    evidence: Dict[str, Any] = {}
    registered_at: datetime
    registering_account: str
    known_limitations: List[str] = []


class ReuseCheckResult(BaseModel):
    query_sha256: str
    is_exact_match: bool
    total_candidates_found: int
    matches: List[MatchItemResult] = []
    disclaimer: str = (
        "Content similarity scoring measures structural, perceptual, or token-level overlaps. "
        "It does not automatically denote unauthorized copying or copyright infringement."
    )

