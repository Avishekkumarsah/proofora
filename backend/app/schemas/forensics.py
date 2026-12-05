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
    verdict: str  # "AI-Generated", "Human", "Human (Manipulated)"
    confidence_score: float  # 0.0 to 1.0
    ai_probability: float = 0.0
    ml_model_used: Optional[str] = None
    ml_ai_probability: Optional[float] = None
    generator_markers_found: List[str] = []
    model_name: str
    model_version: str
    is_calibrated: bool
    limitations: List[str]
    metadata_analysis: MetadataAnalysisResult
    ela_analysis: ELAAnalysisResult
    frequency_analysis: FrequencyAnalysisResult
    perceptual_hash: str
    exact_sha256: str
    key_findings: List[str] = []
    analysis_timestamp: datetime
    disclaimer: str = (
        "AI detection and forensic analysis provide probabilistic estimates based on neural classifiers and statistical artifacts. "
        "They do not constitute absolute proof of authenticity or generation."
    )


class VideoFrameAnalysis(BaseModel):
    frame_number: int
    timestamp_seconds: float
    frame_hash: str
    is_suspicious: bool
    ai_score: float
    ml_ai_probability: Optional[float] = None
    artifacts: List[str] = []


class VideoForensicResult(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    duration_seconds: float
    resolution: str
    total_frames_estimated: int
    frames_sampled_count: int
    sampling_interval_seconds: float
    overall_verdict: str
    average_ai_confidence: float
    ai_probability: float = 0.0
    confidence_score: float = 0.0
    ml_model_used: Optional[str] = None
    suspicious_timestamps: List[float]
    sampled_frames_analysis: List[VideoFrameAnalysis]
    temporal_consistency_score: float
    exact_sha256: Optional[str] = None
    key_findings: List[str] = []
    limitations: List[str]
    analysis_timestamp: datetime
    disclaimer: str = (
        "Video analysis was conducted on evenly sampled lossless frames, neural image classification, and temporal sequence checks. "
        "It does not represent an exhaustive analysis of every uncompressed frame."
    )


class TextSegmentScore(BaseModel):
    index: int
    excerpt: str
    ai_probability: float
    label: str  # "ai" | "mixed" | "human"


class TextForensicResult(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    verdict: str  # "AI-Generated", "Human"
    confidence_score: float
    ai_probability: float
    word_count: int
    sentence_count: int
    burstiness_score: float
    lexical_diversity: float
    llm_pattern_hits: List[str] = []
    ml_model_used: Optional[str] = None
    ml_ai_probability: Optional[float] = None
    segments: List[TextSegmentScore] = []
    exact_sha256: str
    key_findings: List[str] = []
    limitations: List[str]
    analysis_timestamp: datetime
    disclaimer: str = (
        "AI text detection estimates statistical and transformer-based likelihood of LLM authorship. "
        "Heavily edited, templated, or non-native writing may trigger false positives."
    )
