import React, { useEffect, useState } from 'react';
import {
  Download,
  ExternalLink,
  FileText,
  PieChart,
  X,
  CheckCircle2,
  AlertTriangle,
  Cpu,
  Lock,
  Link2,
  FileSearch,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { CopyButton } from './CopyButton';

export interface InteractiveReportData {
  filename: string;
  category: 'image' | 'video' | 'document';
  result: any;
}

interface PdfPreviewModalProps {
  preview: { url: string; filename: string } | null;
  reportData?: InteractiveReportData | null;
  verifyData?: any | null;
  onClose: () => void;
  onDownload: () => void;
}

function polarToXY(cx: number, cy: number, r: number, deg: number): [number, number] {
  const rad = ((deg - 90) * Math.PI) / 180;
  return [cx + r * Math.cos(rad), cy + r * Math.sin(rad)];
}

function donutArc(cx: number, cy: number, rOuter: number, rInner: number, a0: number, a1: number): string {
  const span = a1 - a0;
  if (span >= 359.8) {
    return `${donutArc(cx, cy, rOuter, rInner, 0, 180)} ${donutArc(cx, cy, rOuter, rInner, 180, 359.7)}`;
  }
  const [x1, y1] = polarToXY(cx, cy, rOuter, a0);
  const [x2, y2] = polarToXY(cx, cy, rOuter, a1);
  const [x3, y3] = polarToXY(cx, cy, rInner, a1);
  const [x4, y4] = polarToXY(cx, cy, rInner, a0);
  const large = span > 180 ? 1 : 0;
  return `M ${x1.toFixed(1)} ${y1.toFixed(1)} A ${rOuter} ${rOuter} 0 ${large} 1 ${x2.toFixed(1)} ${y2.toFixed(1)} L ${x3.toFixed(1)} ${y3.toFixed(1)} A ${rInner} ${rInner} 0 ${large} 0 ${x4.toFixed(1)} ${y4.toFixed(1)} Z`;
}

export const PdfPreviewModal: React.FC<PdfPreviewModalProps> = ({
  preview,
  reportData,
  verifyData,
  onClose,
  onDownload,
}) => {
  const hasInteractive = Boolean(reportData || verifyData);
  const [viewTab, setViewTab] = useState<'interactive' | 'pdf'>(hasInteractive ? 'interactive' : 'pdf');
  const [hoveredSlice, setHoveredSlice] = useState<'primary' | 'secondary' | null>(null);
  const [selectedFrameIdx, setSelectedFrameIdx] = useState<number | null>(null);
  const [showVerifyHashes, setShowVerifyHashes] = useState(false);

  useEffect(() => {
    setViewTab(hasInteractive ? 'interactive' : 'pdf');
    setHoveredSlice(null);
    setSelectedFrameIdx(null);
    setShowVerifyHashes(false);
  }, [preview?.url, hasInteractive]);

  if (!preview) return null;

  const renderForensicInteractive = () => {
    if (!reportData) return null;
    const res = reportData.result;
    const rawAi = res
      ? Number(res.ai_probability ?? res.average_ai_confidence ?? res.confidence_score ?? 0)
      : 0;
    const aiPct = Math.min(100, Math.max(0, rawAi * 100));
    const humanPct = Math.max(0, 100 - aiPct);
    const verdict = String(res?.verdict || res?.overall_verdict || 'Completed');
    const vLow = verdict.toLowerCase();
    const isAi = vLow.includes('ai-generated');
    const isUncertain =
      vLow.includes('inconclusive') || vLow.includes('manipulat') || vLow.includes('mixed');

    const badgeCls = isAi
      ? 'bg-rose-500/15 border-rose-500/40 text-rose-300'
      : isUncertain
      ? 'bg-amber-500/15 border-amber-500/40 text-amber-300'
      : 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300';

    const aiSliceColor = isUncertain ? '#F59E0B' : '#F43F5E';
    const aiDeg = Math.min(359.5, Math.max(0.5, (aiPct / 100) * 360));

    const centerPct =
      hoveredSlice === 'secondary'
        ? humanPct
        : hoveredSlice === 'primary'
        ? aiPct
        : isAi || isUncertain
        ? aiPct
        : humanPct;
    const centerLbl =
      hoveredSlice === 'secondary'
        ? 'Human'
        : hoveredSlice === 'primary'
        ? 'AI Score'
        : isAi
        ? 'AI Likelihood'
        : isUncertain
        ? 'Borderline'
        : 'Human';

    const signals: Array<{ label: string; value: string; pct: number; note: string }> = [];
    if (res) {
      if (res.ml_ai_probability !== undefined && res.ml_ai_probability !== null) {
        const p = Number(res.ml_ai_probability) * 100;
        signals.push({
          label: 'Neural AI Classifier',
          value: `${p.toFixed(1)}% AI`,
          pct: p,
          note: res.ml_model_used || 'Deep neural detector',
        });
      }
      if (res.temporal_consistency_score !== undefined) {
        const t = Number(res.temporal_consistency_score) * 100;
        signals.push({
          label: 'Temporal Consistency',
          value: `${t.toFixed(1)}%`,
          pct: t,
          note: `${res.frames_sampled_count || 0} sampled keyframes (${res.resolution || 'video'})`,
        });
      }
      if (res.ela_analysis) {
        const elaDiff = Number(res.ela_analysis.mean_difference || 0);
        signals.push({
          label: 'Error Level Analysis (ELA)',
          value: `Mean ${elaDiff.toFixed(2)}`,
          pct: Math.min(100, Math.round(elaDiff * 10)),
          note: res.ela_analysis.potential_tampering_detected ? 'Localized divergence flagged' : 'Uniform compression',
        });
      }
      if (res.frequency_analysis) {
        const ratio = Number(res.frequency_analysis.spectral_energy_ratio || 0);
        signals.push({
          label: '2D FFT Spectral Energy',
          value: ratio.toFixed(3),
          pct: Math.min(100, Math.round(ratio * 150)),
          note: res.frequency_analysis.high_frequency_drop ? 'High-frequency roll-off' : 'Normal spectrum',
        });
      }
      if (res.burstiness_score !== undefined) {
        signals.push({
          label: 'Sentence Burstiness',
          value: Number(res.burstiness_score).toFixed(2),
          pct: Math.min(100, Number(res.burstiness_score) * 100),
          note: `${res.word_count || 0} words • TTR ${Number(res.lexical_diversity || 0).toFixed(2)}`,
        });
      }
    }

    const frames: any[] = Array.isArray(res?.sampled_frames_analysis) ? res.sampled_frames_analysis : [];
    const findings: string[] = Array.isArray(res?.key_findings) ? res.key_findings : [];
    const limits: string[] = Array.isArray(res?.limitations) ? res.limitations : [];

    return (
      <div className="p-5 sm:p-6 overflow-y-auto space-y-5 text-slate-100">
        <div className="verity-panel p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className={`h-10 w-10 rounded-xl border flex items-center justify-center flex-shrink-0 ${badgeCls}`}>
              {isAi || isUncertain ? <AlertTriangle className="h-5 w-5" /> : <CheckCircle2 className="h-5 w-5" />}
            </div>
            <div className="min-w-0">
              <span className="text-[10px] font-mono uppercase text-slate-400 block">
                {reportData.category.toUpperCase()} FORENSIC REPORT
              </span>
              <h3 className="text-base font-bold text-white truncate">{reportData.filename}</h3>
            </div>
          </div>
          <span className={`px-3.5 py-1 rounded-full border text-xs font-mono font-bold self-start sm:self-center ${badgeCls}`}>
            {verdict.toUpperCase()} • {aiPct.toFixed(1)}% AI
          </span>
        </div>

        <div className="grid md:grid-cols-12 gap-5 items-center">
          <div className="md:col-span-5 verity-panel p-5 flex flex-col items-center space-y-4">
            <div className="w-full flex items-center justify-between text-[11px] font-mono">
              <span className="text-slate-400 uppercase">Percentage Split</span>
              <span className="text-[#00E5FF]">
                {hoveredSlice === 'primary'
                  ? `AI: ${aiPct.toFixed(1)}%`
                  : hoveredSlice === 'secondary'
                  ? `Human: ${humanPct.toFixed(1)}%`
                  : 'Hover slice'}
              </span>
            </div>
            <div className="relative w-44 h-44">
              <svg viewBox="0 0 220 220" className="w-full h-full">
                <path
                  d={donutArc(110, 110, 92, 52, 0, aiDeg)}
                  fill={aiSliceColor}
                  className="cursor-pointer transition-opacity hover:opacity-85"
                  onMouseEnter={() => setHoveredSlice('primary')}
                  onMouseLeave={() => setHoveredSlice(null)}
                />
                <path
                  d={donutArc(110, 110, 92, 52, aiDeg, 360)}
                  fill="#10B981"
                  className="cursor-pointer transition-opacity hover:opacity-85"
                  onMouseEnter={() => setHoveredSlice('secondary')}
                  onMouseLeave={() => setHoveredSlice(null)}
                />
                <text x="110" y="108" textAnchor="middle" fill="#FFFFFF" fontSize="22" fontWeight="800">
                  {centerPct.toFixed(1)}%
                </text>
                <text x="110" y="126" textAnchor="middle" fill="#94A3B8" fontSize="11" fontFamily="monospace">
                  {centerLbl}
                </text>
              </svg>
            </div>
            <div className="w-full grid grid-cols-2 gap-2.5 text-xs font-mono">
              <div
                onMouseEnter={() => setHoveredSlice('primary')}
                onMouseLeave={() => setHoveredSlice(null)}
                className="p-2.5 rounded-lg bg-[#080D1F] border border-[#1E2B4D] flex items-center justify-between cursor-pointer"
              >
                <span className="flex items-center gap-1.5 text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: aiSliceColor }} /> AI
                </span>
                <span className="font-bold text-white">{aiPct.toFixed(1)}%</span>
              </div>
              <div
                onMouseEnter={() => setHoveredSlice('secondary')}
                onMouseLeave={() => setHoveredSlice(null)}
                className="p-2.5 rounded-lg bg-[#080D1F] border border-[#1E2B4D] flex items-center justify-between cursor-pointer"
              >
                <span className="flex items-center gap-1.5 text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500" /> Human
                </span>
                <span className="font-bold text-white">{humanPct.toFixed(1)}%</span>
              </div>
            </div>
          </div>

          <div className="md:col-span-7 space-y-3">
            <div className="verity-panel p-3.5 space-y-2">
              <div className="flex items-center justify-between text-[10px] font-mono">
                <span className="text-emerald-400">0% Human</span>
                <span className="text-amber-400">42–58% Inconclusive</span>
                <span className="text-rose-400">100% AI</span>
              </div>
              <div className="relative h-3 rounded-full overflow-hidden flex border border-[#1E2B4D]">
                <div className="w-[42%] bg-emerald-500/30" />
                <div className="w-[16%] bg-amber-500/35" />
                <div className="w-[42%] bg-rose-500/30" />
                <div
                  className="absolute top-0 bottom-0 w-1.5 bg-white shadow"
                  style={{ left: `calc(${Math.min(98, Math.max(2, aiPct))}% - 3px)` }}
                />
              </div>
            </div>

            {signals.map((s) => (
              <div key={s.label} className="verity-panel p-3 space-y-1.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-semibold text-white flex items-center gap-1.5">
                    <Cpu className="h-3.5 w-3.5 text-[#00E5FF]" />
                    {s.label}
                  </span>
                  <span className="font-mono font-bold text-[#00E5FF]">{s.value}</span>
                </div>
                <div className="h-1.5 rounded-full bg-[#080D1F] overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-[#00E5FF] to-violet-400 rounded-full"
                    style={{ width: `${Math.min(100, Math.max(4, s.pct))}%` }}
                  />
                </div>
                <p className="text-[11px] text-slate-400">{s.note}</p>
              </div>
            ))}
          </div>
        </div>

        {frames.length > 0 && (
          <div className="verity-panel p-4 space-y-2.5">
            <div className="flex items-center justify-between text-xs">
              <span className="font-bold text-white">Sampled Video Frame Scores (Click bar to inspect)</span>
              <span className="text-[11px] font-mono text-[#00E5FF]">
                {selectedFrameIdx !== null && frames[selectedFrameIdx]
                  ? `Frame #${frames[selectedFrameIdx].frame_number} (${frames[selectedFrameIdx].timestamp_seconds}s): ${(Number(frames[selectedFrameIdx].ai_score) * 100).toFixed(1)}% AI`
                  : `${frames.length} keyframes`}
              </span>
            </div>
            <div className="grid grid-cols-4 sm:grid-cols-8 gap-2">
              {frames.map((f, idx) => {
                const pct = Math.round(Number(f.ai_score || 0) * 100);
                const barColor = pct >= 60 ? 'bg-rose-500' : pct >= 42 ? 'bg-amber-400' : 'bg-emerald-500';
                const isSel = selectedFrameIdx === idx;
                return (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => setSelectedFrameIdx(idx)}
                    className={`p-2 rounded-lg border text-center transition-all ${
                      isSel
                        ? 'border-[#00E5FF] bg-[#131F3E]'
                        : 'border-[#1E2B4D] bg-[#080D1F] hover:border-[#00E5FF]/50'
                    }`}
                  >
                    <div className="h-12 flex items-end justify-center">
                      <div className={`w-full rounded-sm ${barColor}`} style={{ height: `${Math.max(12, pct)}%` }} />
                    </div>
                    <span className="block text-[10px] font-mono text-slate-400 mt-1">{f.timestamp_seconds}s</span>
                    <span className="block text-[11px] font-mono font-bold text-white">{pct}%</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        <div className="grid sm:grid-cols-2 gap-4 text-xs">
          {findings.length > 0 && (
            <div className="verity-panel p-4 space-y-1.5">
              <span className="font-bold text-white block">Key Rationale</span>
              <ul className="list-disc list-inside space-y-1 text-slate-300 text-[11px]">
                {findings.map((f, i) => (
                  <li key={i}>{f}</li>
                ))}
              </ul>
            </div>
          )}
          {limits.length > 0 && (
            <div className="verity-panel p-4 space-y-1.5">
              <span className="font-bold text-white block">Honest Limits</span>
              <ul className="list-disc list-inside space-y-1 text-slate-400 text-[11px]">
                {limits.map((l, i) => (
                  <li key={i}>{l}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    );
  };

  const renderVerifyInteractive = () => {
    if (!verifyData) return null;
    const isUuid = 'asset_uuid' in verifyData && !('exact_match_found' in verifyData);
    const claims: any[] = Array.isArray(verifyData.claims) ? verifyData.claims : [];
    const matches: any[] = Array.isArray(verifyData.perceptual_matches) ? verifyData.perceptual_matches : [];
    const exactMatch = Boolean(verifyData.exact_match_found);
    const sigValid = isUuid
      ? claims.length > 0 && claims.every((c) => c.signature_status === 'VALID')
      : Boolean(verifyData.signature_verified);
    const hasReuse = !isUuid && !exactMatch && matches.length > 0;
    const bc = verifyData.blockchain_record;

    let matchPct = 0;
    let headline = 'No Registered Match Found';
    let tone: 'success' | 'warning' | 'error' | 'neutral' = 'neutral';
    let primaryColor = '#10B981';
    let secondaryColor = '#475569';
    let pLabel = 'Matched';
    let sLabel = 'Unverified';

    if (isUuid && sigValid) {
      matchPct = 100;
      headline = 'Registered Provenance Record Verified';
      tone = 'success';
      primaryColor = '#10B981';
      secondaryColor = '#1E2B4D';
      pLabel = 'Verified';
      sLabel = 'Modified';
    } else if (exactMatch && sigValid) {
      matchPct = 100;
      headline = 'Verified Original Work (Exact Match)';
      tone = 'success';
      primaryColor = '#10B981';
      secondaryColor = '#1E2B4D';
      pLabel = 'Authentic';
      sLabel = 'Modified';
    } else if (exactMatch) {
      matchPct = 100;
      headline = 'Signature Verification Failed';
      tone = 'error';
      primaryColor = '#F43F5E';
      secondaryColor = '#1E2B4D';
      pLabel = 'Failed';
      sLabel = 'Verified';
    } else if (hasReuse) {
      matchPct = Math.round(Number(matches[0].similarity_score || 0) * 1000) / 10;
      headline = 'Modified / Similar Copy Found';
      tone = 'warning';
      primaryColor = '#F59E0B';
      secondaryColor = '#334155';
      pLabel = 'Matched';
      sLabel = 'Modified';
    }

    const diffPct = Math.max(0, Math.round((100 - matchPct) * 10) / 10);
    const deg = Math.min(359.5, Math.max(0.5, (matchPct / 100) * 360));
    const badgeCls =
      tone === 'success'
        ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
        : tone === 'warning'
        ? 'bg-amber-500/15 border-amber-500/40 text-amber-300'
        : tone === 'error'
        ? 'bg-rose-500/15 border-rose-500/40 text-rose-300'
        : 'bg-slate-500/15 border-slate-500/40 text-slate-300';

    const targetName = verifyData.filename || verifyData.asset_uuid || 'Checked File';
    const receiptId = isUuid ? verifyData.asset_uuid : verifyData.asset?.asset_uuid;
    const sha = isUuid ? verifyData.original_sha256 : verifyData.sha256;

    return (
      <div className="p-5 sm:p-6 overflow-y-auto space-y-5 text-slate-100">
        {/* Outcome Banner */}
        <div className="verity-panel p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className={`h-10 w-10 rounded-xl border flex items-center justify-center flex-shrink-0 ${badgeCls}`}>
              {tone === 'success' ? (
                <CheckCircle2 className="h-5 w-5" />
              ) : tone === 'warning' || tone === 'error' ? (
                <AlertTriangle className="h-5 w-5" />
              ) : (
                <FileSearch className="h-5 w-5" />
              )}
            </div>
            <div className="min-w-0">
              <span className="text-[10px] font-mono uppercase text-slate-400 block">
                VERITY PROVENANCE CERTIFICATE
              </span>
              <h3 className="text-base font-bold text-white truncate">{headline}</h3>
              <p className="text-xs text-slate-400 truncate">{targetName}</p>
            </div>
          </div>
          <span className={`px-3.5 py-1 rounded-full border text-xs font-mono font-bold self-start sm:self-center ${badgeCls}`}>
            {matchPct.toFixed(1)}% {pLabel.toUpperCase()}
          </span>
        </div>

        {/* Pie Chart + Trust Check Cards */}
        <div className="grid md:grid-cols-12 gap-5 items-center">
          <div className="md:col-span-5 verity-panel p-5 flex flex-col items-center space-y-4">
            <div className="w-full flex items-center justify-between text-[11px] font-mono">
              <span className="text-slate-400 uppercase">Verification Split</span>
              <span className="text-[#00E5FF]">
                {hoveredSlice === 'primary'
                  ? `${pLabel}: ${matchPct.toFixed(1)}%`
                  : hoveredSlice === 'secondary'
                  ? `${sLabel}: ${diffPct.toFixed(1)}%`
                  : 'Hover slice'}
              </span>
            </div>
            <div className="relative w-44 h-44">
              <svg viewBox="0 0 220 220" className="w-full h-full">
                <path
                  d={donutArc(110, 110, 92, 52, 0, deg)}
                  fill={primaryColor}
                  className="cursor-pointer transition-opacity hover:opacity-85"
                  onMouseEnter={() => setHoveredSlice('primary')}
                  onMouseLeave={() => setHoveredSlice(null)}
                />
                <path
                  d={donutArc(110, 110, 92, 52, deg, 360)}
                  fill={secondaryColor}
                  className="cursor-pointer transition-opacity hover:opacity-85"
                  onMouseEnter={() => setHoveredSlice('secondary')}
                  onMouseLeave={() => setHoveredSlice(null)}
                />
                <text x="110" y="108" textAnchor="middle" fill="#FFFFFF" fontSize="22" fontWeight="800">
                  {(hoveredSlice === 'secondary' ? diffPct : matchPct).toFixed(1)}%
                </text>
                <text x="110" y="126" textAnchor="middle" fill="#94A3B8" fontSize="11" fontFamily="monospace">
                  {hoveredSlice === 'secondary' ? sLabel : pLabel}
                </text>
              </svg>
            </div>
            <div className="w-full grid grid-cols-2 gap-2.5 text-xs font-mono">
              <div className="p-2.5 rounded-lg bg-[#080D1F] border border-[#1E2B4D] flex items-center justify-between">
                <span className="flex items-center gap-1.5 text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: primaryColor }} /> {pLabel}
                </span>
                <span className="font-bold text-white">{matchPct.toFixed(1)}%</span>
              </div>
              <div className="p-2.5 rounded-lg bg-[#080D1F] border border-[#1E2B4D] flex items-center justify-between">
                <span className="flex items-center gap-1.5 text-slate-300">
                  <span className="h-2.5 w-2.5 rounded-sm" style={{ backgroundColor: secondaryColor }} /> {sLabel}
                </span>
                <span className="font-bold text-white">{diffPct.toFixed(1)}%</span>
              </div>
            </div>
          </div>

          <div className="md:col-span-7 space-y-3">
            <div className="grid sm:grid-cols-2 gap-3 text-xs">
              <div className="verity-panel p-3.5 space-y-1">
                <span className="text-[10px] font-mono uppercase text-slate-400 block">Receipt / Asset ID</span>
                <span className="font-mono font-bold text-[#00E5FF]">{receiptId || (hasReuse ? matches[0].matching_asset_uuid : 'Not Registered')}</span>
              </div>
              <div className="verity-panel p-3.5 space-y-1">
                <span className="text-[10px] font-mono uppercase text-slate-400 block">Ed25519 Signature</span>
                <span className={`font-bold flex items-center gap-1.5 ${sigValid ? 'text-emerald-400' : 'text-slate-400'}`}>
                  <Lock className="h-3.5 w-3.5" />
                  {claims.length > 0 ? (sigValid ? 'Cryptographically Valid' : 'Invalid / Tampered') : 'N/A (Copy Scan)'}
                </span>
              </div>
              <div className="verity-panel p-3.5 space-y-1 sm:col-span-2">
                <span className="text-[10px] font-mono uppercase text-slate-400 block">Blockchain Proof</span>
                <span className={`font-bold flex items-center gap-1.5 ${bc ? 'text-emerald-400' : 'text-slate-400'}`}>
                  <Link2 className="h-3.5 w-3.5" />
                  {bc ? `Confirmed On-Chain • Block #${bc.block_number} (VERITY EVM Ledger)` : 'No On-Chain Anchor Attached'}
                </span>
              </div>
            </div>

            {claims.length > 0 && (
              <div className="verity-panel p-3.5 space-y-1 text-xs">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-mono uppercase text-slate-400">Signed Statement</span>
                  <span className="text-[10px] font-mono text-slate-400">
                    {String(claims[0].timestamp || '').replace('T', ' ').split('.')[0]} UTC
                  </span>
                </div>
                <p className="text-slate-200 leading-relaxed">{claims[0].statement}</p>
              </div>
            )}

            {hasReuse && matches.map((m, idx) => (
              <div key={idx} className="verity-panel p-3.5 space-y-2 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-white">
                    {m.matching_filename} <span className="text-[#00E5FF] font-mono">({m.matching_asset_uuid})</span>
                  </span>
                  <span className="font-mono font-bold text-amber-300">{(Number(m.similarity_score) * 100).toFixed(1)}%</span>
                </div>
                <div className="h-1.5 rounded-full bg-[#080D1F] overflow-hidden">
                  <div
                    className="h-full bg-gradient-to-r from-[#00E5FF] to-amber-400 rounded-full"
                    style={{ width: `${Math.min(100, Math.round(Number(m.similarity_score) * 100))}%` }}
                  />
                </div>
                <p className="text-[11px] text-slate-400">{m.matching_technique}</p>
              </div>
            ))}

            {(sha || bc) && (
              <div className="pt-1">
                <button
                  type="button"
                  onClick={() => setShowVerifyHashes((v) => !v)}
                  className="text-[11px] font-mono text-slate-400 hover:text-[#00E5FF] inline-flex items-center gap-1.5"
                >
                  {showVerifyHashes ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                  <span>{showVerifyHashes ? 'Hide Technical Hashes' : 'Show Technical Hashes & Tx'}</span>
                </button>

                {showVerifyHashes && (
                  <div className="mt-2.5 space-y-2 text-[11px] font-mono">
                    {sha && (
                      <div className="verity-panel p-2.5 flex items-center justify-between gap-2">
                        <span className="text-slate-400 truncate">SHA-256: <span className="text-slate-200">{sha}</span></span>
                        <CopyButton value={sha} toastMessage="SHA-256 copied" />
                      </div>
                    )}
                    {bc?.commitment && (
                      <div className="verity-panel p-2.5 flex items-center justify-between gap-2">
                        <span className="text-slate-400 truncate">Commitment: <span className="text-[#00E5FF]">{bc.commitment}</span></span>
                        <CopyButton value={bc.commitment} toastMessage="Commitment copied" />
                      </div>
                    )}
                    {bc?.tx_hash && (
                      <div className="verity-panel p-2.5 flex items-center justify-between gap-2">
                        <span className="text-slate-400 truncate">Tx Hash: <span className="text-emerald-300">{bc.tx_hash}</span></span>
                        <CopyButton value={bc.tx_hash} toastMessage="Tx hash copied" />
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        <p className="text-[11px] text-slate-400">{verifyData.disclaimer}</p>
      </div>
    );
  };

  return (
    <div
      className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-5xl rounded-2xl border border-[#252A54] bg-[#0B0E24] shadow-2xl overflow-hidden flex flex-col max-h-[90vh]"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-5 py-3.5 border-b border-[#1E2347] flex flex-wrap items-center justify-between gap-3 flex-shrink-0">
          <div className="flex items-center gap-3 min-w-0">
            <FileText className="h-4 w-4 text-[#00E5FF] flex-shrink-0" />
            <span className="text-xs font-mono font-semibold text-white truncate">
              {preview.filename}
            </span>

            {hasInteractive && (
              <div className="flex items-center bg-[#07081A] p-0.5 rounded-lg border border-[#1E2347] ml-1">
                <button
                  type="button"
                  onClick={() => setViewTab('interactive')}
                  className={`px-2.5 py-1 rounded-md text-[11px] font-semibold inline-flex items-center gap-1.5 transition-colors ${
                    viewTab === 'interactive'
                      ? 'bg-[#00E5FF] text-slate-950'
                      : 'text-slate-300 hover:text-white'
                  }`}
                >
                  <PieChart className="h-3 w-3" />
                  <span>Interactive Charts</span>
                </button>
                <button
                  type="button"
                  onClick={() => setViewTab('pdf')}
                  className={`px-2.5 py-1 rounded-md text-[11px] font-semibold inline-flex items-center gap-1.5 transition-colors ${
                    viewTab === 'pdf'
                      ? 'bg-[#00E5FF] text-slate-950'
                      : 'text-slate-300 hover:text-white'
                  }`}
                >
                  <FileText className="h-3 w-3" />
                  <span>PDF Sheet</span>
                </button>
              </div>
            )}
          </div>

          <div className="flex items-center gap-2">
            <a
              href={preview.url}
              target="_blank"
              rel="noopener noreferrer"
              className="verity-btn-secondary py-1.5 text-slate-200"
            >
              <ExternalLink className="h-3.5 w-3.5" />
              <span>Open Tab</span>
            </a>
            <button type="button" onClick={onDownload} className="verity-btn-primary py-1.5">
              <Download className="h-3.5 w-3.5" />
              <span>Download PDF</span>
            </button>
            <button
              type="button"
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-[#191E48]"
              title="Close"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {viewTab === 'interactive' && reportData ? (
          renderForensicInteractive()
        ) : viewTab === 'interactive' && verifyData ? (
          renderVerifyInteractive()
        ) : (
          <iframe src={preview.url} title={preview.filename} className="w-full h-[76vh] bg-white" />
        )}
      </div>
    </div>
  );
};
