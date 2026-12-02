import {
  AuthResponse,
  User,
  Asset,
  RegistrationReceipt,
  DashboardStats,
  ImageForensicResult,
  VideoForensicResult,
  WatermarkEmbedResponse,
  WatermarkDetectResult,
  ReuseCheckResult,
  BlockchainRecord
} from '../types';

const API_BASE = '/api/v1';

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('verity_token');
  const headers = new Headers(options.headers || {});

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  // If body is FormData, do not set Content-Type header (browser sets boundary)
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${API_BASE}${endpoint}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let errorDetail = 'An unexpected error occurred.';
    try {
      const errJson = await response.json();
      errorDetail = errJson.detail || errJson.message || errorDetail;
    } catch {
      errorDetail = await response.text() || errorDetail;
    }
    throw new Error(errorDetail);
  }

  return response.json();
}

export const api = {
  // Authentication
  login: (data: { email: string; password: string }) =>
    request<AuthResponse>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  register: (data: { email: string; password: string; display_name: string }) =>
    request<AuthResponse>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  logout: () => request<{ message: string }>('/auth/logout', { method: 'POST' }),

  getMe: () => request<User>('/auth/me'),

  changePassword: (data: { old_password: string; new_password: string }) =>
    request<{ message: string }>('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Dashboard
  getDashboardStats: () => request<DashboardStats>('/dashboard/stats'),

  // Assets
  registerAsset: (formData: FormData) =>
    request<{ asset: Asset; receipt: RegistrationReceipt }>('/assets/register', {
      method: 'POST',
      body: formData,
    }),

  listAssets: (skip = 0, limit = 50) =>
    request<Asset[]>(`/assets?skip=${skip}&limit=${limit}`),

  getAsset: (id: string) => request<Asset>(`/assets/${id}`),

  createAssetVersion: (assetId: string, formData: FormData) =>
    request<{ version_id: string; version_number: number; sha256: string; receipt: RegistrationReceipt }>(
      `/assets/${assetId}/versions`,
      {
        method: 'POST',
        body: formData,
      }
    ),

  getAssetDownloadUrl: (id: string, versionId?: string) =>
    `${API_BASE}/assets/${id}/download${versionId ? `?version_id=${versionId}` : ''}`,

  // Media Forensics
  analyzeMedia: (formData: FormData) =>
    request<{
      job_id: string;
      status: string;
      category: 'image' | 'video';
      result: ImageForensicResult | VideoForensicResult;
    }>('/media/analyze', {
      method: 'POST',
      body: formData,
    }),

  getAnalysis: (id: string) =>
    request<{
      id: string;
      job_type: string;
      status: string;
      model_version: string;
      created_at: string;
      completed_at?: string;
      error_message?: string;
      result: ImageForensicResult | VideoForensicResult | null;
    }>(`/media/analysis/${id}`),

  listAnalyses: () => request<any[]>('/media/analysis'),

  getForensicPdfUrl: (id: string) => `${API_BASE}/media/analysis/${id}/pdf`,

  // Content Protection & Watermarking
  embedWatermark: (data: {
    asset_id: string;
    algorithm?: string;
    visible_text?: string;
    visible_opacity?: number;
    visible_position?: string;
    visible_color?: string;
  }) =>
    request<WatermarkEmbedResponse>('/protection/watermark', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  detectWatermark: (formData: FormData) =>
    request<WatermarkDetectResult>('/protection/detect', {
      method: 'POST',
      body: formData,
    }),

  getWatermarkedDownloadUrl: (watermarkId: string) =>
    `${API_BASE}/protection/watermarked/${watermarkId}/download`,

  // Matching & Reuse
  checkReuse: (formData: FormData) =>
    request<ReuseCheckResult>('/matches/check', {
      method: 'POST',
      body: formData,
    }),

  compareFiles: (formData: FormData) =>
    request<any>('/matches/compare', {
      method: 'POST',
      body: formData,
    }),

  listMatchEvents: () => request<any[]>('/matches/events'),

  // Monitoring
  checkUrl: (target_url: string, match_threshold = 0.70) =>
    request<any>('/monitoring/check-url', {
      method: 'POST',
      body: JSON.stringify({ target_url, match_threshold }),
    }),

  createMonitoringSource: (data: { source_type: string; source_configuration: any }) =>
    request<any>('/monitoring/sources', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  listMonitoringSources: () => request<any[]>('/monitoring/sources'),

  listMonitoringAlerts: (status_filter?: string) =>
    request<any[]>(`/monitoring/alerts${status_filter ? `?status_filter=${status_filter}` : ''}`),

  updateAlertStatus: (id: string, new_status: string) =>
    request<{ message: string }>(`/monitoring/alerts/${id}/status?new_status=${encodeURIComponent(new_status)}`, {
      method: 'PATCH',
    }),

  // Blockchain
  anchorAsset: (asset_id: string, version_id?: string) =>
    request<BlockchainRecord>('/blockchain/anchor', {
      method: 'POST',
      body: JSON.stringify({ asset_id, version_id }),
    }),

  listBlockchainRecords: () => request<BlockchainRecord[]>('/blockchain/records'),

  verifyBlockchainCommitment: (commitment_or_tx: string) =>
    request<any>(`/blockchain/verify?commitment_or_tx=${encodeURIComponent(commitment_or_tx)}`, {
      method: 'POST',
    }),

  // Verification
  verifyFile: (formData: FormData) =>
    request<any>('/verify', {
      method: 'POST',
      body: formData,
    }),

  getPublicVerification: (asset_uuid: string) =>
    request<any>(`/verify/${encodeURIComponent(asset_uuid)}`),
};

