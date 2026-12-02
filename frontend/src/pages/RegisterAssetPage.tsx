import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FileCheck,
  UploadCloud,
  ShieldCheck,
  Key,
  Blocks,
  FileText,
  AlertCircle,
  Loader2,
  CheckCircle,
  Copy,
  ExternalLink
} from 'lucide-react';
import { api } from '../services/api';
import { Asset, RegistrationReceipt } from '../types';

export const RegisterAssetPage: React.FC = () => {
  const [file, setFile] = useState<File | null>(null);
  const [claimType, setClaimType] = useState('original_creator');
  const [claimStatement, setClaimStatement] = useState(
    'I assert full authorship and provenance of this content under VERITY terms.'
  );
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [receipt, setReceipt] = useState<RegistrationReceipt | null>(null);
  const [registeredAsset, setRegisteredAsset] = useState<Asset | null>(null);
  const [anchoring, setAnchoring] = useState(false);
  const [anchorSuccess, setAnchorSuccess] = useState<string | null>(null);

  const navigate = useNavigate();

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setError(null);
      setReceipt(null);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setSubmitting(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('claim_type', claimType);
    formData.append('claim_statement', claimStatement);

    try {
      const res = await api.registerAsset(formData);
      setRegisteredAsset(res.asset);
      setReceipt(res.receipt);
    } catch (err: any) {
      setError(err.message || 'Registration failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleAnchorBlockchain = async () => {
    if (!registeredAsset) return;
    setAnchoring(true);
    try {
      const record = await api.anchorAsset(registeredAsset.id);
      setAnchorSuccess(record.transaction_hash);
    } catch (err: any) {
      setError(err.message || 'Blockchain anchoring failed.');
    } finally {
      setAnchoring(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-1.5">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
          <FileCheck className="h-3.5 w-3.5" />
          <span>MODULE B • DIGITAL AUTHORSHIP & PROVENANCE REGISTRATION</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Register Content & Anchor Provenance</h1>
        <p className="text-xs text-slate-400">
          Upload and register images, videos, or documents with account-level authorship claims,
          SHA-256 fingerprinting, Ed25519 digital signatures, and optional EVM blockchain anchoring.
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-8">
        {/* Upload Form */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-6">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <UploadCloud className="h-4 w-4 text-[#00E5FF]" />
            <span>Upload & Declare Claim</span>
          </h2>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div
              className="border-2 border-dashed border-[#2A365D] hover:border-[#00E5FF]/60 rounded-xl p-6 text-center cursor-pointer transition-colors bg-[#0B132B]"
              onClick={() => document.getElementById('asset-reg-file')?.click()}
            >
              <input
                id="asset-reg-file"
                type="file"
                accept=".png,.jpg,.jpeg,.webp,.pdf,.docx,.txt,.mp4,.mov,.webm"
                className="hidden"
                onChange={handleFileChange}
              />
              <div className="space-y-2">
                <div className="h-12 w-12 rounded-full bg-[#152140] border border-[#2A365D] flex items-center justify-center mx-auto text-[#00E5FF]">
                  <FileCheck className="h-6 w-6" />
                </div>
                <div className="text-xs text-slate-300">
                  {file ? (
                    <span className="font-semibold text-white">{file.name}</span>
                  ) : (
                    <span><strong className="text-[#00E5FF]">Click to upload</strong> or drop file here</span>
                  )}
                </div>
                <p className="text-[10px] text-slate-500">Supported: PDF, DOCX, TXT, PNG, JPG, MP4 (Max 200MB)</p>
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-300">Authorship Claim Type</label>
              <select
                value={claimType}
                onChange={(e) => setClaimType(e.target.value)}
                className="w-full bg-[#152140] border border-[#2A365D] rounded-lg px-3.5 py-2 text-xs text-white focus:outline-none focus:border-[#00E5FF]"
              >
                <option value="original_creator">Original Creator (Sole Author)</option>
                <option value="co_author">Co-Author / Contributor</option>
                <option value="authorized_distributor">Authorized Publisher / Distributor</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-300">Claim Declaration Statement</label>
              <textarea
                rows={3}
                value={claimStatement}
                onChange={(e) => setClaimStatement(e.target.value)}
                className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-3 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-[#00E5FF]"
              />
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-start space-x-2">
                <AlertCircle className="h-4 w-4 flex-shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={!file || submitting}
              className="w-full py-2.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-40 text-[#0B132B] font-bold text-xs transition-colors flex items-center justify-center space-x-2 shadow-md"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Computing Hash & Signing Statement...</span>
                </>
              ) : (
                <>
                  <ShieldCheck className="h-4 w-4" />
                  <span>Register Content & Issue Receipt</span>
                </>
              )}
            </button>
          </form>

          {/* Legal Reminder */}
          <div className="border-t border-[#1E2B4D] pt-4">
            <p className="text-[10px] text-slate-400 leading-relaxed font-mono">
              Note: Digital registration records your timestamped assertion and cryptographic commitment.
              It does NOT constitute automatic legal copyright adjudication.
            </p>
          </div>
        </div>

        {/* Certificate / Receipt Viewport (2 cols) */}
        <div className="lg:col-span-2 space-y-6">
          {receipt ? (
            <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 lg:p-8 space-y-6">
              {/* Receipt Header */}
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E2B4D] pb-6">
                <div>
                  <div className="inline-flex items-center space-x-1.5 text-xs text-emerald-400 font-medium">
                    <CheckCircle className="h-4 w-4" />
                    <span>REGISTRATION RECORD ISSUED</span>
                  </div>
                  <h2 className="text-xl font-bold text-white pt-1">{receipt.asset_uuid}</h2>
                  <p className="text-xs text-slate-400 font-mono pt-0.5">{receipt.filename}</p>
                </div>

                <div className="flex items-center space-x-3">
                  {!anchorSuccess && (
                    <button
                      onClick={handleAnchorBlockchain}
                      disabled={anchoring}
                      className="px-3.5 py-2 rounded-xl bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-50 text-[#0B132B] text-xs font-bold transition-colors flex items-center space-x-1.5 shadow-md"
                    >
                      {anchoring ? <Loader2 className="h-4 w-4 animate-spin" /> : <Blocks className="h-4 w-4" />}
                      <span>Anchor on Blockchain</span>
                    </button>
                  )}
                  <button
                    onClick={() => navigate(`/assets/${receipt.asset_id}`)}
                    className="px-3 py-2 rounded-xl bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-xs font-semibold text-slate-200 transition-colors flex items-center space-x-1.5"
                  >
                    <span>View Asset</span>
                    <ExternalLink className="h-3.5 w-3.5" />
                  </button>
                </div>
              </div>

              {/* Blockchain Anchor Confirmation Alert */}
              {anchorSuccess && (
                <div className="p-4 rounded-xl bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 text-xs space-y-1">
                  <div className="flex items-center space-x-2 font-bold text-white">
                    <Blocks className="h-4 w-4 text-[#00E5FF]" />
                    <span>Cryptographic Commitment Anchored on Blockchain</span>
                  </div>
                  <p className="font-mono text-[11px] truncate">Tx: {anchorSuccess}</p>
                </div>
              )}

              {/* Provenance Key-Value Grid */}
              <div className="grid sm:grid-cols-2 gap-4 text-xs">
                <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
                  <span className="text-[10px] text-slate-400 font-mono block">CRYPTOGRAPHIC SHA-256 DIGEST</span>
                  <p className="font-mono text-white text-[11px] break-all">{receipt.sha256}</p>
                </div>
                <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
                  <span className="text-[10px] text-slate-400 font-mono block">REGISTERING ACCOUNT</span>
                  <p className="font-mono text-white text-[11px] truncate">{receipt.registering_account}</p>
                </div>
                <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
                  <span className="text-[10px] text-slate-400 font-mono block">CLAIM TYPE</span>
                  <p className="font-semibold text-white capitalize">{receipt.claim_type.replace('_', ' ')}</p>
                </div>
                <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
                  <span className="text-[10px] text-slate-400 font-mono block">ED25519 SIGNATURE STATUS</span>
                  <p className="font-semibold text-emerald-400 flex items-center space-x-1">
                    <CheckCircle className="h-3.5 w-3.5" />
                    <span>Cryptographically Signed & Verified</span>
                  </p>
                </div>
              </div>

              {/* Digital Signature Statement Payload */}
              <div className="p-4 rounded-xl bg-[#0B132B] border border-[#1E2B4D] space-y-2">
                <div className="flex items-center justify-between text-xs font-semibold text-slate-300">
                  <span className="flex items-center space-x-1.5">
                    <Key className="h-3.5 w-3.5 text-[#00E5FF]" />
                    <span>Ed25519 Signature Statement</span>
                  </span>
                  <span className="text-[10px] font-mono text-slate-500">RAW SIGNATURE</span>
                </div>
                <p className="p-2.5 rounded bg-[#070D1D] text-[10px] font-mono text-slate-400 break-all select-all border border-[#1E2B4D]">
                  {receipt.ed25519_signature}
                </p>
              </div>

              {/* Legal Disclaimer */}
              <div className="p-3.5 rounded-xl bg-[#101A33] border border-[#1E2B4D] text-[11px] text-slate-400 leading-relaxed font-mono">
                {receipt.legal_disclaimer}
              </div>
            </div>
          ) : (
            <div className="h-full min-h-[400px] border border-dashed border-[#1E2B4D] rounded-2xl flex flex-col items-center justify-center p-8 text-center text-slate-500 space-y-3 bg-[#0A1022]">
              <FileCheck className="h-12 w-12 text-slate-600" />
              <p className="text-sm font-medium text-slate-400">No content registration submitted yet</p>
              <p className="text-xs text-slate-500 max-w-sm">
                Complete the registration form to calculate the SHA-256 fingerprint, issue a signed Ed25519 provenance receipt, and generate a tamper-evident record.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

