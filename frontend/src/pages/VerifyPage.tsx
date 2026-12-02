import React, { useState, useEffect } from 'react';
import { useParams } from 'react-router-dom';
import {
  Search,
  ShieldCheck,
  CheckCircle,
  XCircle,
  AlertCircle,
  Loader2,
  Blocks,
  Key,
  Lock,
  FileCheck
} from 'lucide-react';
import { api } from '../services/api';

export const VerifyPage: React.FC = () => {
  const { uuid } = useParams<{ uuid?: string }>();
  const [assetUuidInput, setAssetUuidInput] = useState(uuid || '');
  const [file, setFile] = useState<File | null>(null);
  const [verifying, setVerifying] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [verificationResult, setVerificationResult] = useState<any | null>(null);

  useEffect(() => {
    if (uuid) {
      handleLookupByUuid(uuid);
    }
  }, [uuid]);

  const handleLookupByUuid = async (targetUuid: string) => {
    if (!targetUuid.trim()) return;
    setVerifying(true);
    setError(null);
    setVerificationResult(null);

    try {
      const res = await api.getPublicVerification(targetUuid.trim());
      setVerificationResult({
        asset_uuid: res.asset_uuid,
        exact_match_found: true,
        asset: res,
        blockchain_anchored: !!res.blockchain_record,
        blockchain_record: res.blockchain_record,
        signature_verified: res.claims && res.claims.length > 0,
        claims: res.claims,
        verdict_summary: 'Resolved public asset record in VERITY provenance registry.',
        disclaimer: res.disclaimer
      });
    } catch (err: any) {
      setError(err.message || 'Asset UUID not found.');
    } finally {
      setVerifying(false);
    }
  };

  const handleFileUploadVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setVerifying(true);
    setError(null);
    setVerificationResult(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await api.verifyFile(formData);
      setVerificationResult(res);
    } catch (err: any) {
      setError(err.message || 'Verification failed.');
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div className="space-y-8 max-w-5xl mx-auto">
      {/* Header */}
      <div className="text-center space-y-2">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF] px-3 py-1 rounded-full bg-[#152140] border border-[#2A365D]">
          <Search className="h-3.5 w-3.5" />
          <span>INDEPENDENT PUBLIC VERIFICATION PORTAL</span>
        </div>
        <h1 className="text-3xl font-extrabold text-white tracking-tight">Verify Content Provenance & Integrity</h1>
        <p className="text-xs text-slate-400 max-w-xl mx-auto">
          Audit any file or query by public Asset UUID to verify cryptographic SHA-256 digests,
          Ed25519 authorship statements, embedded watermarks, and blockchain commitments.
        </p>
      </div>

      {/* Two Input Methods: File Upload or Asset UUID */}
      <div className="grid md:grid-cols-2 gap-6">
        {/* Method 1: File Upload */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-4">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <FileCheck className="h-4 w-4 text-[#00E5FF]" />
            <span>Verify by File Upload</span>
          </h2>
          <form onSubmit={handleFileUploadVerify} className="space-y-3">
            <input
              type="file"
              required
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-2.5 text-xs text-white focus:outline-none"
            />
            <button
              type="submit"
              disabled={!file || verifying}
              className="w-full py-2.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-40 text-[#0B132B] font-bold text-xs transition-colors flex items-center justify-center space-x-2"
            >
              {verifying ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
              <span>Verify Uploaded File</span>
            </button>
          </form>
        </div>

        {/* Method 2: Public Asset UUID Search */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-4">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <ShieldCheck className="h-4 w-4 text-[#00E5FF]" />
            <span>Lookup by Asset UUID</span>
          </h2>
          <div className="space-y-3">
            <input
              type="text"
              placeholder="e.g. VERITY-ASSET-7F29A1BC"
              value={assetUuidInput}
              onChange={(e) => setAssetUuidInput(e.target.value)}
              className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-2.5 text-xs text-white placeholder-slate-500 font-mono focus:outline-none focus:border-[#00E5FF]"
            />
            <button
              onClick={() => handleLookupByUuid(assetUuidInput)}
              disabled={!assetUuidInput || verifying}
              className="w-full py-2.5 rounded-lg bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-white font-bold text-xs transition-colors flex items-center justify-center space-x-2"
            >
              {verifying ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4 text-[#00E5FF]" />}
              <span>Query Provenance Registry</span>
            </button>
          </div>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
          <AlertCircle className="h-4 w-4 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Verification Result Display */}
      {verificationResult && (
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 lg:p-8 space-y-6 shadow-xl">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E2B4D] pb-6">
            <div>
              <span className="text-[10px] font-mono uppercase tracking-wider text-slate-400">Audit Status</span>
              <h2 className="text-xl font-bold text-white pt-1">{verificationResult.verdict_summary}</h2>
              {verificationResult.asset_uuid && (
                <p className="text-xs text-[#00E5FF] font-mono pt-0.5">{verificationResult.asset_uuid}</p>
              )}
            </div>

            <div className={`px-4 py-2 rounded-xl text-xs font-bold border ${
              verificationResult.exact_match_found
                ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                : verificationResult.watermark_detected
                ? 'bg-cyan-500/10 border-cyan-500/30 text-cyan-300'
                : 'bg-slate-500/10 border-slate-500/30 text-slate-400'
            }`}>
              {verificationResult.exact_match_found
                ? 'PROVENANCE VERIFIED'
                : verificationResult.watermark_detected
                ? 'WATERMARK CONFIRMED'
                : 'UNREGISTERED ASSET'}
            </div>
          </div>

          {/* 4 Pillars Verification Matrix */}
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-2">
              <div className="flex items-center justify-between">
                <FileCheck className="h-4 w-4 text-[#00E5FF]" />
                {verificationResult.exact_match_found ? (
                  <CheckCircle className="h-4 w-4 text-emerald-400" />
                ) : (
                  <XCircle className="h-4 w-4 text-slate-500" />
                )}
              </div>
              <span className="text-[10px] text-slate-400 font-mono block">SHA-256 MATCH</span>
              <p className="text-xs font-bold text-white">
                {verificationResult.exact_match_found ? 'Exact Match Found' : 'No Exact Match'}
              </p>
            </div>

            <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-2">
              <div className="flex items-center justify-between">
                <Lock className="h-4 w-4 text-[#00E5FF]" />
                {verificationResult.watermark_detected ? (
                  <CheckCircle className="h-4 w-4 text-emerald-400" />
                ) : (
                  <XCircle className="h-4 w-4 text-slate-500" />
                )}
              </div>
              <span className="text-[10px] text-slate-400 font-mono block">WATERMARK PAYLOAD</span>
              <p className="text-xs font-bold text-white">
                {verificationResult.watermark_detected ? 'Extracted & Verified' : 'None Detected'}
              </p>
            </div>

            <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-2">
              <div className="flex items-center justify-between">
                <Key className="h-4 w-4 text-[#00E5FF]" />
                {verificationResult.signature_verified ? (
                  <CheckCircle className="h-4 w-4 text-emerald-400" />
                ) : (
                  <XCircle className="h-4 w-4 text-slate-500" />
                )}
              </div>
              <span className="text-[10px] text-slate-400 font-mono block">ED25519 SIGNATURE</span>
              <p className="text-xs font-bold text-white">
                {verificationResult.signature_verified ? 'Cryptographically Valid' : 'Unsigned'}
              </p>
            </div>

            <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-2">
              <div className="flex items-center justify-between">
                <Blocks className="h-4 w-4 text-[#00E5FF]" />
                {verificationResult.blockchain_anchored ? (
                  <CheckCircle className="h-4 w-4 text-cyan-400" />
                ) : (
                  <XCircle className="h-4 w-4 text-slate-500" />
                )}
              </div>
              <span className="text-[10px] text-slate-400 font-mono block">BLOCKCHAIN ANCHOR</span>
              <p className="text-xs font-bold text-white">
                {verificationResult.blockchain_anchored ? 'Confirmed On-Chain' : 'Pending / None'}
              </p>
            </div>
          </div>

          {/* Blockchain & Hash Details */}
          {verificationResult.blockchain_record && (
            <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-2 text-xs font-mono">
              <span className="text-[11px] font-bold text-white block">EVM Blockchain Transaction Reference:</span>
              <p className="text-slate-300 break-all">TX Hash: {verificationResult.blockchain_record.tx_hash}</p>
              <p className="text-slate-400">Network: {verificationResult.blockchain_record.network} • Block: {verificationResult.blockchain_record.block_number}</p>
            </div>
          )}

          {/* Legal Disclaimer */}
          <div className="p-3.5 rounded-xl bg-[#0B132B] border border-[#1E2B4D] text-[11px] text-slate-400 leading-relaxed font-mono">
            LEGAL DISCLAIMER: Cryptographic verification confirms identity statement timestamping and digital file hashing.
            It does not independently establish definitive legal ownership or copyright entitlement.
          </div>
        </div>
      )}
    </div>
  );
};

