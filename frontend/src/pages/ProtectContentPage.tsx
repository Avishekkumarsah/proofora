import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router-dom';
import {
  Lock,
  Shield,
  Layers,
  Download,
  Search,
  CheckCircle,
  AlertCircle,
  Loader2,
  FileCheck,
  Eye,
  Sliders
} from 'lucide-react';
import { api } from '../services/api';
import { Asset, WatermarkEmbedResponse, WatermarkDetectResult } from '../types';

export const ProtectContentPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const preselectedAssetId = searchParams.get('asset_id') || '';

  const [activeTab, setActiveTab] = useState<'embed' | 'detect'>('embed');
  const [selectedAssetId, setSelectedAssetId] = useState(preselectedAssetId);
  const [algorithm, setAlgorithm] = useState('dct_frequency');
  const [visibleText, setVisibleText] = useState('VERITY PROTECTED');
  const [visibleOpacity, setVisibleOpacity] = useState(0.35);
  const [visiblePosition, setVisiblePosition] = useState('bottom_right');
  const [visibleColor, setVisibleColor] = useState('#00E5FF');

  const [embedding, setEmbedding] = useState(false);
  const [embedResult, setEmbedResult] = useState<WatermarkEmbedResponse | null>(null);
  const [embedError, setEmbedError] = useState<string | null>(null);

  // Detection state
  const [detectFile, setDetectFile] = useState<File | null>(null);
  const [detecting, setDetecting] = useState(false);
  const [detectResult, setDetectResult] = useState<WatermarkDetectResult | null>(null);
  const [detectError, setDetectError] = useState<string | null>(null);

  const { data: assets = [] } = useQuery<Asset[]>({
    queryKey: ['assetsList'],
    queryFn: () => api.listAssets(),
  });

  const handleEmbedSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedAssetId) return;

    setEmbedding(true);
    setEmbedError(null);
    setEmbedResult(null);

    try {
      const res = await api.embedWatermark({
        asset_id: selectedAssetId,
        algorithm,
        visible_text: visibleText,
        visible_opacity: visibleOpacity,
        visible_position: visiblePosition,
        visible_color: visibleColor,
      });
      setEmbedResult(res);
    } catch (err: any) {
      setEmbedError(err.message || 'Watermarking failed.');
    } finally {
      setEmbedding(false);
    }
  };

  const handleDetectSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!detectFile) return;

    setDetecting(true);
    setDetectError(null);
    setDetectResult(null);

    const formData = new FormData();
    formData.append('file', detectFile);

    try {
      const res = await api.detectWatermark(formData);
      setDetectResult(res);
    } catch (err: any) {
      setDetectError(err.message || 'Watermark detection failed.');
    } finally {
      setDetecting(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-1.5">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
          <Lock className="h-3.5 w-3.5" />
          <span>MODULE C • CONTENT PROTECTION & STEGANOGRAPHY</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Watermarking & Forensic Fingerprinting</h1>
        <p className="text-xs text-slate-400">
          Embed imperceptible DCT frequency-domain watermarks, visible security overlays, or detect embedded identifiers from derivatives.
        </p>
      </div>

      {/* Tabs */}
      <div className="flex border-b border-[#1E2B4D] space-x-6 text-sm">
        <button
          onClick={() => setActiveTab('embed')}
          className={`pb-3 font-semibold transition-colors flex items-center space-x-2 border-b-2 ${
            activeTab === 'embed'
              ? 'border-[#00E5FF] text-[#00E5FF]'
              : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          <Lock className="h-4 w-4" />
          <span>Embed Protection</span>
        </button>
        <button
          onClick={() => setActiveTab('detect')}
          className={`pb-3 font-semibold transition-colors flex items-center space-x-2 border-b-2 ${
            activeTab === 'detect'
              ? 'border-[#00E5FF] text-[#00E5FF]'
              : 'border-transparent text-slate-400 hover:text-white'
          }`}
        >
          <Search className="h-4 w-4" />
          <span>Detect & Extract Watermark</span>
        </button>
      </div>

      {/* Tab: Embed */}
      {activeTab === 'embed' && (
        <div className="grid lg:grid-cols-3 gap-8">
          {/* Controls (1 col) */}
          <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-6">
            <h2 className="text-sm font-bold text-white flex items-center space-x-2">
              <Sliders className="h-4 w-4 text-[#00E5FF]" />
              <span>Watermark Configuration</span>
            </h2>

            <form onSubmit={handleEmbedSubmit} className="space-y-4">
              <div className="space-y-1.5">
                <label className="block text-xs font-medium text-slate-300">Select Registered Asset</label>
                <select
                  value={selectedAssetId}
                  onChange={(e) => setSelectedAssetId(e.target.value)}
                  required
                  className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-[#00E5FF]"
                >
                  <option value="">-- Choose asset from registry --</option>
                  {assets.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.filename} ({a.asset_uuid})
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label className="block text-xs font-medium text-slate-300">Protection Technique</label>
                <select
                  value={algorithm}
                  onChange={(e) => setAlgorithm(e.target.value)}
                  className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-[#00E5FF]"
                >
                  <option value="dct_frequency">Invisible Mid-Frequency DCT (Resilient to JPEG)</option>
                  <option value="visible_overlay">Visible Semi-Transparent Overlay</option>
                  <option value="combined">Combined (Invisible DCT + Visible Overlay)</option>
                </select>
              </div>

              {(algorithm === 'visible_overlay' || algorithm === 'combined') && (
                <div className="space-y-3 p-3 rounded-xl bg-[#152140] border border-[#2A365D]">
                  <div className="space-y-1">
                    <label className="block text-[11px] font-medium text-slate-300">Overlay Text</label>
                    <input
                      type="text"
                      value={visibleText}
                      onChange={(e) => setVisibleText(e.target.value)}
                      className="w-full bg-[#0B132B] border border-[#2A365D] rounded p-2 text-xs text-white focus:outline-none"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="block text-[10px] text-slate-400">Position</label>
                      <select
                        value={visiblePosition}
                        onChange={(e) => setVisiblePosition(e.target.value)}
                        className="w-full bg-[#0B132B] border border-[#2A365D] rounded p-1.5 text-xs text-white"
                      >
                        <option value="bottom_right">Bottom Right</option>
                        <option value="center">Center</option>
                        <option value="top_left">Top Left</option>
                        <option value="tiled">Tiled Repetition</option>
                      </select>
                    </div>
                    <div>
                      <label className="block text-[10px] text-slate-400">Opacity ({Math.round(visibleOpacity * 100)}%)</label>
                      <input
                        type="range"
                        min="0.1"
                        max="0.9"
                        step="0.05"
                        value={visibleOpacity}
                        onChange={(e) => setVisibleOpacity(parseFloat(e.target.value))}
                        className="w-full accent-[#00E5FF] mt-1"
                      />
                    </div>
                  </div>
                </div>
              )}

              {embedError && (
                <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
                  <AlertCircle className="h-4 w-4 flex-shrink-0" />
                  <span>{embedError}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={!selectedAssetId || embedding}
                className="w-full py-2.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-40 text-[#0B132B] font-bold text-xs transition-colors flex items-center justify-center space-x-2 shadow-md"
              >
                {embedding ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Transforming DCT Frequencies...</span>
                  </>
                ) : (
                  <>
                    <Lock className="h-4 w-4" />
                    <span>Apply Protection & Generate Copy</span>
                  </>
                )}
              </button>
            </form>
          </div>

          {/* Results (2 cols) */}
          <div className="lg:col-span-2 space-y-6">
            {embedResult ? (
              <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 lg:p-8 space-y-6">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E2B4D] pb-6">
                  <div>
                    <div className="inline-flex items-center space-x-1.5 text-xs text-emerald-400 font-medium">
                      <CheckCircle className="h-4 w-4" />
                      <span>PROTECTED COPY GENERATED</span>
                    </div>
                    <h2 className="text-xl font-bold text-white pt-1">{embedResult.watermark_id}</h2>
                    <p className="text-xs text-slate-400 font-mono">Algorithm: {embedResult.algorithm}</p>
                  </div>

                  <a
                    href={api.getWatermarkedDownloadUrl(embedResult.watermark_id)}
                    className="px-4 py-2.5 rounded-xl bg-[#00E5FF] hover:bg-[#00c8df] text-[#0B132B] text-xs font-bold transition-colors flex items-center space-x-2 shadow-md w-fit"
                  >
                    <Download className="h-4 w-4" />
                    <span>Download Protected Asset</span>
                  </a>
                </div>

                <div className="grid sm:grid-cols-2 gap-4 text-xs font-mono">
                  <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
                    <span className="text-[10px] text-slate-400 block">WATERMARKED STORAGE KEY</span>
                    <span className="text-white text-[11px] truncate block">{embedResult.watermarked_storage_key}</span>
                  </div>
                  <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
                    <span className="text-[10px] text-slate-400 block">PROTECTED COPY SHA-256</span>
                    <span className="text-white text-[11px] truncate block">{embedResult.payload_hash}</span>
                  </div>
                </div>

                <div className="p-4 rounded-xl bg-[#0B132B] border border-[#1E2B4D] text-xs text-slate-400 space-y-2">
                  <p className="font-semibold text-slate-200">Robustness Evaluation Guidance:</p>
                  <p className="text-[11px] leading-relaxed">
                    This protected copy embeds the asset UUID inside the 2D DCT luminance matrix. You can test re-saving this image
                    at 80% JPEG quality or applying mild contrast adjustments; the identifier can still be resolved through the Detect tab.
                  </p>
                </div>
              </div>
            ) : (
              <div className="h-full min-h-[350px] border border-dashed border-[#1E2B4D] rounded-2xl flex flex-col items-center justify-center p-8 text-center text-slate-500 space-y-3 bg-[#0A1022]">
                <Shield className="h-12 w-12 text-slate-600" />
                <p className="text-sm font-medium text-slate-400">Configure parameters to generate a protected derivative</p>
                <p className="text-xs text-slate-500 max-w-sm">
                  VERITY watermarks embed compact authenticated identifiers without degrading perceptual visual fidelity.
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tab: Detect */}
      {activeTab === 'detect' && (
        <div className="grid lg:grid-cols-3 gap-8">
          <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-6">
            <h2 className="text-sm font-bold text-white flex items-center space-x-2">
              <Search className="h-4 w-4 text-[#00E5FF]" />
              <span>Inspect Candidate File</span>
            </h2>

            <form onSubmit={handleDetectSubmit} className="space-y-4">
              <input
                type="file"
                required
                accept=".png,.jpg,.jpeg,.webp"
                onChange={(e) => e.target.files?.[0] && setDetectFile(e.target.files[0])}
                className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-3 text-xs text-white focus:outline-none"
              />

              {detectError && (
                <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
                  <AlertCircle className="h-4 w-4 flex-shrink-0" />
                  <span>{detectError}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={!detectFile || detecting}
                className="w-full py-2.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-40 text-[#0B132B] font-bold text-xs transition-colors flex items-center justify-center space-x-2 shadow-md"
              >
                {detecting ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Extracting Discrete Frequencies...</span>
                  </>
                ) : (
                  <>
                    <Search className="h-4 w-4" />
                    <span>Scan for Watermark Payload</span>
                  </>
                )}
              </button>
            </form>
          </div>

          <div className="lg:col-span-2 space-y-6">
            {detectResult ? (
              <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 lg:p-8 space-y-6">
                <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-4">
                  <div>
                    <h2 className="text-xl font-bold text-white">Watermark Inspection Findings</h2>
                    <p className="text-xs text-slate-400 font-mono">
                      Timestamp: {new Date(detectResult.timestamp).toLocaleTimeString()}
                    </p>
                  </div>

                  <div className={`px-3 py-1.5 rounded-lg text-xs font-bold border ${
                    detectResult.watermark_detected
                      ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                      : 'bg-slate-500/10 border-slate-500/30 text-slate-400'
                  }`}>
                    {detectResult.watermark_detected ? 'WATERMARK DETECTED' : 'NO WATERMARK DETECTED'}
                  </div>
                </div>

                {detectResult.watermark_detected ? (
                  <div className="space-y-4">
                    <div className="grid sm:grid-cols-2 gap-4 text-xs font-mono">
                      <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
                        <span className="text-[10px] text-slate-400 block">EXTRACTED IDENTIFIER</span>
                        <span className="text-emerald-400 font-bold text-sm block">
                          {detectResult.extracted_identifier}
                        </span>
                      </div>
                      <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
                        <span className="text-[10px] text-slate-400 block">IDENTIFIED ALGORITHM</span>
                        <span className="text-white text-xs block capitalize">
                          {detectResult.algorithm_identified?.replace('_', ' ')}
                        </span>
                      </div>
                    </div>

                    {detectResult.resolved_asset_uuid && (
                      <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] flex items-center justify-between">
                        <div>
                          <span className="text-[10px] font-mono text-slate-400 block">RESOLVED PROVENANCE ASSET</span>
                          <span className="text-xs font-bold text-white">{detectResult.resolved_asset_uuid}</span>
                        </div>
                        <a
                          href={`/assets/${detectResult.resolved_asset_id}`}
                          className="text-xs text-[#00E5FF] hover:underline flex items-center space-x-1"
                        >
                          <span>View Registered Asset</span>
                        </a>
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-xs text-slate-400">
                    No active VERITY mid-frequency DCT or LSB steganographic watermark found in this candidate file.
                  </p>
                )}

                <div className="p-3.5 rounded-xl bg-[#0B132B] border border-[#1E2B4D] text-[10px] text-slate-400 leading-relaxed font-mono">
                  {detectResult.disclaimer}
                </div>
              </div>
            ) : (
              <div className="h-full min-h-[350px] border border-dashed border-[#1E2B4D] rounded-2xl flex flex-col items-center justify-center p-8 text-center text-slate-500 space-y-3 bg-[#0A1022]">
                <Search className="h-12 w-12 text-slate-600" />
                <p className="text-sm font-medium text-slate-400">Upload a file to scan for embedded watermarks</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

