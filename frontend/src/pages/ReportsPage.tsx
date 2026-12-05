import React, { useMemo, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { FileText, Cpu, Trash2, Search, PieChart, Eye } from 'lucide-react';
import { api } from '../services/api';
import { PageHeader } from '../components/PageHeader';
import { EmptyState } from '../components/EmptyState';
import { InteractiveReportData, PdfPreviewModal } from '../components/PdfPreviewModal';
import { useToast } from '../components/Toast';

const MiniDonut: React.FC<{ aiPct: number; color: string }> = ({ aiPct, color }) => {
  const clamped = Math.min(100, Math.max(0, aiPct));
  const r = 14;
  const circ = 2 * Math.PI * r;
  const dash = (clamped / 100) * circ;
  return (
    <div className="relative h-10 w-10 flex items-center justify-center flex-shrink-0">
      <svg viewBox="0 0 36 36" className="h-10 w-10 -rotate-90">
        <circle cx="18" cy="18" r={r} fill="none" stroke="#1E2B4D" strokeWidth="4" />
        <circle
          cx="18"
          cy="18"
          r={r}
          fill="none"
          stroke={color}
          strokeWidth="4"
          strokeDasharray={`${dash} ${circ}`}
          strokeLinecap="round"
        />
      </svg>
      <span className="absolute text-[9px] font-mono font-bold text-white">{Math.round(clamped)}%</span>
    </div>
  );
};

export const ReportsPage: React.FC = () => {
  const { showToast } = useToast();
  const [pdfPreview, setPdfPreview] = useState<{ url: string; filename: string } | null>(null);
  const [activeReportData, setActiveReportData] = useState<InteractiveReportData | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [typeFilter, setTypeFilter] = useState<'all' | 'image' | 'video' | 'document'>('all');
  const [verdictFilter, setVerdictFilter] = useState<'all' | 'ai' | 'human' | 'uncertain'>('all');

  const { data: analyses = [], isLoading, refetch } = useQuery({
    queryKey: ['analysesList'],
    queryFn: () => api.listAnalyses(),
  });

  const handleDelete = async (id: string) => {
    try {
      await api.deleteAnalysis(id);
      showToast('Scan removed from history', 'info');
      refetch();
    } catch (err: any) {
      showToast(err.message || 'Could not delete entry', 'error');
    }
  };

  const enriched = useMemo(() => {
    return analyses.map((a: any) => {
      const verdict = a.result_preview?.verdict || a.result_preview?.overall_verdict || 'Completed';
      const aiProb = Number(
        a.result_preview?.ai_probability ??
          a.result_preview?.average_ai_confidence ??
          a.result_preview?.confidence_score ??
          0,
      );
      const aiPct = Math.min(100, Math.max(0, aiProb * 100));
      const vLower = String(verdict).toLowerCase();
      const isAiRow = vLower.includes('ai-generated');
      const isUncertainRow =
        !isAiRow &&
        (vLower.includes('inconclusive') ||
          vLower.includes('manipulat') ||
          vLower.includes('mixed') ||
          vLower.includes('possible'));
      const category: 'image' | 'video' | 'document' =
        a.job_type === 'video_forensics'
          ? 'video'
          : a.job_type === 'ai_text_forensics'
          ? 'document'
          : 'image';
      const verdictBucket: 'ai' | 'human' | 'uncertain' = isAiRow
        ? 'ai'
        : isUncertainRow
        ? 'uncertain'
        : 'human';
      return {
        raw: a,
        verdict,
        aiPct,
        humanPct: Math.max(0, 100 - aiPct),
        isAiRow,
        isUncertainRow,
        category,
        verdictBucket,
      };
    });
  }, [analyses]);

  const stats = useMemo(() => {
    const total = enriched.length;
    const aiCount = enriched.filter((x) => x.verdictBucket === 'ai').length;
    const humanCount = enriched.filter((x) => x.verdictBucket === 'human').length;
    const uncCount = enriched.filter((x) => x.verdictBucket === 'uncertain').length;
    return { total, aiCount, humanCount, uncCount };
  }, [enriched]);

  const filtered = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return enriched.filter((item) => {
      if (typeFilter !== 'all' && item.category !== typeFilter) return false;
      if (verdictFilter !== 'all' && item.verdictBucket !== verdictFilter) return false;
      if (q && !(item.raw.filename || '').toLowerCase().includes(q)) return false;
      return true;
    });
  }, [enriched, searchQuery, typeFilter, verdictFilter]);

  // Overall distribution SVG pie values
  const totalSafe = Math.max(1, stats.total);
  const aiRatio = (stats.aiCount / totalSafe) * 100;
  const uncRatio = (stats.uncCount / totalSafe) * 100;
  const humRatio = (stats.humanCount / totalSafe) * 100;

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Interactive Analytics & Reports"
        title="AI Inspection History & Visual Reports"
        description="Filter completed scans, inspect interactive percentage pie breakdowns, or export official PDF forensic reports."
        icon={FileText}
        actions={
          <Link to="/media-analysis" className="verity-btn-primary">
            <Cpu className="h-4 w-4" />
            <span>New AI Scan</span>
          </Link>
        }
      />

      {/* Interactive Overview Pie Summary */}
      {stats.total > 0 && (
        <div className="verity-card p-5 grid sm:grid-cols-12 gap-5 items-center">
          <div className="sm:col-span-4 flex items-center gap-4">
            <div className="relative h-20 w-20 flex-shrink-0">
              <svg viewBox="0 0 36 36" className="h-20 w-20 -rotate-90">
                <circle cx="18" cy="18" r="14" fill="none" stroke="#10B981" strokeWidth="6" />
                <circle
                  cx="18"
                  cy="18"
                  r="14"
                  fill="none"
                  stroke="#F59E0B"
                  strokeWidth="6"
                  strokeDasharray={`${((aiRatio + uncRatio) / 100) * (2 * Math.PI * 14)} ${2 * Math.PI * 14}`}
                />
                <circle
                  cx="18"
                  cy="18"
                  r="14"
                  fill="none"
                  stroke="#F43F5E"
                  strokeWidth="6"
                  strokeDasharray={`${(aiRatio / 100) * (2 * Math.PI * 14)} ${2 * Math.PI * 14}`}
                />
              </svg>
              <div className="absolute inset-0 flex flex-col items-center justify-center">
                <span className="text-sm font-extrabold text-white">{stats.total}</span>
                <span className="text-[8px] font-mono text-slate-400">SCANS</span>
              </div>
            </div>
            <div className="space-y-1 text-xs font-mono">
              <div className="flex items-center gap-2 text-rose-300">
                <span className="h-2.5 w-2.5 rounded-sm bg-rose-500" />
                <span>AI: {stats.aiCount} ({aiRatio.toFixed(0)}%)</span>
              </div>
              <div className="flex items-center gap-2 text-amber-300">
                <span className="h-2.5 w-2.5 rounded-sm bg-amber-500" />
                <span>Inconclusive: {stats.uncCount} ({uncRatio.toFixed(0)}%)</span>
              </div>
              <div className="flex items-center gap-2 text-emerald-300">
                <span className="h-2.5 w-2.5 rounded-sm bg-emerald-500" />
                <span>Human: {stats.humanCount} ({humRatio.toFixed(0)}%)</span>
              </div>
            </div>
          </div>

          <div className="sm:col-span-8 space-y-3">
            <div className="relative">
              <Search className="absolute left-3.5 top-2.5 h-4 w-4 text-slate-500" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search reports by filename or URL..."
                className="verity-input pl-10 py-2 text-xs"
              />
            </div>

            <div className="flex flex-wrap items-center gap-2 text-[11px]">
              {(['all', 'image', 'video', 'document'] as const).map((t) => (
                <button
                  key={t}
                  type="button"
                  onClick={() => setTypeFilter(t)}
                  className={`px-2.5 py-1 rounded-lg border font-mono capitalize transition-colors ${
                    typeFilter === t
                      ? 'bg-[#00E5FF] text-slate-950 border-[#00E5FF] font-bold'
                      : 'border-[#1E2B4D] text-slate-400 hover:text-white'
                  }`}
                >
                  {t === 'all' ? 'All Types' : t}
                </button>
              ))}
              <span className="text-slate-600">|</span>
              {([
                { id: 'all', label: 'All Verdicts' },
                { id: 'ai', label: 'AI-Generated' },
                { id: 'uncertain', label: 'Inconclusive' },
                { id: 'human', label: 'Human' },
              ] as const).map((v) => (
                <button
                  key={v.id}
                  type="button"
                  onClick={() => setVerdictFilter(v.id)}
                  className={`px-2.5 py-1 rounded-lg border font-mono transition-colors ${
                    verdictFilter === v.id
                      ? 'bg-[#172447] text-[#00E5FF] border-[#00E5FF]/40 font-bold'
                      : 'border-[#1E2B4D] text-slate-400 hover:text-white'
                  }`}
                >
                  {v.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}

      <div className="verity-card p-6 space-y-4">
        <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-3.5">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <PieChart className="h-4 w-4 text-[#00E5FF]" />
            <span>Completed Inspections</span>
          </h2>
          <span className="text-[11px] font-mono text-slate-400">
            Showing {filtered.length} of {stats.total}
          </span>
        </div>

        {isLoading ? (
          <p className="py-10 text-center text-xs text-slate-500">Loading scan history...</p>
        ) : filtered.length === 0 ? (
          <EmptyState
            icon={FileText}
            title={stats.total === 0 ? 'No Inspections Yet' : 'No Matching Reports'}
            description={
              stats.total === 0
                ? 'Run an image, video, text, or URL check in the AI Detector to generate reports.'
                : 'Try clearing your search or changing the type/verdict filter.'
            }
            minHeight="min-h-[220px]"
            action={
              stats.total === 0 ? (
                <Link to="/media-analysis" className="verity-btn-primary">
                  <span>Open AI Detector</span>
                </Link>
              ) : (
                <button
                  type="button"
                  onClick={() => {
                    setSearchQuery('');
                    setTypeFilter('all');
                    setVerdictFilter('all');
                  }}
                  className="verity-btn-secondary"
                >
                  Reset Filters
                </button>
              )
            }
          />
        ) : (
          <div className="divide-y divide-[#1E2B4D]">
            {filtered.map(({ raw: a, verdict, aiPct, humanPct, isAiRow, isUncertainRow, category }) => {
              const ringColor = isAiRow ? '#F43F5E' : isUncertainRow ? '#F59E0B' : '#10B981';
              const displayPct = isAiRow || isUncertainRow ? aiPct : humanPct;
              const pillCls = isAiRow
                ? 'bg-rose-500/10 border-rose-500/35 text-rose-300'
                : isUncertainRow
                ? 'bg-amber-500/10 border-amber-500/35 text-amber-300'
                : 'bg-emerald-500/10 border-emerald-500/35 text-emerald-300';

              return (
                <div key={a.id} className="py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="flex items-center gap-3 min-w-0">
                    <MiniDonut aiPct={aiPct} color={ringColor} />
                    <div className="space-y-1 min-w-0">
                      <Link
                        to={`/media-analysis/${a.id}`}
                        className="text-xs font-semibold text-white hover:text-[#00E5FF] block truncate"
                      >
                        {a.filename || 'Analyzed Content'}
                      </Link>
                      <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono text-slate-400">
                        <span className={`px-2 py-0.5 rounded-full border text-[10px] ${pillCls}`}>
                          {verdict} ({displayPct.toFixed(1)}% {isAiRow ? 'AI' : isUncertainRow ? 'AI' : 'Human'})
                        </span>
                        <span className="uppercase">{category}</span>
                        <span>• {new Date(a.created_at).toLocaleString()}</span>
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 flex-shrink-0">
                    <Link to={`/media-analysis/${a.id}`} className="verity-btn-secondary py-1.5">
                      <Eye className="h-3.5 w-3.5" />
                      <span>Open</span>
                    </Link>
                    <button
                      type="button"
                      onClick={async () => {
                        try {
                          if (pdfPreview) URL.revokeObjectURL(pdfPreview.url);
                          const [nextPdf, fullJob] = await Promise.all([
                            api.getForensicPdfPreview(a.id),
                            a.result_preview ? Promise.resolve(null) : api.getAnalysis(a.id),
                          ]);
                          const resultPayload = a.result_preview || fullJob?.result;
                          setActiveReportData(
                            resultPayload
                              ? {
                                  filename: a.filename || 'Analyzed Content',
                                  category,
                                  result: resultPayload,
                                }
                              : null,
                          );
                          setPdfPreview(nextPdf);
                        } catch (err: any) {
                          showToast(err.message || 'Could not open interactive report', 'error');
                        }
                      }}
                      className="verity-btn-secondary py-1.5 text-[#00E5FF]"
                    >
                      <PieChart className="h-3.5 w-3.5" />
                      <span>Report / PDF</span>
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(a.id)}
                      className="p-2 rounded-xl bg-rose-500/10 hover:bg-rose-500/20 border border-rose-500/30 text-rose-300"
                      title="Delete Scan"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      <PdfPreviewModal
        preview={pdfPreview}
        reportData={activeReportData}
        onClose={() => {
          if (pdfPreview) URL.revokeObjectURL(pdfPreview.url);
          setPdfPreview(null);
          setActiveReportData(null);
        }}
        onDownload={() => {
          if (!pdfPreview) return;
          const link = document.createElement('a');
          link.href = pdfPreview.url;
          link.download = pdfPreview.filename;
          document.body.appendChild(link);
          link.click();
          link.remove();
          showToast('PDF report downloaded', 'success');
        }}
      />
    </div>
  );
};
