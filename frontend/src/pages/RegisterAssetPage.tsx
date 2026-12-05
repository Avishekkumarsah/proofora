import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  FileCheck2,
  ShieldCheck,
  Loader2,
  AlertCircle,
  KeyRound,
  ArrowRight,
  Download,
  ChevronDown,
  ChevronUp,
} from 'lucide-react';
import { api } from '../services/api';
import { Asset, RegistrationReceipt } from '../types';
import { PageHeader } from '../components/PageHeader';
import { FileDropzone } from '../components/FileDropzone';
import { CopyButton } from '../components/CopyButton';
import { useToast } from '../components/Toast';

export const RegisterAssetPage: React.FC = () => {
  const { showToast } = useToast();
  const [file, setFile] = useState<File | null>(null);
  const [claimType, setClaimType] = useState('original_creator');
  const [claimStatement, setClaimStatement] = useState(
    'I assert original digital authorship and provenance of this work under VERITY.',
  );
  const [anchorImmediately, setAnchorImmediately] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showRawProofs, setShowRawProofs] = useState(false);
  const [registered, setRegistered] = useState<{
    asset: Asset;
    receipt: RegistrationReceipt;
    txHash?: string;
    blockNumber?: number | null;
  } | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setSubmitting(true);
    setError(null);
    setRegistered(null);

    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('claim_type', claimType);
      formData.append('claim_statement', claimStatement);

      const res = await api.registerAsset(formData);
      let txHash: string | undefined;
      let blockNumber: number | null | undefined;

      if (anchorImmediately) {
        const bc = await api.anchorAssetToBlockchain(res.asset.id);
        txHash = bc.transaction_hash;
        blockNumber = bc.block_number;
      }

      setRegistered({ ...res, txHash, blockNumber });
      showToast('Asset registered with Ed25519 signature!', 'success');
    } catch (err: any) {
      setError(err.message || 'Registration failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDownloadReceiptJson = () => {
    if (!registered) return;
    const blob = new Blob([JSON.stringify(registered.receipt, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${registered.asset.asset_uuid}_receipt.json`;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 10000);
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <PageHeader
        eyebrow="Digital Authorship & Provenance"
        title="Register & Sign Original Work"
        description="Compute SHA-256 & perceptual fingerprints, issue an Ed25519 cryptographically signed receipt, and anchor a tamper-proof commitment on the blockchain."
        icon={FileCheck2}
      />

      <form onSubmit={handleSubmit} className="verity-card p-6 space-y-5">
        <FileDropzone
          file={file}
          onFileSelect={setFile}
          label="Select work to register"
          hint="Images, videos, PDFs, DOCX, or TXT (up to 200 MB)"
        />

        <div className="grid sm:grid-cols-2 gap-4">
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-300">Authorship Claim Role</label>
            <select
              value={claimType}
              onChange={(e) => setClaimType(e.target.value)}
              className="verity-input"
            >
              <option value="original_creator">Original Creator</option>
              <option value="co_author">Co-Author / Contributor</option>
              <option value="authorized_distributor">Authorized Publisher / Institution</option>
            </select>
          </div>

          <div className="flex items-end pb-2">
            <label className="flex items-center space-x-2.5 cursor-pointer text-xs text-slate-300">
              <input
                type="checkbox"
                checked={anchorImmediately}
                onChange={(e) => setAnchorImmediately(e.target.checked)}
                className="rounded border-[#2A3963] bg-[#0B132B] text-[#00E5FF]"
              />
              <span>Immediately anchor hash commitment to Blockchain</span>
            </label>
          </div>
        </div>

        <div className="space-y-1.5">
          <label className="block text-xs font-medium text-slate-300">Signed Claim Statement</label>
          <textarea
            rows={2}
            required
            value={claimStatement}
            onChange={(e) => setClaimStatement(e.target.value)}
            className="verity-input"
          />
        </div>

        {error && (
          <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
            <AlertCircle className="h-4 w-4 flex-shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <button type="submit" disabled={!file || submitting} className="verity-btn-primary w-full py-3">
          {submitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Fingerprinting, Signing & Anchoring...</span>
            </>
          ) : (
            <>
              <KeyRound className="h-4 w-4" />
              <span>Sign & Register Asset</span>
            </>
          )}
        </button>
      </form>

      {registered && (
        <div className="verity-card p-6 space-y-5 border-emerald-500/30">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1E2B4D] pb-4">
            <div className="flex items-center space-x-3">
              <div className="h-10 w-10 rounded-xl bg-emerald-500/15 border border-emerald-500/40 flex items-center justify-center text-emerald-400">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <span className="text-[10px] font-mono uppercase text-emerald-400">Signed Provenance Receipt</span>
                <h2 className="text-lg font-bold text-white">{registered.asset.asset_uuid}</h2>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button type="button" onClick={handleDownloadReceiptJson} className="verity-btn-secondary py-2 px-3 text-xs">
                <Download className="h-3.5 w-3.5 text-[#00E5FF]" />
                <span>Download Receipt</span>
              </button>
              <Link to={`/verify/${registered.asset.asset_uuid}`} className="verity-btn-primary py-2 px-3 text-xs">
                <span>Public Verify</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
          </div>

          <div className="grid sm:grid-cols-3 gap-3 text-xs">
            <div className="verity-panel p-3.5 space-y-1">
              <span className="text-[10px] font-mono text-slate-400 block uppercase">Signature</span>
              <p className="text-emerald-400 font-bold">
                {registered.receipt.signature_verification_status ? 'Ed25519 Valid' : 'Invalid'}
              </p>
            </div>
            <div className="verity-panel p-3.5 space-y-1">
              <span className="text-[10px] font-mono text-slate-400 block uppercase">Registered By</span>
              <p className="text-white truncate">{registered.receipt.registering_account}</p>
            </div>
            <div className="verity-panel p-3.5 space-y-1">
              <span className="text-[10px] font-mono text-slate-400 block uppercase">Blockchain Status</span>
              <p className={registered.txHash ? 'text-emerald-400 font-bold' : 'text-slate-400'}>
                {registered.txHash ? `Block #${registered.blockNumber}` : 'Pending Anchor'}
              </p>
            </div>
          </div>

          <div className="pt-1 border-t border-[#1E2B4D]">
            <button
              type="button"
              onClick={() => setShowRawProofs((v) => !v)}
              className="text-[11px] font-mono text-slate-400 hover:text-[#00E5FF] inline-flex items-center gap-1.5"
            >
              {showRawProofs ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
              <span>{showRawProofs ? 'Hide Cryptographic Proofs' : 'Show Cryptographic Proofs & Hashes'}</span>
            </button>

            {showRawProofs && (
              <div className="mt-3 space-y-2 text-[11px] font-mono">
                <div className="verity-panel p-3 flex items-center justify-between gap-2">
                  <span className="text-slate-400 truncate">SHA-256: <span className="text-white">{registered.receipt.sha256}</span></span>
                  <CopyButton value={registered.receipt.sha256} toastMessage="SHA-256 copied" />
                </div>
                <div className="verity-panel p-3 flex items-center justify-between gap-2">
                  <span className="text-slate-400 truncate">Ed25519 Sig: <span className="text-[#00E5FF]">{registered.receipt.ed25519_signature}</span></span>
                  <CopyButton value={registered.receipt.ed25519_signature} toastMessage="Signature copied" />
                </div>
                {registered.txHash && (
                  <div className="verity-panel p-3 flex items-center justify-between gap-2">
                    <span className="text-slate-400 truncate">Tx Hash: <span className="text-emerald-300">{registered.txHash}</span></span>
                    <CopyButton value={registered.txHash} toastMessage="Tx hash copied" />
                  </div>
                )}
              </div>
            )}
          </div>

          <p className="text-[11px] text-slate-500 leading-relaxed">{registered.receipt.legal_disclaimer}</p>
        </div>
      )}
    </div>
  );
};
