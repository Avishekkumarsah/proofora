from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class MatchItemResult(BaseModel):
    matching_asset_id: str
    matching_asset_uuid: str
    matching_filename: str
    matching_version_number: int
    match_type: str  # "exact_sha256", "perceptual_hash", "video_frame_match", "document_lexical_overlap", "document_semantic_similarity"
    similarity_score: float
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
        "Content similarity scoring measures structural, perceptual, lexical, or semantic overlap. "
        "It indicates possible reuse for human review and does not automatically denote copyright infringement."
    )
