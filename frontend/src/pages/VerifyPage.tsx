import React, { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import {
  ShieldCheck,
  Search,
  UploadCloud,
  Loader2,
  CheckCircle2,
  AlertTriangle,
  ChevronDown,
  ChevronUp,
  FileSearch,
  Lock,
  Link2,
  FileText,
} from 'lucide-react';
import { api } from '../services/api';
import { PageHeader } from '../components/PageHeader';
import { FileDropzone } from '../components/FileDropzone';
import { CopyButton } from '../components/CopyButton';
import { PdfPreviewModal } from '../components/PdfPreviewModal';
import { useToast } from '../components/Toast';

const shortHash = (val?: string | null, head = 10, tail = 8) => {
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
      return 'Content Similarity';
  }
};

export const VerifyPage: React.FC = () => {
  const { assetUuid: paramUuid } = useParams<{ assetUuid?: string }>();
  const { showToast } = useToast();
  const [mode, setMode] = useState<'file' | 'uuid'>(paramUuid ? 'uuid' : 'file');
  const [file, setFile] = useState<File | null>(null);
  const [verifiedFile, setVerifiedFile] = useState<File | null>(null);
  const [uuidInput, setUuidInput] = useState(paramUuid || '');
  const [loading, setLoading] = useState(false);
  const [loadingPdf, setLoadingPdf] = useState(false);
  const [pdfPreview, setPdfPreview] = useState<{ url: string; filename: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [fileResult, setFileResult] = useState<any | null>(null);
  const [uuidResult, setUuidResult] = useState<any | null>(null);
  const [showTechDetails, setShowTechDetails] = useState(false);

  useEffect(() => {
    if (!paramUuid) return;
    setMode('uuid');
    setUuidInput(paramUuid);
    setLoading(true);
    setShowTechDetails(false);
    api.verifyByAssetUuid(paramUuid)
      .then(setUuidResult)
      .catch((err: any) => setError(err.message || 'Lookup failed.'))
      .finally(() => setLoading(false));
  }, [paramUuid]);

  const handleFileVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    setError(null);
    setFileResult(null);
    setUuidResult(null);
    setShowTechDetails(false);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await api.verifyUploadedFile(formData);
      setFileResult(res);
      setVerifiedFile(file);
    } catch (err: any) {
      setError(err.message || 'Verification failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleUuidVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uuidInput.trim()) return;
    setLoading(true);
    setError(null);
    setFileResult(null);
    setUuidResult(null);
    setShowTechDetails(false);
    try {
      const res = await api.verifyByAssetUuid(uuidInput.trim());
      setUuidResult(res);
    } catch (err: any) {
      setError(err.message || 'Asset UUID not found.');
    } finally {
      setLoading(false);
    }
  };

  const handleOpenFilePdf = async () => {
    if (!verifiedFile) return;
    setLoadingPdf(true);
    try {
      const formData = new FormData();
      formData.append('file', verifiedFile);
      const preview = await api.getVerifyFilePdfPreview(
        formData,
        `VERITY_Verification_${verifiedFile.name}.pdf`,
      );
      setPdfPreview(preview);
    } catch (err: any) {
      showToast(err.message || 'Failed to generate verification PDF.', 'error');
    } finally {
      setLoadingPdf(false);
    }
  };

  const handleOpenUuidPdf = async () => {
    if (!uuidResult?.asset_uuid) return;
    setLoadingPdf(true);
    try {
      const preview = await api.getVerifyUuidPdfPreview(uuidResult.asset_uuid);
      setPdfPreview(preview);
    } catch (err: any) {
      showToast(err.message || 'Failed to generate provenance PDF.', 'error');
    } finally {
      setLoadingPdf(false);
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
  };

  const handleClosePdfPreview = () => {
    if (pdfPreview) {
      URL.revokeObjectURL(pdfPreview.url);
    }
    setPdfPreview(null);
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <PageHeader
        eyebrow="Public Independent Verification"
        title="Verify Provenance, Signature & Copy Reuse"
        description="Anyone can verify a file or VERITY receipt ID without signing in: checks exact identity, digital signatures, blockchain records, and edited copies."
        icon={ShieldCheck}
      />

      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setMode('file')}
          className={mode === 'file' ? 'verity-btn-primary py-2 px-4 text-xs' : 'verity-btn-secondary py-2 px-4 text-xs'}
        >
          <UploadCloud className="h-3.5 w-3.5" />
          <span>Verify Uploaded File</span>
        </button>
        <button
          type="button"
          onClick={() => setMode('uuid')}
          className={mode === 'uuid' ? 'verity-btn-primary py-2 px-4 text-xs' : 'verity-btn-secondary py-2 px-4 text-xs'}
        >
          <Search className="h-3.5 w-3.5" />
          <span>Lookup by Receipt ID (VERITY-ASSET-...)</span>
        </button>
      </div>

      {mode === 'file' ? (
        <form onSubmit={handleFileVerify} className="verity-card p-6 space-y-4">
          <FileDropzone
            file={file}
            onFileSelect={setFile}
            label="Upload any file to verify provenance"
            hint="Checks exact match, Ed25519 signature, blockchain proof & edited copies"
          />
          <button type="submit" disabled={!file || loading} className="verity-btn-primary w-full py-3">
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            <span>{loading ? 'Verifying Provenance...' : 'Run 360° Provenance Verification'}</span>
          </button>
        </form>
      ) : (
        <form onSubmit={handleUuidVerify} className="verity-card p-6 space-y-4">
          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="text"
              value={uuidInput}
              onChange={(e) => setUuidInput(e.target.value)}
              placeholder="e.g. VERITY-ASSET-A1B2C3D4"
              className="verity-input flex-1 font-mono"
            />
            <button type="submit" disabled={!uuidInput.trim() || loading} className="verity-btn-primary py-2.5 px-5 text-xs">
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
              <span>Lookup Receipt</span>
            </button>
          </div>
        </form>
      )}

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
          {error}
        </div>
      )}

      {/* CLEAN FILE VERIFICATION RESULT */}
      {fileResult && (() => {
        const isVerifiedExact = Boolean(fileResult.exact_match_found && fileResult.signature_verified);
        const matches: any[] = Array.isArray(fileResult.perceptual_matches) ? fileResult.perceptual_matches : [];
        const hasReuse = !fileResult.exact_match_found && matches.length > 0;
        const topMatch = matches[0];

        const badgeCls = isVerifiedExact
          ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-300'
          : hasReuse
          ? 'bg-amber-500/15 border-amber-500/40 text-amber-300'
          : 'bg-slate-500/15 border-slate-500/40 text-slate-300';

        const headline = isVerifiedExact
          ? 'Verified Original Work'
          : hasReuse
          ? 'Modified / Similar Copy Found'
          : fileResult.exact_match_found
          ? 'Signature Verification Failed'
          : 'No Registered Match Found';

        const subtitle = isVerifiedExact
          ? `Exact match with registered file "${fileResult.asset?.filename}" (${fileResult.asset?.asset_uuid}).`
          : hasReuse
          ? `This file closely resembles "${topMatch.matching_filename}" (${topMatch.matching_asset_uuid}).`
          : 'No registered record or close modified copy exists in VERITY for this file.';

        return (
          <div className="verity-card p-6 space-y-5">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E2B4D] pb-4">
              <div className="flex items-start gap-3">
                <div className={`h-10 w-10 rounded-xl border flex items-center justify-center flex-shrink-0 ${badgeCls}`}>
                  {isVerifiedExact ? (
                    <CheckCircle2 className="h-5 w-5" />
                  ) : hasReuse ? (
                    <AlertTriangle className="h-5 w-5" />
                  ) : (
                    <FileSearch className="h-5 w-5" />
                  )}
                </div>
                <div>
                  <h2 className="text-lg font-bold text-white">{headline}</h2>
                  <p className="text-xs text-slate-300 mt-0.5">{subtitle}</p>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2 self-start sm:self-center">
                <span className={`px-3 py-1 rounded-full border text-[11px] font-mono font-bold ${badgeCls}`}>
                  {isVerifiedExact ? 'AUTHENTIC EXACT' : hasReuse ? `${(topMatch.similarity_score * 100).toFixed(1)}% SIMILAR` : 'UNREGISTERED'}
                </span>
                <button
                  type="button"
                  onClick={handleOpenFilePdf}
                  disabled={loadingPdf}
                  className="verity-btn-secondary py-1.5 px-3 text-xs"
                >
                  {loadingPdf ? <Loader2 className="h-3.5 w-3.5 animate-spin text-[#00E5FF]" /> : <FileText className="h-3.5 w-3.5 text-[#00E5FF]" />}
                  <span>Verification Report (PDF)</span>
                </button>
              </div>
            </div>

            {fileResult.asset && (
              <div className="grid sm:grid-cols-3 gap-3">
                <div className="verity-panel p-3.5 space-y-1">
                  <span className="text-[10px] font-mono uppercase text-slate-400 block">Receipt ID</span>
                  <span className="text-xs font-mono font-bold text-[#00E5FF]">{fileResult.asset.asset_uuid}</span>
                </div>
                <div className="verity-panel p-3.5 space-y-1">
                  <span className="text-[10px] font-mono uppercase text-slate-400 block">Digital Signature</span>
                  <span className={`text-xs font-bold flex items-center gap-1.5 ${fileResult.signature_verified ? 'text-emerald-400' : 'text-rose-400'}`}>
                    <Lock className="h-3.5 w-3.5" />
                    {fileResult.signature_verified ? 'Ed25519 Valid' : 'Invalid / Tampered'}
                  </span>
                </div>
                <div className="verity-panel p-3.5 space-y-1">
                  <span className="text-[10px] font-mono uppercase text-slate-400 block">Blockchain Proof</span>
                  <span className={`text-xs font-bold flex items-center gap-1.5 ${fileResult.blockchain_anchored ? 'text-emerald-400' : 'text-slate-400'}`}>
                    <Link2 className="h-3.5 w-3.5" />
                    {fileResult.blockchain_anchored
                      ? `Anchored (Block #${fileResult.blockchain_record?.block_number})`
                      : 'Not Anchored'}
                  </span>
                </div>
              </div>
            )}

            {hasReuse && (
              <div className="space-y-3">
                {matches.map((m, idx) => {
                  const pct = Math.min(100, Math.round(m.similarity_score * 100));
                  return (
                    <div key={idx} className="verity-panel p-4 space-y-3">
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                        <div>
                          <span className="text-[10px] font-mono uppercase text-slate-400 block">
                            Matched Registered Work
                          </span>
                          <div className="flex items-center gap-2 mt-0.5">
                            <span className="text-sm font-bold text-white">{m.matching_filename}</span>
                            <span className="text-[11px] font-mono text-[#00E5FF]">({m.matching_asset_uuid})</span>
                          </div>
                        </div>
                        <div className="text-right">
                          <span className="text-lg font-extrabold text-amber-300 font-mono">
                            {(m.similarity_score * 100).toFixed(1)}%
                          </span>
                          <span className="block text-[10px] text-slate-400">
                            {friendlyMatchLabel(m.match_type)}
                          </span>
                        </div>
                      </div>

                      <div className="h-2 rounded-full bg-[#0A1024] overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-[#00E5FF] to-amber-400 rounded-full transition-all"
                          style={{ width: `${pct}%` }}
                        />
                      </div>

                      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
                        <span>Version v{m.matching_version_number} • Registered by {m.registering_account}</span>
                        <span>{new Date(m.registered_at).toLocaleDateString()}</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            <div className="pt-1 border-t border-[#1E2B4D]">
              <button
                type="button"
                onClick={() => setShowTechDetails((v) => !v)}
                className="text-[11px] font-mono text-slate-400 hover:text-[#00E5FF] inline-flex items-center gap-1.5"
              >
                {showTechDetails ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                <span>{showTechDetails ? 'Hide Cryptographic Proofs' : 'Show Cryptographic Proofs & Hashes'}</span>
              </button>

              {showTechDetails && (
                <div className="mt-3 space-y-2 text-[11px] font-mono">
                  <div className="verity-panel p-3 flex items-center justify-between gap-2">
                    <span className="text-slate-400">Uploaded SHA-256: <span className="text-slate-200">{shortHash(fileResult.sha256, 16, 12)}</span></span>
                    <CopyButton value={fileResult.sha256} toastMessage="SHA-256 copied" />
                  </div>
                  {fileResult.blockchain_record && (
                    <div className="verity-panel p-3 flex items-center justify-between gap-2">
                      <span className="text-slate-400">Commitment: <span className="text-[#00E5FF]">{shortHash(fileResult.blockchain_record.commitment, 16, 12)}</span></span>
                      <CopyButton value={fileResult.blockchain_record.commitment} toastMessage="Commitment copied" />
                    </div>
                  )}
                  {fileResult.blockchain_record?.merkle_root && (
                    <div className="verity-panel p-3 flex items-center justify-between gap-2">
                      <span className="text-slate-400">Merkle Root: <span className="text-emerald-300">{shortHash(fileResult.blockchain_record.merkle_root, 16, 12)}</span></span>
                      <CopyButton value={fileResult.blockchain_record.merkle_root} toastMessage="Merkle root copied" />
                    </div>
                  )}
                </div>
              )}
            </div>

            <p className="text-[11px] text-slate-500">{fileResult.disclaimer}</p>
          </div>
        );
      })()}

      {/* CLEAN RECEIPT ID LOOKUP RESULT */}
      {uuidResult && (
        <div className="verity-card p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1E2B4D] pb-4">
            <div className="flex items-center gap-3">
              <div className="h-10 w-10 rounded-xl bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center text-emerald-400">
                <CheckCircle2 className="h-5 w-5" />
              </div>
              <div>
                <span className="text-[10px] font-mono text-[#00E5FF]">{uuidResult.asset_uuid}</span>
                <h2 className="text-lg font-bold text-white">{uuidResult.filename}</h2>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <span className="px-3 py-1 rounded-full text-[11px] font-mono bg-emerald-500/10 border border-emerald-500/30 text-emerald-300">
                {uuidResult.version_count} Version(s)
              </span>
              <button
                type="button"
                onClick={handleOpenUuidPdf}
                disabled={loadingPdf}
                className="verity-btn-secondary py-1.5 px-3 text-xs"
              >
                {loadingPdf ? <Loader2 className="h-3.5 w-3.5 animate-spin text-[#00E5FF]" /> : <FileText className="h-3.5 w-3.5 text-[#00E5FF]" />}
                <span>Verification Report (PDF)</span>
              </button>
            </div>
          </div>

          <div className="grid sm:grid-cols-2 gap-3">
            {uuidResult.claims?.map((c: any, idx: number) => (
              <div key={idx} className="verity-panel p-3.5 space-y-1.5">
                <div className="flex items-center justify-between text-[11px] font-mono">
                  <span className="text-slate-400 uppercase">{c.claim_type.replace(/_/g, ' ')}</span>
                  <span className={c.signature_status === 'VALID' ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'}>
                    Ed25519: {c.signature_status}
                  </span>
                </div>
                <p className="text-xs text-slate-200 leading-relaxed">{c.statement}</p>
              </div>
            ))}

            <div className="verity-panel p-3.5 space-y-1.5">
              <span className="text-[11px] font-mono text-slate-400 uppercase block">Blockchain Status</span>
              {uuidResult.blockchain_record ? (
                <>
                  <p className="text-xs font-bold text-emerald-400">
                    Confirmed On-Chain • Block #{uuidResult.blockchain_record.block_number}
                  </p>
                  <p className="text-[11px] font-mono text-slate-400">
                    Tx: {shortHash(uuidResult.blockchain_record.tx_hash, 12, 10)}
                  </p>
                </>
              ) : (
                <p className="text-xs text-slate-400">Not anchored on-chain yet</p>
              )}
            </div>
          </div>

          <div className="pt-1 border-t border-[#1E2B4D]">
            <button
              type="button"
              onClick={() => setShowTechDetails((v) => !v)}
              className="text-[11px] font-mono text-slate-400 hover:text-[#00E5FF] inline-flex items-center gap-1.5"
            >
              {showTechDetails ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
              <span>{showTechDetails ? 'Hide Technical Hashes' : 'Show Technical Hashes'}</span>
            </button>

            {showTechDetails && (
              <div className="mt-3 space-y-2 text-[11px] font-mono">
                <div className="verity-panel p-3 flex items-center justify-between gap-2">
                  <span className="text-slate-400">Original SHA-256: <span className="text-slate-200">{shortHash(uuidResult.original_sha256, 16, 12)}</span></span>
                  <CopyButton value={uuidResult.original_sha256} toastMessage="SHA-256 copied" />
                </div>
                {uuidResult.blockchain_record && (
                  <div className="verity-panel p-3 flex items-center justify-between gap-2">
                    <span className="text-slate-400">Tx Hash: <span className="text-[#00E5FF]">{shortHash(uuidResult.blockchain_record.tx_hash, 16, 12)}</span></span>
                    <CopyButton value={uuidResult.blockchain_record.tx_hash} toastMessage="Tx hash copied" />
                  </div>
                )}
              </div>
            )}
          </div>

          <p className="text-[11px] text-slate-500">{uuidResult.disclaimer}</p>
        </div>
      )}

      <PdfPreviewModal
        preview={pdfPreview}
        verifyData={fileResult || uuidResult}
        onClose={handleClosePdfPreview}
        onDownload={handleTriggerPdfDownload}
      />
    </div>
  );
};
