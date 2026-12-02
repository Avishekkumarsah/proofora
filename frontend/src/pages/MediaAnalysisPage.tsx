import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Cpu,
  UploadCloud,
  FileImage,
  Video,
  CheckCircle,
  AlertCircle,
  Loader2,
  FileText,
  ShieldAlert,
  ArrowRight
} from 'lucide-react';
import { api } from '../services/api';
import { ImageForensicResult, VideoForensicResult } from '../types';

export const MediaAnalysisPage: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] = useState<{
    job_id: string;
    category: 'image' | 'video';
    result: ImageForensicResult | VideoForensicResult;
  } | null>(null);

  const navigate = useNavigate();

  const handleFileChange = (selectedFile: File) => {
    setFile(selectedFile);
    setError(null);
    setAnalysisResult(null);

    if (selectedFile.type.startsWith('image/')) {
      const url = URL.createObjectURL(selectedFile);
      setPreviewUrl(url);
    } else {
      setPreviewUrl(null);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileChange(e.dataTransfer.files[0]);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setAnalyzing(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await api.analyzeMedia(formData);
      setAnalysisResult(res);
    } catch (err: any) {
      setError(err.message || 'Forensic analysis failed.');
    } finally {
      setAnalyzing(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-1.5">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
          <Cpu className="h-3.5 w-3.5" />
          <span>MODULE A • MULTI-MODAL FORENSICS</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">AI Media Forensics & Authenticity Analysis</h1>
        <p className="text-xs text-slate-400">
          Upload images (PNG, JPEG, WEBP) or videos (MP4, MOV, WEBM) for frequency-domain FFT examination,
          Error Level Analysis (ELA), EXIF consistency checks, and calibrated AI generation estimation.
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-8">
        {/* Upload Form (1 col) */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-6">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <UploadCloud className="h-4 w-4 text-[#00E5FF]" />
            <span>Select Media Asset</span>
          </h2>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={handleDrop}
              className="border-2 border-dashed border-[#2A365D] hover:border-[#00E5FF]/60 rounded-xl p-6 text-center cursor-pointer transition-colors bg-[#0B132B]"
              onClick={() => document.getElementById('media-upload-input')?.click()}
            >
              <input
                id="media-upload-input"
                type="file"
                accept=".png,.jpg,.jpeg,.webp,.mp4,.mov,.webm"
                className="hidden"
                onChange={(e) => e.target.files?.[0] && handleFileChange(e.target.files[0])}
              />
              <div className="space-y-2">
                <div className="h-12 w-12 rounded-full bg-[#152140] border border-[#2A365D] flex items-center justify-center mx-auto text-[#00E5FF]">
                  {file?.type.startsWith('video') ? <Video className="h-6 w-6" /> : <FileImage className="h-6 w-6" />}
                </div>
                <div className="text-xs text-slate-300">
                  <span className="font-semibold text-[#00E5FF]">Click to browse</span> or drag and drop
                </div>
                <p className="text-[10px] text-slate-500">PNG, JPEG, WEBP, MP4, MOV, WEBM (Max 200MB)</p>
              </div>
            </div>

            {file && (
              <div className="p-3 rounded-lg bg-[#152140] border border-[#2A365D] space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-white truncate max-w-[180px]">{file.name}</span>
                  <span className="font-mono text-slate-400">{(file.size / (1024 * 1024)).toFixed(2)} MB</span>
                </div>
                {previewUrl && (
                  <div className="mt-2 rounded-lg overflow-hidden border border-[#2A365D] max-h-48 flex items-center justify-center bg-black/40">
                    <img src={previewUrl} alt="Preview" className="max-h-48 object-contain" />
                  </div>
                )}
              </div>
            )}

            {error && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-start space-x-2">
                <AlertCircle className="h-4 w-4 flex-shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={!file || analyzing}
              className="w-full py-2.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-40 text-[#0B132B] font-bold text-xs transition-colors flex items-center justify-center space-x-2 shadow-md"
            >
              {analyzing ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Computing Forensic Signals...</span>
                </>
              ) : (
                <>
                  <Cpu className="h-4 w-4" />
                  <span>Execute Forensic Analysis</span>
                </>
              )}
            </button>
          </form>

          {/* Calibrated Categories Guide */}
          <div className="border-t border-[#1E2B4D] pt-4 space-y-2">
            <p className="text-[11px] font-bold text-slate-300">Calibrated Assessment Categories:</p>
            <ul className="text-[10px] space-y-1 text-slate-400 font-mono">
              <li><span className="text-rose-400">● Likely AI-generated:</span> Strong generative spectral roll-offs</li>
              <li><span className="text-amber-400">● Possible manipulation:</span> Compression error variance</li>
              <li><span className="text-emerald-400">● No strong indicators:</span> Natural camera distribution</li>
              <li><span className="text-slate-400">● Inconclusive:</span> Indeterminate signal resolution</li>
            </ul>
          </div>
        </div>

        {/* Results Viewport (2 cols) */}
        <div className="lg:col-span-2 space-y-6">
          {analysisResult ? (
            <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 lg:p-8 space-y-6">
              {/* Verdict Banner */}
              {(() => {
                const res = analysisResult.result as any;
                const verdict = res.verdict || res.overall_verdict;
                const conf = res.confidence_score || res.average_ai_confidence;

                const isAi = verdict.toLowerCase().includes('ai') || verdict.toLowerCase().includes('likely');
                const isManip = verdict.toLowerCase().includes('manipulation');
                const isClean = verdict.toLowerCase().includes('no strong');

                const badgeBg = isAi ? 'bg-rose-500/10 border-rose-500/40 text-rose-300' :
                  isManip ? 'bg-amber-500/10 border-amber-500/40 text-amber-300' :
                  isClean ? 'bg-emerald-500/10 border-emerald-500/40 text-emerald-300' :
                  'bg-slate-500/10 border-slate-500/40 text-slate-300';

                return (
                  <div className="space-y-4">
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E2B4D] pb-6">
                      <div>
                        <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Assessment Verdict</span>
                        <h2 className="text-xl font-bold text-white pt-1">{verdict}</h2>
                        <p className="text-xs text-slate-400 font-mono pt-0.5">
                          SHA-256: {res.exact_sha256?.substring(0, 24)}...
                        </p>
                      </div>

                      <div className="flex items-center space-x-3">
                        <div className={`px-4 py-2 rounded-xl border text-center font-mono ${badgeBg}`}>
                          <span className="block text-[10px] text-slate-400">CONFIDENCE</span>
                          <span className="text-lg font-bold">{(conf * 100).toFixed(1)}%</span>
                        </div>
                        <a
                          href={api.getForensicPdfUrl(analysisResult.job_id)}
                          target="_blank"
                          rel="noreferrer"
                          className="px-3 py-2 rounded-xl bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-xs font-semibold text-[#00E5FF] transition-colors flex items-center space-x-1.5"
                        >
                          <FileText className="h-4 w-4" />
                          <span>PDF Report</span>
                        </a>
                      </div>
                    </div>

                    {/* Breakdown Signals */}
                    {analysisResult.category === 'image' && (
                      <div className="grid sm:grid-cols-3 gap-4 pt-2">
                        {/* ELA */}
                        <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1.5">
                          <span className="text-[11px] font-semibold text-slate-300">Error Level (ELA)</span>
                          <p className="text-lg font-bold text-white">
                            {(res as ImageForensicResult).ela_analysis.mean_difference.toFixed(2)}
                          </p>
                          <p className="text-[10px] text-slate-400">
                            {(res as ImageForensicResult).ela_analysis.potential_tampering_detected
                              ? 'Localized variance detected'
                              : 'Consistent error distribution'}
                          </p>
                        </div>

                        {/* Frequency FFT */}
                        <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1.5">
                          <span className="text-[11px] font-semibold text-slate-300">Spectral Energy Ratio</span>
                          <p className="text-lg font-bold text-white">
                            {(res as ImageForensicResult).frequency_analysis.spectral_energy_ratio.toFixed(3)}
                          </p>
                          <p className="text-[10px] text-slate-400">
                            {(res as ImageForensicResult).frequency_analysis.high_frequency_drop
                              ? 'High-frequency roll-off (AI trait)'
                              : 'Standard photographic spectrum'}
                          </p>
                        </div>

                        {/* Metadata EXIF */}
                        <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1.5">
                          <span className="text-[11px] font-semibold text-slate-300">EXIF Metadata</span>
                          <p className="text-sm font-bold text-white truncate">
                            {(res as ImageForensicResult).metadata_analysis.camera_make || 'Stripped / None'}
                          </p>
                          <p className="text-[10px] text-slate-400">
                            {(res as ImageForensicResult).metadata_analysis.exif_present
                              ? 'Camera tags intact'
                              : 'No camera signature detected'}
                          </p>
                        </div>
                      </div>
                    )}

                    {/* Video Sampling Details */}
                    {analysisResult.category === 'video' && (
                      <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-3">
                        <span className="text-xs font-semibold text-white">Frame Sampling Metrics</span>
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs font-mono">
                          <div>
                            <span className="text-slate-400 block text-[10px]">DURATION</span>
                            <span className="text-white">{(res as VideoForensicResult).duration_seconds}s</span>
                          </div>
                          <div>
                            <span className="text-slate-400 block text-[10px]">RESOLUTION</span>
                            <span className="text-white">{(res as VideoForensicResult).resolution}</span>
                          </div>
                          <div>
                            <span className="text-slate-400 block text-[10px]">SAMPLED FRAMES</span>
                            <span className="text-white">{(res as VideoForensicResult).frames_sampled_count}</span>
                          </div>
                          <div>
                            <span className="text-slate-400 block text-[10px]">TEMPORAL CONSISTENCY</span>
                            <span className="text-white">{(res as VideoForensicResult).temporal_consistency_score * 100}%</span>
                          </div>
                        </div>
                      </div>
                    )}

                    {/* Limitations & Disclaimer */}
                    <div className="p-4 rounded-xl bg-[#0B132B] border border-[#1E2B4D] space-y-2">
                      <div className="flex items-center space-x-2 text-xs font-semibold text-slate-300">
                        <ShieldAlert className="h-4 w-4 text-amber-400" />
                        <span>Methodology Limitations</span>
                      </div>
                      <p className="text-[11px] text-slate-400 leading-relaxed">
                        {res.disclaimer}
                      </p>
                    </div>
                  </div>
                );
              })()}
            </div>
          ) : (
            <div className="h-full min-h-[400px] border border-dashed border-[#1E2B4D] rounded-2xl flex flex-col items-center justify-center p-8 text-center text-slate-500 space-y-3 bg-[#0A1022]">
              <Cpu className="h-12 w-12 text-slate-600" />
              <p className="text-sm font-medium text-slate-400">No media analysis executed yet</p>
              <p className="text-xs text-slate-500 max-w-sm">
                Select an image or video on the left to inspect its frequency spectrum, compression artifacts, and authenticity indicators.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

