import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  AlertCircle,
  Camera,
  CheckCircle2,
  Clock,
  FileText,
  Globe,
  ImagePlus,
  Loader2,
  Sparkles,
  Tag,
  Type,
  UploadCloud,
} from 'lucide-react';
import { api, AnyForensicResult } from '../services/api';
import { ImageForensicResult, VideoForensicResult, TextForensicResult } from '../types';
import { FileDropzone } from '../components/FileDropzone';
import { CopyButton } from '../components/CopyButton';
import { PdfPreviewModal } from '../components/PdfPreviewModal';
import { useToast } from '../components/Toast';

type InputMode = 'file' | 'text' | 'url';

export const MediaAnalysisPage: React.FC = () => {
  const [inputMode, setInputMode] = useState<InputMode>('file');
  const [file, setFile] = useState<File | null>(null);
  const [filePreviewUrl, setFilePreviewUrl] = useState<string | null>(null);
  const [pastedText, setPastedText] = useState('');
  const [targetUrl, setTargetUrl] = useState('');
  const [scannedUrlPreview, setScannedUrlPreview] = useState<string | null>(null);
  const [previewBroken, setPreviewBroken] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [pdfPreview, setPdfPreview] = useState<{ url: string; filename: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] = useState<{
    job_id: string;
    category: 'image' | 'video' | 'document';
    filename?: string;
    result: AnyForensicResult;
  } | null>(null);

  const { id } = useParams<{ id?: string }>();
  const navigate = useNavigate();
  const { showToast } = useToast();

  const { data: recentAnalyses = [], refetch: refetchAnalyses } = useQuery({
    queryKey: ['analysesList'],
    queryFn: () => api.listAnalyses(),
  });

  useEffect(() => {
    if (file && (file.type.startsWith('image/') || file.type.startsWith('video/'))) {
      const objUrl = URL.createObjectURL(file);
      setFilePreviewUrl(objUrl);
      setPreviewBroken(false);
      return () => URL.revokeObjectURL(objUrl);
    }
    setFilePreviewUrl(null);
  }, [file]);

  useEffect(() => {
    if (!id) return;
    let active = true;
    setAnalyzing(true);
    setError(null);
    setScannedUrlPreview(null);
    setPreviewBroken(false);
    api.getAnalysis(id)
      .then((job) => {
        if (!active || !job.result) return;
        const category: 'image' | 'video' | 'document' =
          job.job_type === 'video_forensics'
            ? 'video'
            : job.job_type === 'ai_text_forensics'
            ? 'document'
            : 'image';
        setAnalysisResult({ job_id: job.id, category, filename: job.filename, result: job.result });
      })
      .catch((err: any) => {
        if (active) setError(err.message || 'Failed to load analysis job.');
      })
      .finally(() => {
        if (active) setAnalyzing(false);
      });
    return () => {
      active = false;
    };
  }, [id]);

  const handleFileSelect = (selected: File | null) => {
    setFile(selected);
    setScannedUrlPreview(null);
    setPreviewBroken(false);
    setError(null);
    if (selected) {
      setAnalysisResult(null);
    }
  };

  const handleResetScan = () => {
    setFile(null);
    setPastedText('');
    setTargetUrl('');
    setScannedUrlPreview(null);
    setPreviewBroken(false);
    setAnalysisResult(null);
    setError(null);
    if (id) navigate('/media-analysis');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setPreviewBroken(false);

    if (inputMode === 'file' && !file) return;
    if (inputMode === 'text' && pastedText.trim().length < 20) {
      setError('Please paste at least 20 characters of text to analyze.');
      return;
    }
    if (inputMode === 'url' && !targetUrl.trim()) return;

    setAnalyzing(true);
    try {
      let res;
      if (inputMode === 'file' && file) {
        setScannedUrlPreview(null);
        const formData = new FormData();
        formData.append('file', file);
        res = await api.analyzeMedia(formData);
      } else if (inputMode === 'text') {
        setScannedUrlPreview(null);
        res = await api.analyzeText(pastedText.trim());
      } else {
        const cleanUrl = targetUrl.trim();
        res = await api.analyzeUrl(cleanUrl);
        setScannedUrlPreview(cleanUrl);
      }
      setAnalysisResult(res);
      refetchAnalyses();
      showToast('AI detection complete', 'success');
    } catch (err: any) {
      setError(err.message || 'AI detection failed.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleOpenPdfPreview = async (jobId: string) => {
    setDownloadingPdf(true);
    try {
      if (pdfPreview) {
        URL.revokeObjectURL(pdfPreview.url);
      }
      const next = await api.getForensicPdfPreview(jobId);
      setPdfPreview(next);
    } catch (err: any) {
      showToast(err.message || 'Failed to open PDF report', 'error');
    } finally {
      setDownloadingPdf(false);
    }
  };

  const handleTriggerPdfDownload = () => {
    if (!pdfPreview) return;
    const link = document.createElement('a');
    link.href = pdfPreview.url;
    link.download = pdfPreview.filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    showToast('Forensic PDF report downloaded', 'success');
  };

  const handleClosePdfPreview = () => {
    if (pdfPreview) {
      URL.revokeObjectURL(pdfPreview.url);
    }
    setPdfPreview(null);
  };

  const activePreviewUrl =
    analysisResult && !previewBroken
      ? filePreviewUrl || (analysisResult.category !== 'document' ? scannedUrlPreview : null)
      : null;

  return (
    <div className="max-w-4xl mx-auto space-y-6 pb-8">
      {/* Centered Minimal Hero Title */}
      <div className="text-center space-y-1.5 pt-1">
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white tracking-tight">
          AI Detector
        </h1>
        <p className="text-xs sm:text-sm text-slate-400">
          Check if an image, video, document, text, or URL was generated by AI
        </p>
      </div>

      {/* UPLOAD STAGE (cleanly hidden while viewing showcase result; click "Try Another" to return) */}
      {!analysisResult ? (
        <div className="max-w-2xl mx-auto space-y-5">
          <div className="verity-card p-5 sm:p-6 space-y-4">
            <div className="grid grid-cols-3 gap-1.5 bg-[#080A1C] p-1 rounded-xl border border-[#1E2347]">
              {([
                { id: 'file', label: 'File', icon: UploadCloud },
                { id: 'text', label: 'Paste Text', icon: Type },
                { id: 'url', label: 'URL', icon: Globe },
              ] as Array<{ id: InputMode; label: string; icon: any }>).map((m) => {
                const Icon = m.icon;
                const active = inputMode === m.id;
                return (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => {
                      setInputMode(m.id);
                      setError(null);
                    }}
                    className={`flex items-center justify-center gap-1.5 py-2 rounded-lg text-xs font-medium transition-colors ${
                      active ? 'bg-[#191E46] text-[#00E5FF] shadow-sm' : 'text-slate-400 hover:text-white'
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    <span>{m.label}</span>
                  </button>
                );
              })}
            </div>

            <form onSubmit={handleSubmit} className="space-y-4">
              {inputMode === 'file' && (
                <FileDropzone
                  file={file}
                  onFileSelect={handleFileSelect}
                  accept=".png,.jpg,.jpeg,.webp,.gif,.bmp,.tiff,.mp4,.mov,.webm,.avi,.mkv,.pdf,.docx,.txt"
                  label="Drop image, video, or document"
                  hint="PNG, JPG, WEBP, GIF, MP4, MOV, WEBM, PDF, DOCX, TXT (Max 200 MB)"
                  compact={Boolean(file)}
                />
              )}

              {inputMode === 'text' && (
                <div className="space-y-2">
                  <textarea
                    rows={7}
                    value={pastedText}
                    onChange={(e) => setPastedText(e.target.value)}
                    placeholder="Paste any article, essay, email, or response here (minimum ~50 words recommended for highest accuracy)..."
                    className="verity-input resize-y min-h-[170px]"
                  />
                  <div className="flex justify-between text-[11px] font-mono text-slate-400">
                    <span>{pastedText.trim() ? pastedText.trim().split(/\s+/).length : 0} words</span>
                    <span>{pastedText.length} chars</span>
                  </div>
                </div>
              )}

              {inputMode === 'url' && (
                <div className="space-y-2">
                  <label className="block text-xs font-medium text-slate-300">
                    Public Image, Video, PDF, or Article URL
                  </label>
                  <input
                    type="url"
                    required
                    value={targetUrl}
                    onChange={(e) => setTargetUrl(e.target.value)}
                    placeholder="https://example.com/photo.jpg or article link"
                    className="verity-input"
                  />
                  <p className="text-[11px] text-slate-500">
                    Fetches the media or article text safely and runs AI detection automatically.
                  </p>
                </div>
              )}

              {error && (
                <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-start space-x-2">
                  <AlertCircle className="h-4 w-4 flex-shrink-0 mt-0.5" />
                  <span>{error}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={
                  analyzing ||
                  (inputMode === 'file' && !file) ||
                  (inputMode === 'text' && pastedText.trim().length < 20) ||
                  (inputMode === 'url' && !targetUrl.trim())
                }
                className="verity-btn-primary w-full py-3 text-sm"
              >
                {analyzing ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    <span>Analyzing with Multi-Model AI Engine...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    <span>Detect AI vs Human</span>
                  </>
                )}
              </button>
            </form>
          </div>

          {recentAnalyses.length > 0 && (
            <div className="verity-card p-4 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-slate-300 flex items-center gap-1.5">
                  <Clock className="h-3.5 w-3.5 text-[#00E5FF]" />
                  <span>Recent Scans</span>
                </span>
                <Link to="/reports" className="text-[11px] font-mono text-[#00E5FF] hover:underline">
                  View All History
                </Link>
              </div>
              <div className="grid sm:grid-cols-2 gap-2">
                {recentAnalyses.slice(0, 4).map((item: any) => {
                  const v = item.result_preview?.verdict || item.result_preview?.overall_verdict || 'Completed';
                  const isAiPrev = String(v).toLowerCase().includes('ai-generated');
                  return (
                    <Link
                      key={item.id}
                      to={`/media-analysis/${item.id}`}
                      className="flex items-center justify-between gap-2 px-3 py-2 rounded-xl bg-[#111530] border border-[#232852] hover:border-[#00E5FF]/50 transition-colors text-xs"
                    >
                      <span className="text-white font-medium truncate">{item.filename || 'Scan'}</span>
                      <span
                        className={`text-[10px] font-mono px-2 py-0.5 rounded-full flex-shrink-0 ${
                          isAiPrev ? 'bg-rose-500/15 text-rose-300' : 'bg-emerald-500/15 text-emerald-300'
                        }`}
                      >
                        {isAiPrev ? 'AI' : 'Human'}
                      </span>
                    </Link>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      ) : (
        /* SHOWCASE REPORT VIEW */
        (() => {
          const res = analysisResult.result as any;
          const verdict: string = res.verdict || res.overall_verdict || 'Human';
          const aiProb: number =
            res.ai_probability ?? res.average_ai_confidence ?? res.confidence_score ?? 0;
          const conf: number = res.confidence_score ?? Math.max(aiProb, 1 - aiProb);
          const aiPct = Math.min(100, Math.max(0, aiProb * 100));
          const humanPct = Math.max(0, 100 - aiPct);

          const vLow = verdict.toLowerCase();
          const isAi = vLow.includes('ai-generated');
          const isInconclusive = vLow.includes('inconclusive');
          const isManipulated =
            vLow.includes('manipulated') || vLow.includes('possible') || vLow.includes('mixed');
          const isUncertain = isManipulated || isInconclusive;
          const displayVerdict = isAi
            ? 'AI-Generated'
            : isInconclusive
            ? 'Inconclusive'
            : isManipulated
            ? verdict
            : 'Human';
          const winningScore = isAi ? aiPct : isUncertain ? conf * 100 : humanPct;
          const confidenceTier = winningScore >= 80 ? 'High' : winningScore >= 62 ? 'Medium' : 'Low';

          const noun =
            analysisResult.category === 'video'
              ? 'video'
              : analysisResult.category === 'document'
              ? 'content'
              : 'image';
          const overlayText = isAi
            ? `This ${noun} is likely created by AI`
            : isInconclusive
            ? `Signals for this ${noun} are inconclusive — human review advised`
            : isManipulated
            ? `This ${noun} shows mixed or edited signals`
            : `This ${noun} is likely real (Human)`;

          const overlayBarCls = isAi
            ? 'bg-gradient-to-r from-[#45171F]/90 via-[#5E2028]/85 to-[#7A232D]/90 border-rose-500/40'
            : isUncertain
            ? 'bg-gradient-to-r from-[#3F2E14]/90 via-[#59401B]/85 to-[#6E4E1F]/90 border-amber-500/40'
            : 'bg-gradient-to-r from-[#263C1E]/90 via-[#1E472D]/85 to-[#165132]/90 border-emerald-500/40';

          const solidBadgeCls = isAi
            ? 'bg-rose-500 text-white'
            : isUncertain
            ? 'bg-amber-500 text-slate-950'
            : 'bg-emerald-500 text-slate-950';

          const textAccentCls = isAi
            ? 'text-rose-400'
            : isUncertain
            ? 'text-amber-400'
            : 'text-emerald-400';

          const barColor = isAi
            ? 'bg-gradient-to-r from-amber-400 to-rose-500'
            : isUncertain
            ? 'bg-amber-400'
            : 'bg-emerald-400';

          const keyFindings: string[] =
            Array.isArray(res.key_findings) && res.key_findings.length > 0
              ? res.key_findings
              : analysisResult.category === 'image'
              ? [
                  ...(res.ml_ai_probability !== null && res.ml_ai_probability !== undefined
                    ? [
                        `Neural vision ensemble scored ${(res.ml_ai_probability * 100).toFixed(1)}% AI likelihood.`,
                      ]
                    : []),
                  res.metadata_analysis?.camera_make
                    ? `Camera EXIF metadata present (${res.metadata_analysis.camera_make} ${res.metadata_analysis.camera_model || ''}).`
                    : 'No camera EXIF metadata found (typical of AI-generated exports and web downloads).',
                  ...(res.frequency_analysis?.ai_generation_indicators || []),
                ]
              : [];

          return (
            <div className="space-y-4">
              {/* 1. VISUAL SHOWCASE FRAME + FLOATING FROSTED VERDICT BAR */}
              {activePreviewUrl ? (
                <div className="relative rounded-2xl overflow-hidden border border-[#23274D] bg-[#050611] shadow-2xl">
                  {analysisResult.category === 'video' ? (
                    <video
                      src={activePreviewUrl}
                      controls
                      onError={() => setPreviewBroken(true)}
                      className="w-full max-h-[450px] object-contain mx-auto"
                    />
                  ) : (
                    <img
                      src={activePreviewUrl}
                      alt={analysisResult.filename || 'Scanned image'}
                      onError={() => setPreviewBroken(true)}
                      className="w-full max-h-[450px] object-contain mx-auto"
                    />
                  )}

                  {/* Frosted Bottom Verdict Bar matching DeepAI style */}
                  <div className="p-3 sm:p-4 sm:absolute sm:inset-x-0 sm:bottom-0">
                    <div
                      className={`rounded-xl backdrop-blur-md border px-5 py-3 flex items-center justify-between gap-4 shadow-lg ${overlayBarCls}`}
                    >
                      <span className="text-sm sm:text-base font-medium text-white">
                        {overlayText}
                      </span>
                      <div className="flex items-center gap-2.5 flex-shrink-0">
                        <span className="text-xl sm:text-2xl font-extrabold text-white tabular-nums">
                          {winningScore.toFixed(0)}%
                        </span>
                        <span
                          className={`px-2.5 py-0.5 rounded-md text-[10px] font-mono font-bold uppercase tracking-wider ${solidBadgeCls}`}
                        >
                          {displayVerdict}
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              ) : (
                /* Text / Document / History Item Hero Card */
                <div className={`rounded-2xl border p-5 sm:p-6 shadow-2xl ${overlayBarCls}`}>
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div className="space-y-1.5 min-w-0">
                      <span className="text-[10px] font-mono uppercase tracking-wider text-slate-200/80 block truncate">
                        {analysisResult.filename || 'Analyzed Content'}
                      </span>
                      <h2 className="text-lg sm:text-xl font-bold text-white">{overlayText}</h2>
                    </div>
                    <div className="flex items-center gap-3 flex-shrink-0">
                      <span className="text-3xl font-extrabold text-white tabular-nums">
                        {winningScore.toFixed(0)}%
                      </span>
                      <span
                        className={`px-3 py-1 rounded-lg text-[11px] font-mono font-bold uppercase tracking-wider ${solidBadgeCls}`}
                      >
                        {displayVerdict}
                      </span>
                    </div>
                  </div>
                </div>
              )}

              {/* Disclaimer line cleanly under frame */}
              <p className="text-[11px] text-slate-400 text-center px-2">{res.disclaimer}</p>

              {/* 2. HORIZONTAL PILL SUMMARY & TRY ANOTHER / PDF ACTIONS */}
              <div className="flex flex-wrap items-center justify-between gap-2.5">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <div className="px-3.5 py-1.5 rounded-full bg-[#0E1129] border border-[#252A54] flex items-center gap-2">
                    <Activity className={`h-3.5 w-3.5 ${textAccentCls}`} />
                    <span className="text-slate-400">AI Likelihood</span>
                    <span className={`font-bold font-mono ${textAccentCls}`}>
                      {aiPct.toFixed(1)}%
                    </span>
                  </div>
                  <div className="px-3.5 py-1.5 rounded-full bg-[#0E1129] border border-[#252A54] flex items-center gap-2">
                    <CheckCircle2 className="h-3.5 w-3.5 text-slate-400" />
                    <span className="text-slate-400">Confidence</span>
                    <span className="font-bold text-white">{confidenceTier}</span>
                  </div>
                  <div className="px-3.5 py-1.5 rounded-full bg-[#0E1129] border border-[#252A54] flex items-center gap-2">
                    <Tag className="h-3.5 w-3.5 text-slate-400" />
                    <span className="text-slate-400">Classification</span>
                    <span className={`font-bold ${textAccentCls}`}>{displayVerdict}</span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={handleResetScan}
                    className="px-4 py-1.5 rounded-full bg-[#111433] hover:bg-[#191E48] border border-[#323A74] text-xs font-medium text-white inline-flex items-center gap-1.5 transition-colors"
                  >
                    <ImagePlus className="h-3.5 w-3.5 text-[#00E5FF]" />
                    <span>Try Another</span>
                  </button>
                  <button
                    type="button"
                    disabled={downloadingPdf}
                    onClick={() => handleOpenPdfPreview(analysisResult.job_id)}
                    className="px-4 py-1.5 rounded-full bg-[#111433] hover:bg-[#191E48] border border-[#00E5FF]/35 text-xs font-medium text-[#00E5FF] inline-flex items-center gap-1.5 transition-colors"
                  >
                    {downloadingPdf ? (
                      <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    ) : (
                      <FileText className="h-3.5 w-3.5" />
                    )}
                    <span>PDF Report</span>
                  </button>
                </div>
              </div>

              {/* 3. AI DETECTION HEATMAP & FORENSIC BREAKDOWN */}
              <div className="rounded-2xl overflow-hidden border border-[#1E2347] bg-[#0B0E24] shadow-xl">
                <div className="px-5 py-3 bg-gradient-to-r from-[#0F4C5C]/70 via-[#1D4ED8]/50 to-[#4C1D95]/65 border-b border-white/10 flex flex-wrap items-center justify-between gap-2">
                  <span className="px-2.5 py-0.5 rounded bg-[#07081A]/80 border border-white/15 text-[10px] font-mono font-bold uppercase tracking-wider text-white">
                    AI Detection Heatmap & Forensics
                  </span>
                  <div className="flex flex-wrap items-center gap-2">
                    {res.ml_model_used && (
                      <span className="px-2 py-0.5 rounded bg-[#07081A]/75 text-[10px] font-mono text-[#00E5FF]">
                        {res.ml_model_used}
                      </span>
                    )}
                    {res.exact_sha256 && (
                      <CopyButton
                        value={res.exact_sha256}
                        label="SHA-256"
                        toastMessage="SHA-256 copied"
                      />
                    )}
                  </div>
                </div>

                <div className="p-5 sm:p-6 space-y-5">
                  {/* Dual AI vs Human Heatmap Meter */}
                  <div className="verity-panel p-4 space-y-2">
                    <div className="flex items-center justify-between text-[11px] font-mono">
                      <span className="text-emerald-300">
                        Human / Authentic: <strong className="text-white">{humanPct.toFixed(1)}%</strong>
                      </span>
                      <span className="text-slate-400 uppercase text-[10px]">
                        Ensemble Signal Balance
                      </span>
                      <span className="text-rose-300">
                        AI-Generated: <strong className="text-white">{aiPct.toFixed(1)}%</strong>
                      </span>
                    </div>
                    <div className="h-2.5 rounded-full bg-[#07091B] border border-[#1E2347] overflow-hidden">
                      <div
                        className={`h-full ${barColor} transition-all`}
                        style={{ width: `${Math.round(aiPct)}%` }}
                      />
                    </div>
                  </div>

                  {/* IMAGE DETAILS */}
                  {analysisResult.category === 'image' &&
                    (() => {
                      const imgRes = res as ImageForensicResult;
                      const mlP = imgRes.ml_ai_probability;
                      const mlTag =
                        mlP === undefined || mlP === null
                          ? {
                              text: 'Fallback',
                              cls: 'text-slate-300 bg-slate-500/10 border-slate-500/30',
                            }
                          : mlP >= 0.65
                          ? {
                              text: 'AI Pattern',
                              cls: 'text-rose-300 bg-rose-500/10 border-rose-500/30',
                            }
                          : mlP >= 0.45
                          ? {
                              text: 'Borderline',
                              cls: 'text-amber-300 bg-amber-500/10 border-amber-500/30',
                            }
                          : {
                              text: 'Natural',
                              cls: 'text-emerald-300 bg-emerald-500/10 border-emerald-500/30',
                            };
                      const exifOk = Boolean(
                        imgRes.metadata_analysis.camera_make && imgRes.metadata_analysis.camera_model
                      );

                      return (
                        <>
                          {imgRes.generator_markers_found &&
                            imgRes.generator_markers_found.length > 0 && (
                              <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 space-y-1.5 text-xs">
                                <span className="font-bold text-rose-200 block">
                                  Explicit AI Generator Metadata Detected
                                </span>
                                <ul className="list-disc list-inside text-rose-200/90 space-y-0.5 text-[11px]">
                                  {imgRes.generator_markers_found.map((m, i) => (
                                    <li key={i}>{m}</li>
                                  ))}
                                </ul>
                              </div>
                            )}

                          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
                            <div className="verity-panel p-4 space-y-1.5">
                              <div className="flex items-center justify-between gap-1">
                                <span className="text-[11px] font-semibold text-slate-300 whitespace-nowrap">
                                  Neural Ensemble
                                </span>
                                <span
                                  className={`px-1.5 py-0.5 rounded border text-[9px] font-mono ${mlTag.cls}`}
                                >
                                  {mlTag.text}
                                </span>
                              </div>
                              <p className="text-lg font-bold text-white tabular-nums">
                                {mlP !== undefined && mlP !== null
                                  ? `${(mlP * 100).toFixed(1)}%`
                                  : 'Signal Only'}
                              </p>
                              <p className="text-[11px] text-slate-400">3-model consensus</p>
                            </div>

                            <div className="verity-panel p-4 space-y-1.5">
                              <div className="flex items-center justify-between gap-1">
                                <span className="text-[11px] font-semibold text-slate-300">
                                  Error Level (ELA)
                                </span>
                                <span
                                  className={`px-1.5 py-0.5 rounded border text-[9px] font-mono ${
                                    imgRes.ela_analysis.potential_tampering_detected
                                      ? 'text-rose-300 bg-rose-500/10 border-rose-500/30'
                                      : 'text-slate-300 bg-slate-500/10 border-slate-500/30'
                                  }`}
                                >
                                  {imgRes.ela_analysis.potential_tampering_detected
                                    ? 'Splice Risk'
                                    : 'Uniform'}
                                </span>
                              </div>
                              <p className="text-lg font-bold text-white tabular-nums">
                                {imgRes.ela_analysis.mean_difference.toFixed(2)}
                              </p>
                              <p className="text-[11px] text-slate-400">
                                {imgRes.ela_analysis.potential_tampering_detected
                                  ? 'Localized tampering'
                                  : 'Single-pass compression'}
                              </p>
                            </div>

                            <div className="verity-panel p-4 space-y-1.5">
                              <div className="flex items-center justify-between gap-1">
                                <span className="text-[11px] font-semibold text-slate-300">
                                  Spectral Ratio
                                </span>
                                <span
                                  className={`px-1.5 py-0.5 rounded border text-[9px] font-mono ${
                                    imgRes.frequency_analysis.high_frequency_drop
                                      ? 'text-amber-300 bg-amber-500/10 border-amber-500/30'
                                      : 'text-slate-300 bg-slate-500/10 border-slate-500/30'
                                  }`}
                                >
                                  {imgRes.frequency_analysis.high_frequency_drop
                                    ? 'Roll-off'
                                    : 'Normal FFT'}
                                </span>
                              </div>
                              <p className="text-lg font-bold text-white tabular-nums">
                                {imgRes.frequency_analysis.spectral_energy_ratio.toFixed(3)}
                              </p>
                              <p className="text-[11px] text-slate-400">
                                {imgRes.frequency_analysis.high_frequency_drop
                                  ? 'High-freq roll-off'
                                  : 'No GAN checkerboard'}
                              </p>
                            </div>

                            <div className="verity-panel p-4 space-y-1.5">
                              <div className="flex items-center justify-between gap-1">
                                <span className="text-[11px] font-semibold text-slate-300 flex items-center gap-1">
                                  <Camera className="h-3.5 w-3.5 text-[#00E5FF]" />
                                  <span>Camera / EXIF</span>
                                </span>
                                <span
                                  className={`px-1.5 py-0.5 rounded border text-[9px] font-mono ${
                                    exifOk
                                      ? 'text-emerald-300 bg-emerald-500/10 border-emerald-500/30'
                                      : 'text-amber-300 bg-amber-500/10 border-amber-500/30'
                                  }`}
                                >
                                  {exifOk ? 'Intact' : 'Absent'}
                                </span>
                              </div>
                              <p className="text-sm font-bold text-white truncate">
                                {imgRes.metadata_analysis.camera_make || 'No Camera Tag'}
                              </p>
                              <p className="text-[11px] text-slate-400 truncate">
                                {imgRes.metadata_analysis.camera_model ||
                                  (imgRes.metadata_analysis.exif_present
                                    ? 'EXIF intact'
                                    : 'No camera metadata')}
                              </p>
                            </div>
                          </div>
                        </>
                      );
                    })()}

                  {/* VIDEO DETAILS */}
                  {analysisResult.category === 'video' && (
                    <div className="space-y-4">
                      <div className="verity-panel p-4 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
                        <div>
                          <span className="text-slate-400 block text-[10px]">DURATION</span>
                          <span className="text-white font-semibold">
                            {(res as VideoForensicResult).duration_seconds}s
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-400 block text-[10px]">RESOLUTION</span>
                          <span className="text-white font-semibold">
                            {(res as VideoForensicResult).resolution}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-400 block text-[10px]">FRAMES SAMPLED</span>
                          <span className="text-white font-semibold">
                            {(res as VideoForensicResult).frames_sampled_count}
                          </span>
                        </div>
                        <div>
                          <span className="text-slate-400 block text-[10px]">CONSISTENCY</span>
                          <span className="text-white font-semibold">
                            {((res as VideoForensicResult).temporal_consistency_score * 100).toFixed(1)}%
                          </span>
                        </div>
                      </div>

                      {(res as VideoForensicResult).sampled_frames_analysis?.length > 0 && (
                        <div className="verity-panel p-4 space-y-2.5">
                          <span className="text-xs font-semibold text-white block">
                            Frame-by-Frame Neural Heatmap
                          </span>
                          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 max-h-48 overflow-y-auto text-[11px] font-mono">
                            {(res as VideoForensicResult).sampled_frames_analysis.map((frame) => (
                              <div
                                key={frame.frame_number}
                                className={`p-2 rounded-lg border ${
                                  frame.is_suspicious
                                    ? 'bg-rose-500/15 border-rose-500/35 text-rose-200'
                                    : 'bg-emerald-500/10 border-emerald-500/25 text-emerald-200'
                                }`}
                              >
                                <div className="flex justify-between">
                                  <span>#{frame.frame_number}</span>
                                  <span>{frame.timestamp_seconds}s</span>
                                </div>
                                <div className="text-[10px] opacity-85 mt-0.5">
                                  AI: {(frame.ai_score * 100).toFixed(0)}%
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* TEXT / DOCUMENT DETAILS */}
                  {analysisResult.category === 'document' && (
                    <div className="space-y-4">
                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3.5 text-xs font-mono">
                        <div className="verity-panel p-3.5">
                          <span className="text-[10px] text-slate-400 block">WORDS / SENTENCES</span>
                          <span className="text-white font-bold">
                            {(res as TextForensicResult).word_count} /{' '}
                            {(res as TextForensicResult).sentence_count}
                          </span>
                        </div>
                        <div className="verity-panel p-3.5">
                          <span className="text-[10px] text-slate-400 block">NEURAL CLASSIFIER</span>
                          <span className="text-white font-bold">
                            {(res as TextForensicResult).ml_ai_probability !== null &&
                            (res as TextForensicResult).ml_ai_probability !== undefined
                              ? `${((res as TextForensicResult).ml_ai_probability! * 100).toFixed(1)}%`
                              : 'Stylometric'}
                          </span>
                        </div>
                        <div className="verity-panel p-3.5">
                          <span className="text-[10px] text-slate-400 block">BURSTINESS</span>
                          <span className="text-white font-bold">
                            {(res as TextForensicResult).burstiness_score.toFixed(2)}
                          </span>
                        </div>
                        <div className="verity-panel p-3.5">
                          <span className="text-[10px] text-slate-400 block">LEXICAL DIVERSITY</span>
                          <span className="text-white font-bold">
                            {(res as TextForensicResult).lexical_diversity.toFixed(2)}
                          </span>
                        </div>
                      </div>

                      {(res as TextForensicResult).llm_pattern_hits?.length > 0 && (
                        <div className="verity-panel p-4 space-y-2 text-xs">
                          <span className="font-semibold text-white block">
                            Common LLM Discourse Patterns Found
                          </span>
                          <div className="flex flex-wrap gap-1.5">
                            {(res as TextForensicResult).llm_pattern_hits.map((hit, i) => (
                              <span
                                key={i}
                                className="px-2 py-0.5 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 text-[11px] font-mono"
                              >
                                {hit}
                              </span>
                            ))}
                          </div>
                        </div>
                      )}

                      {(res as TextForensicResult).segments?.length > 0 && (
                        <div className="verity-panel p-4 space-y-2.5 text-xs">
                          <span className="font-semibold text-white block">
                            Passage Heatmap Breakdown
                          </span>
                          <div className="space-y-2 max-h-60 overflow-y-auto">
                            {(res as TextForensicResult).segments.map((seg) => (
                              <div
                                key={seg.index}
                                className={`p-3 rounded-xl border text-[11px] space-y-1 ${
                                  seg.label === 'ai'
                                    ? 'bg-rose-500/10 border-rose-500/30'
                                    : seg.label === 'mixed'
                                    ? 'bg-amber-500/10 border-amber-500/30'
                                    : 'bg-emerald-500/5 border-emerald-500/25'
                                }`}
                              >
                                <div className="flex justify-between font-mono text-[10px]">
                                  <span className="text-slate-400">Segment #{seg.index}</span>
                                  <span className="font-bold uppercase text-white">
                                    {seg.label} ({(seg.ai_probability * 100).toFixed(0)}%)
                                  </span>
                                </div>
                                <p className="text-slate-200 leading-relaxed">{seg.excerpt}</p>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Why This Verdict Was Reached */}
                  {keyFindings.length > 0 && (
                    <div className="verity-panel p-4 space-y-2 text-xs">
                      <span className="font-semibold text-white block">
                        Why This Verdict Was Reached
                      </span>
                      <ul className="space-y-1 text-slate-300 list-disc list-inside text-[11px] leading-relaxed">
                        {keyFindings.map((finding, idx) => (
                          <li key={`kf-${idx}`}>{finding}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            </div>
          );
        })()
      )}

      <PdfPreviewModal
        preview={pdfPreview}
        reportData={
          analysisResult
            ? {
                filename: analysisResult.filename || 'Analyzed Content',
                category: analysisResult.category,
                result: analysisResult.result,
              }
            : null
        }
        onClose={handleClosePdfPreview}
        onDownload={handleTriggerPdfDownload}
      />
    </div>
  );
};
