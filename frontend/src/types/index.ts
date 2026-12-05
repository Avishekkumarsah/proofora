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
  verdict: 'AI-Generated' | 'Human' | 'Human (Manipulated)' | 'Likely AI-generated' | 'Possible manipulation' | 'No strong indicators detected' | 'Inconclusive';
  confidence_score: number;
  ai_probability: number;
  ml_model_used?: string;
  ml_ai_probability?: number;
  generator_markers_found?: string[];
  model_name: string;
  model_version: string;
  is_calibrated: boolean;
  limitations: string[];
  metadata_analysis: MetadataAnalysisResult;
  ela_analysis: ELAAnalysisResult;
  frequency_analysis: FrequencyAnalysisResult;
  perceptual_hash: string;
  exact_sha256: string;
  key_findings?: string[];
  analysis_timestamp: string;
  disclaimer: string;
}

export interface VideoFrameAnalysis {
  frame_number: number;
  timestamp_seconds: float;
  frame_hash: string;
  is_suspicious: boolean;
  ai_score: number;
  ml_ai_probability?: number;
  artifacts: string[];
}

type float = number;

export interface VideoForensicResult {
  duration_seconds: number;
  resolution: string;
  total_frames_estimated: number;
  frames_sampled_count: number;
  sampling_interval_seconds: number;
  overall_verdict: string;
  average_ai_confidence: number;
  ml_model_used?: string;
  suspicious_timestamps: number[];
  sampled_frames_analysis: VideoFrameAnalysis[];
  temporal_consistency_score: number;
  key_findings?: string[];
  limitations: string[];
  analysis_timestamp: string;
  disclaimer: string;
}

export interface TextSegmentScore {
  index: number;
  excerpt: string;
  ai_probability: number;
  label: 'ai' | 'mixed' | 'human';
}

export interface TextForensicResult {
  verdict: 'AI-Generated' | 'Human' | 'Likely AI-generated' | 'Mixed AI & Human' | 'Likely Human-written' | 'Inconclusive';
  confidence_score: number;
  ai_probability: number;
  word_count: number;
  sentence_count: number;
  burstiness_score: number;
  lexical_diversity: number;
  llm_pattern_hits: string[];
  ml_model_used?: string;
  ml_ai_probability?: number;
  segments: TextSegmentScore[];
  exact_sha256: string;
  key_findings?: string[];
  limitations: string[];
  analysis_timestamp: string;
  disclaimer: string;
}

export interface AssetVersion {
  id: string;
  version_number: number;
  sha256: string;
  parent_version_id?: string | null;
  change_summary?: string | null;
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
  versions: AssetVersion[];
  claims: AuthorshipClaim[];
}

export interface RegistrationReceipt {
  asset_id: string;
  asset_uuid: string;
  version_number: number;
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
  transaction_reference?: string | null;
  verification_url: string;
  legal_disclaimer: string;
}

export interface BlockchainRecord {
  id: string;
  asset_version_id: string;
  network: string;
  contract_address: string;
  transaction_hash: string;
  commitment: string;
  block_number?: number | null;
  confirmation_status: string;
  created_at: string;
}

export interface BlockchainBatchAnchorResponse {
  merkle_root: string;
  batch_id: string;
  anchored_count: number;
  network: string;
  contract_address: string;
  transaction_hash: string;
  block_number: number;
  records: BlockchainRecord[];
}

export interface IndependentBlockchainVerifyResult {
  verified: boolean;
  network: string;
  contract_address: string;
  transaction_hash: string;
  commitment_on_chain: string;
  expected_commitment: string;
  block_number?: number | null;
  timestamp: string;
  merkle_root?: string | null;
  merkle_proof_valid?: boolean | null;
  message: string;
  disclaimer: string;
}

export interface MatchItemResult {
  matching_asset_id: string;
  matching_asset_uuid: string;
  matching_filename: string;
  matching_version_number: number;
  match_type: string;
  similarity_score: number;
  matching_technique: string;
  matched_regions?: string[] | null;
  evidence: Record<string, any>;
  registered_at: string;
  registering_account: string;
  known_limitations: string[];
}

export interface ReuseCheckResult {
  query_sha256: string;
  is_exact_match: boolean;
  total_candidates_found: number;
  matches: MatchItemResult[];
  disclaimer: string;
}
