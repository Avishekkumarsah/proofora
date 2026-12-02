import {
  AuthResponse,
  User,
  ImageForensicResult,
  VideoForensicResult,
  TextForensicResult,
} from '../types';

const API_BASE = '/api/v1';

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem('verity_token');
  const headers = new Headers(options.headers || {});

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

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
      errorDetail = (await response.text()) || errorDetail;
    }
    throw new Error(errorDetail);
  }

  return response.json();
}

async function fetchVerifiedPdfBlob(endpoint: string, fallbackFilename: string): Promise<{ url: string; filename: string }> {
  const token = localStorage.getItem('verity_token');
  const headers = new Headers();
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${endpoint}`, { headers });
  if (!response.ok) {
    let errorDetail = `Download failed (${response.status})`;
    try {
      const errJson = await response.json();
      errorDetail = errJson.detail || errJson.message || errorDetail;
    } catch {
      // ignore non-json error body
    }
    throw new Error(errorDetail);
  }

  const contentType = response.headers.get('content-type') || '';
  const buffer = await response.arrayBuffer();
  const bytes = new Uint8Array(buffer);
  const isPdfSignature =
    bytes.length >= 4 &&
    bytes[0] === 0x25 && // %
    bytes[1] === 0x50 && // P
    bytes[2] === 0x44 && // D
    bytes[3] === 0x46;   // F
  if (!contentType.includes('pdf') && !isPdfSignature) {
    throw new Error('Backend did not return a valid PDF document.');
  }

  const disposition = response.headers.get('Content-Disposition') || '';
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match?.[1] || fallbackFilename;

  const pdfBlob = new Blob([buffer], { type: 'application/pdf' });
  const url = URL.createObjectURL(pdfBlob);
  return { url, filename };
}

async function downloadAuthenticatedFile(endpoint: string, fallbackFilename: string): Promise<void> {
  const { url, filename } = await fetchVerifiedPdfBlob(endpoint, fallbackFilename);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}

export type AnyForensicResult = ImageForensicResult | VideoForensicResult | TextForensicResult;

export const api = {
  // Authentication (optional for saving private history)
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

  // AI Content Detection (Images, Videos, Documents, Text, URLs)
  analyzeMedia: (formData: FormData) =>
    request<{
      job_id: string;
      status: string;
      category: 'image' | 'video' | 'document';
      filename?: string;
      result: AnyForensicResult;
    }>('/media/analyze', {
      method: 'POST',
      body: formData,
    }),

  analyzeText: (text: string, title = 'Pasted Text') =>
    request<{
      job_id: string;
      status: string;
      category: 'document';
      filename?: string;
      result: TextForensicResult;
    }>('/media/analyze-text', {
      method: 'POST',
      body: JSON.stringify({ text, title }),
    }),

  analyzeUrl: (url: string) =>
    request<{
      job_id: string;
      status: string;
      category: 'image' | 'video' | 'document';
      filename?: string;
      result: AnyForensicResult;
    }>('/media/analyze-url', {
      method: 'POST',
      body: JSON.stringify({ url }),
    }),

  getAnalysis: (id: string) =>
    request<{
      id: string;
      filename?: string;
      job_type: string;
      status: string;
      model_version: string;
      created_at: string;
      completed_at?: string;
      error_message?: string;
      result: AnyForensicResult | null;
    }>(`/media/analysis/${id}`),

  listAnalyses: () => request<any[]>('/media/analysis'),

  deleteAnalysis: (id: string) =>
    request<{ message: string }>(`/media/analysis/${encodeURIComponent(id)}`, {
      method: 'DELETE',
    }),

  getForensicPdfPreview: (id: string) =>
    fetchVerifiedPdfBlob(
      `/media/analysis/${encodeURIComponent(id)}/pdf`,
      `VERITY_Forensic_Report_${id.slice(0, 8)}.pdf`,
    ),

  downloadForensicPdf: (id: string) =>
    downloadAuthenticatedFile(
      `/media/analysis/${encodeURIComponent(id)}/pdf`,
      `VERITY_Forensic_Report_${id.slice(0, 8)}.pdf`
    ),

  // Side-by-Side Media Comparison
  compareFiles: (formData: FormData) =>
    request<any>('/matches/compare', {
      method: 'POST',
      body: formData,
    }),
};
