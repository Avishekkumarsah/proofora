import React, { useState } from 'react';
import {
  Split,
  FileCheck,
  Search,
  CheckCircle,
  AlertCircle,
  Loader2,
  ArrowRight,
  Layers,
  FileText,
  FileImage
} from 'lucide-react';
import { api } from '../services/api';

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
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-1.5">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
          <Split className="h-3.5 w-3.5" />
          <span>MODULE D • REUSE & DIFFERENTIAL INSPECTION</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Side-by-Side Content Comparison</h1>
        <p className="text-xs text-slate-400">
          Directly compare two files to evaluate bit-level SHA-256 identity, visual perceptual Hamming distance,
          or document n-gram passage lexical overlap.
        </p>
      </div>

      {/* Upload Dual Cards */}
      <form onSubmit={handleCompare} className="space-y-6">
        <div className="grid md:grid-cols-2 gap-6">
          {/* File A */}
          <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-4">
            <h2 className="text-sm font-bold text-white flex items-center space-x-2">
              <span className="h-5 w-5 rounded-full bg-[#152140] border border-[#2A365D] text-[11px] font-mono text-[#00E5FF] flex items-center justify-center">
                A
              </span>
              <span>Primary / Original File</span>
            </h2>
            <input
              type="file"
              required
              onChange={(e) => setFileA(e.target.files?.[0] || null)}
              className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-3 text-xs text-white focus:outline-none"
            />
            {fileA && (
              <p className="text-xs text-slate-400 font-mono">
                {fileA.name} ({(fileA.size / (1024 * 1024)).toFixed(2)} MB)
              </p>
            )}
          </div>

          {/* File B */}
          <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-4">
            <h2 className="text-sm font-bold text-white flex items-center space-x-2">
              <span className="h-5 w-5 rounded-full bg-[#152140] border border-[#2A365D] text-[11px] font-mono text-[#00E5FF] flex items-center justify-center">
                B
              </span>
              <span>Candidate / Transformed File</span>
            </h2>
            <input
              type="file"
              required
              onChange={(e) => setFileB(e.target.files?.[0] || null)}
              className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-3 text-xs text-white focus:outline-none"
            />
            {fileB && (
              <p className="text-xs text-slate-400 font-mono">
                {fileB.name} ({(fileB.size / (1024 * 1024)).toFixed(2)} MB)
              </p>
            )}
          </div>
        </div>

        {error && (
          <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
            <AlertCircle className="h-4 w-4" />
            <span>{error}</span>
          </div>
        )}

        <button
          type="submit"
          disabled={!fileA || !fileB || comparing}
          className="w-full py-3 rounded-xl bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-40 text-[#0B132B] font-bold text-xs transition-colors flex items-center justify-center space-x-2 shadow-md"
        >
          {comparing ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Comparing Structures & Perceptual Distances...</span>
            </>
          ) : (
            <>
              <Split className="h-4 w-4" />
              <span>Execute Differential Comparison</span>
            </>
          )}
        </button>
      </form>

      {/* Comparison Results */}
      {comparisonResult && (
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 lg:p-8 space-y-6 shadow-xl">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E2B4D] pb-6">
            <div>
              <span className="text-[10px] font-mono uppercase text-slate-400">Technique Applied</span>
              <h2 className="text-xl font-bold text-white pt-1">{comparisonResult.comparison_technique}</h2>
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
              <span className="block text-[10px] text-slate-400">SIMILARITY SCORE</span>
              <span className="text-lg font-bold">{(comparisonResult.similarity_score * 100).toFixed(1)}%</span>
            </div>
          </div>

          {/* SHA-256 side by side */}
          <div className="grid sm:grid-cols-2 gap-4 text-xs font-mono">
            <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
              <span className="text-[10px] text-slate-400 block font-semibold">FILE A SHA-256</span>
              <p className="text-white text-[11px] break-all">{comparisonResult.file_a.sha256}</p>
            </div>
            <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
              <span className="text-[10px] text-slate-400 block font-semibold">FILE B SHA-256</span>
              <p className="text-white text-[11px] break-all">{comparisonResult.file_b.sha256}</p>
            </div>
          </div>

          {/* Findings */}
          <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-2">
            <span className="text-xs font-semibold text-white">Comparative Findings:</span>
            <ul className="text-xs text-slate-300 space-y-1 list-disc list-inside">
              {comparisonResult.findings.map((f: string, i: number) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
};

