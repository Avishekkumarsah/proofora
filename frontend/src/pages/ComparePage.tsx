import React, { useState } from 'react';
import { Split, AlertCircle, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { PageHeader } from '../components/PageHeader';
import { FileDropzone } from '../components/FileDropzone';
import { CopyButton } from '../components/CopyButton';

export const ComparePage: React.FC = () => {
  const [fileA, setFileA] = useState<File | null>(null);
  const [fileB, setFileB] = useState<File | null>(null);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [comparisonResult, setComparisonResult] = useState<any | null>(null);

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fileA || !fileB) return;

    setComparing(true);
    setError(null);
    setComparisonResult(null);

    const formData = new FormData();
    formData.append('file_a', fileA);
    formData.append('file_b', fileB);

    try {
      const res = await api.compareFiles(formData);
      setComparisonResult(res);
    } catch (err: any) {
      setError(err.message || 'Comparison failed.');
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Differential Inspection"
        title="Side-by-Side Content Comparison"
        description="Compare two files directly for bit-level SHA-256 identity, perceptual image/video distance, or document n-gram passage overlap."
        icon={Split}
      />

      <form onSubmit={handleCompare} className="space-y-5">
        <div className="grid md:grid-cols-2 gap-6">
          <div className="verity-card p-6 space-y-3">
            <div className="flex items-center space-x-2 text-sm font-bold text-white">
              <span className="h-5 w-5 rounded-full bg-[#14203D] border border-[#26355D] text-[11px] font-mono text-[#00E5FF] flex items-center justify-center">
                A
              </span>
              <span>Original / Reference File</span>
            </div>
            <FileDropzone
              file={fileA}
              onFileSelect={setFileA}
              compact
              label="Select File A"
              hint="Image, video, PDF, DOCX, or TXT"
            />
          </div>

          <div className="verity-card p-6 space-y-3">
            <div className="flex items-center space-x-2 text-sm font-bold text-white">
              <span className="h-5 w-5 rounded-full bg-[#14203D] border border-[#26355D] text-[11px] font-mono text-[#00E5FF] flex items-center justify-center">
                B
              </span>
              <span>Candidate / Modified File</span>
            </div>
            <FileDropzone
              file={fileB}
              onFileSelect={setFileB}
              compact
              label="Select File B"
              hint="Image, video, PDF, DOCX, or TXT"
            />
          </div>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
            <AlertCircle className="h-4 w-4" />
            <span>{error}</span>
          </div>
        )}

        <button type="submit" disabled={!fileA || !fileB || comparing} className="verity-btn-primary w-full py-3">
          {comparing ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Comparing Digests & Perceptual Distances...</span>
            </>
          ) : (
            <>
              <Split className="h-4 w-4" />
              <span>Run Differential Comparison</span>
            </>
          )}
        </button>
      </form>

      {comparisonResult && (
        <div className="verity-card p-6 lg:p-7 space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E2B4D] pb-5">
            <div>
              <span className="text-[10px] font-mono uppercase text-slate-400">Technique Applied</span>
              <h2 className="text-xl font-bold text-white pt-0.5">{comparisonResult.comparison_technique}</h2>
              <p className="text-xs text-slate-400 font-mono pt-0.5">
                Exact binary match: {comparisonResult.exact_binary_match ? 'YES' : 'NO'}
              </p>
            </div>

            <div className={`px-4 py-2 rounded-xl text-center border font-mono ${
              comparisonResult.similarity_score > 0.8
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                : comparisonResult.similarity_score > 0.4
                ? 'bg-amber-500/10 border-amber-500/30 text-amber-300'
                : 'bg-slate-500/10 border-slate-500/30 text-slate-300'
            }`}>
              <span className="block text-[9px] text-slate-400 uppercase">Similarity</span>
              <span className="text-lg font-bold">{(comparisonResult.similarity_score * 100).toFixed(1)}%</span>
            </div>
          </div>

          <div className="h-2 rounded-full bg-[#121D3A] overflow-hidden">
            <div
              className="h-full bg-[#00E5FF] transition-all"
              style={{ width: `${Math.round(comparisonResult.similarity_score * 100)}%` }}
            />
          </div>

          <div className="grid sm:grid-cols-2 gap-4 text-xs font-mono">
            <div className="verity-panel p-3.5 space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-[10px] text-slate-400 font-semibold">FILE A SHA-256</span>
                <CopyButton value={comparisonResult.file_a.sha256} toastMessage="File A hash copied" />
              </div>
              <p className="text-white text-[11px] break-all">{comparisonResult.file_a.sha256}</p>
            </div>
            <div className="verity-panel p-3.5 space-y-1">
              <div className="flex items-center justify-between">
                <span className="text-[10px] text-slate-400 font-semibold">FILE B SHA-256</span>
                <CopyButton value={comparisonResult.file_b.sha256} toastMessage="File B hash copied" />
              </div>
              <p className="text-white text-[11px] break-all">{comparisonResult.file_b.sha256}</p>
            </div>
          </div>

          <div className="verity-panel p-4 space-y-2">
            <span className="text-xs font-semibold text-white">Findings</span>
            <ul className="text-xs text-slate-300 space-y-1 list-disc list-inside">
              {comparisonResult.findings.map((f: string, i: number) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          </div>

          {comparisonResult.evidence && (
            <div className="p-4 rounded-xl bg-[#091127] border border-[#1E2B4D] space-y-2.5">
              <span className="text-xs font-semibold text-white block">Quantitative Evidence</span>
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3 text-xs font-mono">
                {Object.entries(comparisonResult.evidence).map(([k, v]) => (
                  <div key={k} className="verity-panel p-2.5">
                    <span className="text-[10px] text-slate-400 uppercase block">{k.replace(/_/g, ' ')}</span>
                    <span className="text-[#00E5FF] break-all">{String(v)}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
