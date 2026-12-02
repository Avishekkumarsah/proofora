export interface User {
  id: string;
  email: string;
  display_name: string;
  role: 'user' | 'admin' | 'researcher';
  account_status: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface AssetVersion {
  id: string;
  version_number: number;
  sha256: string;
  parent_version_id?: string;
  change_summary?: string;
  created_at: string;
}

export interface AuthorshipClaim {
  id: string;
  claim_type: string;
  claim_statement: string;
  signature: string;
  public_key: string;
  claim_timestamp: string;
  status: string;
}

export interface Asset {
  id: string;
  asset_uuid: string;
  owner_id: string;
  filename: string;
  mime_type: string;
  file_size: number;
  original_sha256: string;
  registration_status: string;
  created_at: string;
  versions?: AssetVersion[];
  claims?: AuthorshipClaim[];
}

export interface RegistrationReceipt {
  asset_id: string;
  asset_uuid: string;
  filename: string;
  sha256: string;
  registration_date: string;
  registering_account: string;
  claim_type: string;
  claim_statement: string;
  signature_verification_status: boolean;
  ed25519_signature: string;
  public_key: string;
  blockchain_status: string;
  transaction_reference?: string;
  verification_url: string;
  legal_disclaimer: string;
}

export interface MetadataAnalysisResult {
  exif_present: boolean;
  camera_make?: string;
  camera_model?: string;
  software?: string;
  datetime_original?: string;
  gps_info_present: boolean;
  inconsistencies_detected: string[];
  suspicious_tags: string[];
}

export interface ELAAnalysisResult {
  ela_computed: boolean;
  mean_difference: number;
  max_difference: number;
  high_contrast_regions_ratio: number;
  potential_tampering_detected: boolean;
}

export interface FrequencyAnalysisResult {
  spectral_energy_ratio: number;
  high_frequency_drop: boolean;
  checkerboard_grid_artifact_score: number;
  ai_generation_indicators: string[];
}

export interface ImageForensicResult {
  verdict: 'Likely AI-generated' | 'Possible manipulation' | 'No strong indicators detected' | 'Inconclusive';
  confidence_score: number;
  model_name: string;
  model_version: string;
  is_calibrated: boolean;
  limitations: string[];
  metadata_analysis: MetadataAnalysisResult;
  ela_analysis: ELAAnalysisResult;
  frequency_analysis: FrequencyAnalysisResult;
  perceptual_hash: string;
  exact_sha256: string;
  analysis_timestamp: string;
  disclaimer: string;
}

export interface VideoFrameAnalysis {
  frame_number: number;
  timestamp_seconds: number;
  frame_hash: string;
  is_suspicious: boolean;
  ai_score: number;
  artifacts: string[];
}

export interface VideoForensicResult {
  duration_seconds: number;
  resolution: string;
  total_frames_estimated: number;
  frames_sampled_count: number;
  sampling_interval_seconds: number;
  overall_verdict: string;
  average_ai_confidence: number;
  suspicious_timestamps: number[];
  sampled_frames_analysis: VideoFrameAnalysis[];
  temporal_consistency_score: number;
  limitations: string[];
  analysis_timestamp: string;
  disclaimer: string;
}

export interface WatermarkEmbedResponse {
  watermark_id: string;
  asset_id: string;
  version_id: string;
  algorithm: string;
  algorithm_version: string;
  payload_hash: string;
  watermarked_storage_key: string;
  download_filename: string;
  created_at: string;
  message: string;
}

export interface WatermarkDetectResult {
  watermark_detected: boolean;
  algorithm_identified?: string;
  extracted_identifier?: string;
  payload_verified: boolean;
  resolved_asset_id?: string;
  resolved_asset_uuid?: string;
  confidence_score: number;
  detection_details: Record<string, any>;
  timestamp: string;
  disclaimer: string;
}

export interface MatchItem {
  matching_asset_id: string;
  matching_asset_uuid: string;
  matching_version_number: number;
  match_type: string;
  similarity_score: number;
  matching_technique: string;
  matched_regions?: string[];
  evidence?: Record<string, any>;
  registered_at: string;
  registering_account: string;
  known_limitations: string[];
}

export interface ReuseCheckResult {
  query_sha256: string;
  is_exact_match: boolean;
  total_candidates_found: number;
  matches: MatchItem[];
  disclaimer: string;
}

export interface BlockchainRecord {
  id: string;
  asset_version_id: string;
  network: string;
  contract_address: string;
  transaction_hash: string;
  commitment: string;
  block_number?: number;
  confirmation_status: string;
  created_at: string;
}

export interface DashboardStats {
  overview: {
    total_registered_assets: number;
    images_registered: number;
    videos_registered: number;
    documents_registered: number;
    images_analyzed: number;
    videos_analyzed: number;
    protected_watermarked_assets: number;
    blockchain_anchored_commitments: number;
    potential_reuse_alerts: number;
  };
  recent_activities: Array<{
    id: string;
    event_type: string;
    entity_type: string;
    entity_id: string;
    metadata: Record<string, any>;
    timestamp: string;
  }>;
  notifications: Array<{
    id: string;
    type: string;
    title: string;
    message: string;
    read: boolean;
    timestamp: string;
  }>;
}

