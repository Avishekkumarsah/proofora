import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { FileText, Cpu, Trash2 } from 'lucide-react';
import { api } from '../services/api';
import { PageHeader } from '../components/PageHeader';
import { EmptyState } from '../components/EmptyState';
import { PdfPreviewModal } from '../components/PdfPreviewModal';
import { useToast } from '../components/Toast';

export const ReportsPage: React.FC = () => {
  const { showToast } = useToast();
  const [pdfPreview, setPdfPreview] = useState<{ url: string; filename: string } | null>(null);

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

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Scan History"
        title="AI Inspection History & PDF Reports"
        description="Re-open previous image, video, text, or URL AI scans and export downloadable PDF forensic reports."
        icon={FileText}
        actions={
          <Link to="/" className="verity-btn-primary">
            <Cpu className="h-4 w-4" />
            <span>New AI Scan</span>
          </Link>
        }
      />

      <div className="verity-card p-6 space-y-4">
        <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-3.5">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <Cpu className="h-4 w-4 text-[#00E5FF]" />
            <span>Completed Inspections</span>
          </h2>
          <span className="text-[11px] font-mono text-slate-400">{analyses.length} Total</span>
        </div>

        {isLoading ? (
          <p className="py-10 text-center text-xs text-slate-500">Loading scan history...</p>
        ) : analyses.length === 0 ? (
          <EmptyState
            icon={FileText}
            title="No Inspections Yet"
            description="Run an image, video, text, or URL check in the AI Detector to generate reports."
            minHeight="min-h-[240px]"
            action={
              <Link to="/" className="verity-btn-primary">
                <span>Open AI Detector</span>
              </Link>
            }
          />
        ) : (
          <div className="divide-y divide-[#1E2B4D]">
            {analyses.map((a: any) => {
              const verdict = a.result_preview?.verdict || a.result_preview?.overall_verdict || 'Completed';
              const aiProb =
                a.result_preview?.ai_probability ??
                a.result_preview?.average_ai_confidence ??
                a.result_preview?.confidence_score;
              const vLower = String(verdict).toLowerCase();
              const isAiRow = vLower.includes('ai-generated');
              const isCleanRow = !isAiRow && !vLower.includes('manipulat') && !vLower.includes('mixed') && !vLower.includes('possible');
              const displayVerdict = isAiRow ? 'AI-Generated' : isCleanRow ? 'Human' : verdict;
              const bestPct = aiProb !== undefined
                ? (isAiRow ? Number(aiProb) * 100 : Math.max(0, 100 - Number(aiProb) * 100))
                : undefined;
              const pillCls = isAiRow
                ? 'bg-rose-500/10 border-rose-500/35 text-rose-300'
                : isCleanRow
                ? 'bg-emerald-500/10 border-emerald-500/35 text-emerald-300'
                : 'bg-amber-500/10 border-amber-500/35 text-amber-300';
              return (
                <div key={a.id} className="py-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div className="space-y-1.5 min-w-0">
                    <Link
                      to={`/media-analysis/${a.id}`}
                      className="text-xs font-semibold text-white hover:text-[#00E5FF] block truncate"
                    >
                      {a.filename || 'Analyzed Content'}
                    </Link>
                    <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono text-slate-400">
                      <span className={`px-2 py-0.5 rounded-full border text-[10px] ${pillCls}`}>
                        {displayVerdict}
                        {bestPct !== undefined ? ` (${bestPct.toFixed(1)}% ${isAiRow ? 'AI' : 'Human'})` : ''}
                      </span>
                      <span>• {new Date(a.created_at).toLocaleString()}</span>
                    </div>
                  </div>

                  <div className="flex items-center gap-2 flex-shrink-0">
                    <Link to={`/media-analysis/${a.id}`} className="verity-btn-secondary py-1.5">
                      <span>View</span>
                    </Link>
                    <button
                      type="button"
                      onClick={async () => {
                        try {
                          if (pdfPreview) URL.revokeObjectURL(pdfPreview.url);
                          const next = await api.getForensicPdfPreview(a.id);
                          setPdfPreview(next);
                        } catch (err: any) {
                          showToast(err.message || 'Could not open PDF report', 'error');
                        }
                      }}
                      className="verity-btn-secondary py-1.5 text-[#00E5FF]"
                    >
                      <FileText className="h-3.5 w-3.5" />
                      <span>PDF</span>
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
        onClose={() => {
          if (pdfPreview) URL.revokeObjectURL(pdfPreview.url);
          setPdfPreview(null);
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
