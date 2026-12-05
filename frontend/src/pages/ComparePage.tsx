import React, { useState } from 'react';
import { Split, AlertCircle, Loader2, Search, CheckCircle2, ChevronDown, ChevronUp } from 'lucide-react';
import { api } from '../services/api';
import { ReuseCheckResult } from '../types';
import { PageHeader } from '../components/PageHeader';
import { FileDropzone } from '../components/FileDropzone';
import { CopyButton } from '../components/CopyButton';

const shortHash = (val?: string | null, head = 12, tail = 8) => {
  if (!val) return '—';
  return val.length > head + tail + 3 ? `${val.slice(0, head)}...${val.slice(-tail)}` : val;
};

const friendlyMatchLabel = (matchType?: string) => {
  switch (matchType) {
    case 'exact_sha256':
      return 'Exact Binary Match';
    case 'perceptual_hash':
      return 'Visual Layout Match';
    case 'video_frame_match':
      return 'Video Keyframe Match';
    case 'document_lexical_overlap':
    case 'document_semantic_similarity':
      return 'Text & Meaning Match';
    default:
      return 'Similarity Match';
  }
};

export const ComparePage: React.FC = () => {
  const [tab, setTab] = useState<'pair' | 'registry'>('pair');
  const [fileA, setFileA] = useState<File | null>(null);
  const [fileB, setFileB] = useState<File | null>(null);
  const [queryFile, setQueryFile] = useState<File | null>(null);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [comparisonResult, setComparisonResult] = useState<any | null>(null);
  const [reuseResult, setReuseResult] = useState<ReuseCheckResult | null>(null);
  const [showTech, setShowTech] = useState(false);

  const handleCompare = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fileA || !fileB) return;

    setComparing(true);
    setError(null);
    setComparisonResult(null);
    setShowTech(false);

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

  const handleRegistrySearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!queryFile) return;

    setComparing(true);
    setError(null);
    setReuseResult(null);
    setShowTech(false);

    const formData = new FormData();
    formData.append('file', queryFile);

    try {
      const res = await api.checkFileReuse(formData, 0.45);
      setReuseResult(res);
    } catch (err: any) {
      setError(err.message || 'Registry search failed.');
    } finally {
      setComparing(false);
    }
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <PageHeader
        eyebrow="Copy & Reuse Detection"
        title="Differential Compare & Registry Search"
        description="Compare two files side-by-side or scan all registered works for exact duplicates, cropped images, or paraphrased documents."
        icon={Split}
      />

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => {
            setTab('pair');
            setError(null);
          }}
          className={tab === 'pair' ? 'verity-btn-primary py-2 px-4 text-xs' : 'verity-btn-secondary py-2 px-4 text-xs'}
        >
          <Split className="h-3.5 w-3.5" />
          <span>Side-by-Side 2-File Compare</span>
        </button>
        <button
          type="button"
          onClick={() => {
            setTab('registry');
            setError(null);
          }}
          className={tab === 'registry' ? 'verity-btn-primary py-2 px-4 text-xs' : 'verity-btn-secondary py-2 px-4 text-xs'}
        >
          <Search className="h-3.5 w-3.5" />
          <span>Search Registered Works</span>
        </button>
      </div>

      {tab === 'pair' ? (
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
                <span>Comparing Files...</span>
              </>
            ) : (
              <>
                <Split className="h-4 w-4" />
                <span>Run Differential Comparison</span>
              </>
            )}
          </button>
        </form>
      ) : (
        <form onSubmit={handleRegistrySearch} className="verity-card p-6 space-y-4">
          <FileDropzone
            file={queryFile}
            onFileSelect={setQueryFile}
            label="Upload file to scan against registered VERITY works"
            hint="Detects exact duplicates as well as cropped, recompressed, or paraphrased copies"
          />
          {error && (
            <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
              <AlertCircle className="h-4 w-4" />
              <span>{error}</span>
            </div>
          )}
          <button type="submit" disabled={!queryFile || comparing} className="verity-btn-primary w-full py-3">
            {comparing ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                <span>Scanning Registered Works...</span>
              </>
            ) : (
              <>
                <Search className="h-4 w-4" />
                <span>Search Registered Works</span>
              </>
            )}
          </button>
        </form>
      )}

      {tab === 'pair' && comparisonResult && (
        <div className="verity-card p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E2B4D] pb-4">
            <div>
              <span className="text-[10px] font-mono uppercase text-slate-400">Comparison Summary</span>
              <h2 className="text-lg font-bold text-white pt-0.5">
                {comparisonResult.exact_binary_match
                  ? 'Files Are Bit-for-Bit Identical'
                  : comparisonResult.similarity_score >= 0.65
                  ? 'High Similarity Detected'
                  : comparisonResult.similarity_score >= 0.4
                  ? 'Moderate Similarity Detected'
                  : 'Files Appear Distinct'}
              </h2>
              <p className="text-xs text-slate-400 pt-0.5">{comparisonResult.comparison_technique}</p>
            </div>

            <div className={`px-4 py-2 rounded-xl text-center border font-mono ${
              comparisonResult.similarity_score > 0.75
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300'
                : comparisonResult.similarity_score > 0.4
                ? 'bg-amber-500/10 border-amber-500/30 text-amber-300'
                : 'bg-slate-500/10 border-slate-500/30 text-slate-300'
            }`}>
              <span className="block text-[9px] text-slate-400 uppercase">Similarity</span>
              <span className="text-xl font-bold">{(comparisonResult.similarity_score * 100).toFixed(1)}%</span>
            </div>
          </div>

          <div className="h-2 rounded-full bg-[#121D3A] overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-[#00E5FF] to-emerald-400 transition-all"
              style={{ width: `${Math.round(comparisonResult.similarity_score * 100)}%` }}
            />
          </div>

          <div className="verity-panel p-4 space-y-1.5">
            <span className="text-xs font-semibold text-white">Key Findings</span>
            <ul className="text-xs text-slate-300 space-y-1 list-disc list-inside">
              {comparisonResult.findings.map((f: string, i: number) => (
                <li key={i}>{f}</li>
              ))}
            </ul>
          </div>

          <div className="pt-1 border-t border-[#1E2B4D]">
            <button
              type="button"
              onClick={() => setShowTech((v) => !v)}
              className="text-[11px] font-mono text-slate-400 hover:text-[#00E5FF] inline-flex items-center gap-1.5"
            >
              {showTech ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
              <span>{showTech ? 'Hide Technical Metrics & Hashes' : 'Show Technical Metrics & Hashes'}</span>
            </button>

            {showTech && (
              <div className="mt-3 space-y-3 text-xs font-mono">
                <div className="grid sm:grid-cols-2 gap-3">
                  <div className="verity-panel p-3 flex items-center justify-between gap-2">
                    <span className="text-slate-400">File A: <span className="text-white">{shortHash(comparisonResult.file_a.sha256)}</span></span>
                    <CopyButton value={comparisonResult.file_a.sha256} toastMessage="File A hash copied" />
                  </div>
                  <div className="verity-panel p-3 flex items-center justify-between gap-2">
                    <span className="text-slate-400">File B: <span className="text-white">{shortHash(comparisonResult.file_b.sha256)}</span></span>
                    <CopyButton value={comparisonResult.file_b.sha256} toastMessage="File B hash copied" />
                  </div>
                </div>
                {comparisonResult.evidence && (
                  <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
                    {Object.entries(comparisonResult.evidence).map(([k, v]) => (
                      <div key={k} className="verity-panel p-2.5">
                        <span className="text-[10px] text-slate-400 uppercase block">{k.replace(/_/g, ' ')}</span>
                        <span className="text-[#00E5FF] break-all">{String(v)}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {tab === 'registry' && reuseResult && (
        <div className="verity-card p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-4">
            <div>
              <span className="text-[10px] font-mono uppercase text-slate-400">Registry Reuse Scan</span>
              <h2 className="text-lg font-bold text-white">
                {reuseResult.total_candidates_found > 0
                  ? `${reuseResult.total_candidates_found} Matching Registered Work(s) Found`
                  : 'No Registered Reuse Found'}
              </h2>
            </div>
            {reuseResult.total_candidates_found === 0 && <CheckCircle2 className="h-6 w-6 text-emerald-400" />}
          </div>

          {reuseResult.matches.map((m, idx) => {
            const pct = Math.min(100, Math.round(m.similarity_score * 100));
            return (
              <div key={idx} className="verity-panel p-4 space-y-2.5 text-xs">
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <span className="text-sm font-bold text-white">{m.matching_filename}</span>
                    <span className="ml-2 text-[11px] font-mono text-[#00E5FF]">
                      ({m.matching_asset_uuid} • v{m.matching_version_number})
                    </span>
                  </div>
                  <span className="px-2.5 py-0.5 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-300 font-mono font-bold self-start">
                    {(m.similarity_score * 100).toFixed(1)}% • {friendlyMatchLabel(m.match_type)}
                  </span>
                </div>
                <div className="h-1.5 rounded-full bg-[#0A1024] overflow-hidden">
                  <div className="h-full bg-gradient-to-r from-[#00E5FF] to-amber-400" style={{ width: `${pct}%` }} />
                </div>
                <p className="text-[11px] text-slate-400">
                  Registered by {m.registering_account} on {new Date(m.registered_at).toLocaleDateString()}
                </p>
              </div>
            );
          })}

          <p className="text-[11px] text-slate-500">{reuseResult.disclaimer}</p>
        </div>
      )}
    </div>
  );
};
