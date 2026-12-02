from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class WatermarkEmbedRequest(BaseModel):
    asset_id: str
    algorithm: str = Field(default="dct_frequency", description="dct_frequency, visible_overlay, lsb_steganography, pdf_provenance")
    visible_text: Optional[str] = "VERITY PROTECTED"
    visible_opacity: Optional[float] = 0.35
    visible_font_size: Optional[int] = 24
    visible_color: Optional[str] = "#00E5FF"
    visible_position: Optional[str] = "center"  # "center", "bottom_right", "top_left", "tiled"
    custom_payload_note: Optional[str] = None


class WatermarkEmbedResponse(BaseModel):
    watermark_id: str
    asset_id: str
    version_id: str
    algorithm: str
    algorithm_version: str
    payload_hash: str
    watermarked_storage_key: str
    download_filename: str
    created_at: datetime
    message: str


class WatermarkDetectResult(BaseModel):
    watermark_detected: bool
    algorithm_identified: Optional[str] = None
    extracted_identifier: Optional[str] = None
    payload_verified: bool = False
    resolved_asset_id: Optional[str] = None
    resolved_asset_uuid: Optional[str] = None
    confidence_score: float = 0.0
    detection_details: Dict[str, Any] = {}
    timestamp: datetime
    disclaimer: str = "Watermark presence indicates embedding record matching; it is not independent proof of exclusive legal copyright."

