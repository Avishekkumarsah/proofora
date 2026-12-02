from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict


class MetadataAnalysisResult(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    exif_present: bool
    camera_make: Optional[str] = None
    camera_model: Optional[str] = None
    software: Optional[str] = None
    datetime_original: Optional[str] = None
    gps_info_present: bool = False
    inconsistencies_detected: List[str] = []
    suspicious_tags: List[str] = []


class ELAAnalysisResult(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    ela_computed: bool
    mean_difference: float
    max_difference: float
    high_contrast_regions_ratio: float
    potential_tampering_detected: bool


class FrequencyAnalysisResult(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    spectral_energy_ratio: float
    high_frequency_drop: bool
    checkerboard_grid_artifact_score: float
    ai_generation_indicators: List[str] = []


class ImageForensicResult(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    verdict: str  # "Likely AI-generated", "Possible manipulation", "No strong indicators detected", "Inconclusive"
    confidence_score: float  # 0.0 to 1.0
    model_name: str
    model_version: str
    is_calibrated: bool
    limitations: List[str]
    metadata_analysis: MetadataAnalysisResult
    ela_analysis: ELAAnalysisResult
    frequency_analysis: FrequencyAnalysisResult
    perceptual_hash: str
    exact_sha256: str
    analysis_timestamp: datetime
    disclaimer: str = (
        "AI detection and forensic analysis provide probabilistic estimates based on statistical artifacts. "
        "They do not constitute absolute proof of authenticity or generation."
    )


class VideoFrameAnalysis(BaseModel):
    frame_number: int
    timestamp_seconds: float
    frame_hash: str
    is_suspicious: bool
    ai_score: float
    artifacts: List[str] = []


class VideoForensicResult(BaseModel):
    duration_seconds: float
    resolution: str
    total_frames_estimated: int
    frames_sampled_count: int
    sampling_interval_seconds: float
    overall_verdict: str
    average_ai_confidence: float
    suspicious_timestamps: List[float]
    sampled_frames_analysis: List[VideoFrameAnalysis]
    temporal_consistency_score: float
    limitations: List[str]
    analysis_timestamp: datetime
    disclaimer: str = (
        "Video analysis was conducted on sampled keyframes and temporal sequence checks. "
        "It does not represent an exhaustive analysis of all uncompressed frames."
    )
