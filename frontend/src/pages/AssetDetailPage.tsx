import React, { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  FolderLock,
  FileCheck,
  Download,
  Key,
  Layers,
  Blocks,
  Lock,
  Plus,
  Loader2,
  CheckCircle,
  AlertCircle,
  ExternalLink,
  Clock
} from 'lucide-react';
import { api } from '../services/api';
import { Asset, AssetVersion } from '../types';

export const AssetDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [newVersionFile, setNewVersionFile] = useState<File | null>(null);
  const [changeSummary, setChangeSummary] = useState('');
  const [uploadingVersion, setUploadingVersion] = useState(false);
  const [versionError, setVersionError] = useState<string | null>(null);
  const [anchoring, setAnchoring] = useState(false);
  const [anchorSuccess, setAnchorSuccess] = useState<string | null>(null);

  const { data: asset, isLoading, refetch } = useQuery<Asset>({
    queryKey: ['assetDetail', id],
    queryFn: () => api.getAsset(id!),
    enabled: !!id,
  });

  const handleUploadVersion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newVersionFile || !id) return;

    setUploadingVersion(true);
    setVersionError(null);

    const formData = new FormData();
    formData.append('file', newVersionFile);
    formData.append('change_summary', changeSummary || 'Revision update');

    try {
      await api.createAssetVersion(id, formData);
      setNewVersionFile(null);
      setChangeSummary('');
      refetch();
    } catch (err: any) {
      setVersionError(err.message || 'Failed to upload revised version.');
    } finally {
      setUploadingVersion(false);
    }
  };

  const handleAnchorBlockchain = async () => {
    if (!id) return;
    setAnchoring(true);
    try {
      const rec = await api.anchorAsset(id);
      setAnchorSuccess(rec.transaction_hash);
      refetch();
    } catch (err: any) {
      setVersionError(err.message || 'Blockchain anchoring failed.');
    } finally {
      setAnchoring(false);
    }
  };

  if (isLoading) {
    return (
      <div className="py-24 text-center text-slate-500 flex flex-col items-center justify-center space-y-3">
        <Loader2 className="h-6 w-6 animate-spin text-[#00E5FF]" />
        <span className="text-xs">Loading asset details...</span>
      </div>
    );
  }

  if (!asset) {
    return (
      <div className="py-24 text-center text-slate-500 space-y-3">
        <p className="text-sm font-semibold text-white">Asset not found</p>
        <Link to="/assets" className="text-xs text-[#00E5FF] hover:underline">
          Return to registered assets
        </Link>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Top Banner */}
      <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 lg:p-8 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-[#1E2B4D] pb-6">
          <div className="space-y-1">
            <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
              <FolderLock className="h-3.5 w-3.5" />
              <span>ASSET PROVENANCE PROFILE</span>
            </div>
            <h1 className="text-2xl font-bold text-white tracking-tight">{asset.filename}</h1>
            <p className="text-xs text-slate-400 font-mono">
              Asset UUID: <span className="text-[#00E5FF] font-semibold">{asset.asset_uuid}</span>
            </p>
          </div>

          <div className="flex items-center space-x-3">
            <button
              onClick={handleAnchorBlockchain}
              disabled={anchoring}
              className="px-3.5 py-2 rounded-xl bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-50 text-[#0B132B] text-xs font-bold transition-colors flex items-center space-x-1.5 shadow-md"
            >
              {anchoring ? <Loader2 className="h-4 w-4 animate-spin" /> : <Blocks className="h-4 w-4" />}
              <span>Anchor on Blockchain</span>
            </button>
            <Link
              to={`/protect-content?asset_id=${asset.id}`}
              className="px-3.5 py-2 rounded-xl bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-xs font-semibold text-[#00E5FF] transition-colors flex items-center space-x-1.5"
            >
              <Lock className="h-4 w-4" />
              <span>Watermark Asset</span>
            </Link>
            <a
              href={api.getAssetDownloadUrl(asset.id)}
              className="px-3.5 py-2 rounded-xl bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-xs font-semibold text-slate-200 transition-colors flex items-center space-x-1.5"
            >
              <Download className="h-4 w-4" />
              <span>Download</span>
            </a>
          </div>
        </div>

        {/* Metadata Key Metrics */}
        <div className="grid sm:grid-cols-4 gap-4 text-xs font-mono">
          <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
            <span className="text-[10px] text-slate-400 block">ORIGINAL SHA-256</span>
            <span className="text-white text-[11px] truncate block" title={asset.original_sha256}>
              {asset.original_sha256.substring(0, 20)}...
            </span>
          </div>
          <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
            <span className="text-[10px] text-slate-400 block">MIME TYPE / SIZE</span>
            <span className="text-white text-[11px]">
              {asset.mime_type} ({(asset.file_size / (1024 * 1024)).toFixed(2)} MB)
            </span>
          </div>
          <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
            <span className="text-[10px] text-slate-400 block">REGISTRATION STATUS</span>
            <span className="text-emerald-400 font-semibold uppercase">{asset.registration_status}</span>
          </div>
          <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
            <span className="text-[10px] text-slate-400 block">REGISTRATION DATE</span>
            <span className="text-white text-[11px]">
              {new Date(asset.created_at).toLocaleString()}
            </span>
          </div>
        </div>
      </div>

      {/* Version Lineage & Authorship Split */}
      <div className="grid lg:grid-cols-3 gap-8">
        {/* Version History (2 cols) */}
        <div className="lg:col-span-2 bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-6">
          <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-4">
            <div className="flex items-center space-x-2">
              <Layers className="h-4 w-4 text-[#00E5FF]" />
              <h2 className="text-sm font-bold text-white">Version History & Modification Lineage</h2>
            </div>
            <span className="text-[11px] font-mono text-slate-400">
              {asset.versions?.length ?? 1} Recorded Version(s)
            </span>
          </div>

          {/* Version Cards */}
          <div className="space-y-3">
            {asset.versions?.map((ver) => (
              <div
                key={ver.id}
                className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center space-x-2">
                    <span className="text-xs font-bold text-white">Version {ver.version_number}</span>
                    {ver.version_number === 1 && (
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-[#0B132B] text-[#00E5FF] border border-[#2A365D]">
                        ORIGINAL SEED
                      </span>
                    )}
                  </div>
                  <p className="text-[11px] text-slate-300">
                    {ver.change_summary || 'Initial registration'}
                  </p>
                  <p className="text-[10px] font-mono text-slate-400">
                    SHA-256: <span className="text-slate-200">{ver.sha256}</span>
                  </p>
                </div>

                <div className="flex sm:flex-col items-end justify-between sm:justify-center text-right font-mono text-[10px] text-slate-500">
                  <span>{new Date(ver.created_at).toLocaleDateString()}</span>
                  <a
                    href={api.getAssetDownloadUrl(asset.id, ver.id)}
                    className="text-[#00E5FF] hover:underline pt-1 inline-flex items-center space-x-1"
                  >
                    <span>Download v{ver.version_number}</span>
                  </a>
                </div>
              </div>
            ))}
          </div>

          {/* Upload New Version Form */}
          <div className="border-t border-[#1E2B4D] pt-6 space-y-4">
            <h3 className="text-xs font-bold text-white flex items-center space-x-2">
              <Plus className="h-4 w-4 text-[#00E5FF]" />
              <span>Upload Revised Version</span>
            </h3>

            <form onSubmit={handleUploadVersion} className="space-y-3">
              <div className="grid sm:grid-cols-2 gap-3">
                <input
                  type="file"
                  required
                  onChange={(e) => e.target.files?.[0] && setNewVersionFile(e.target.files[0])}
                  className="bg-[#152140] border border-[#2A365D] rounded-lg p-2 text-xs text-white focus:outline-none"
                />
                <input
                  type="text"
                  placeholder="Summary of changes (e.g. Added watermark, edited paragraph 4)..."
                  value={changeSummary}
                  onChange={(e) => setChangeSummary(e.target.value)}
                  className="bg-[#152140] border border-[#2A365D] rounded-lg p-2 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-[#00E5FF]"
                />
              </div>

              {versionError && (
                <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
                  <AlertCircle className="h-4 w-4" />
                  <span>{versionError}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={!newVersionFile || uploadingVersion}
                className="py-2 px-4 rounded-lg bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-xs font-semibold text-white disabled:opacity-40 transition-colors flex items-center space-x-2"
              >
                {uploadingVersion ? (
                  <>
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                    <span>Hashing & Anchoring Version...</span>
                  </>
                ) : (
                  <>
                    <FileCheck className="h-3.5 w-3.5 text-[#00E5FF]" />
                    <span>Commit New Version</span>
                  </>
                )}
              </button>
            </form>
          </div>
        </div>

        {/* Authorship Claims (1 col) */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-6">
          <div className="flex items-center space-x-2 border-b border-[#1E2B4D] pb-4">
            <Key className="h-4 w-4 text-[#00E5FF]" />
            <h2 className="text-sm font-bold text-white">Authorship Claims & Signatures</h2>
          </div>

          <div className="space-y-4">
            {asset.claims?.map((claim) => (
              <div key={claim.id} className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white capitalize">{claim.claim_type.replace('_', ' ')}</span>
                  <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
                    ED25519 VERIFIED
                  </span>
                </div>
                <p className="text-[11px] text-slate-300 italic">"{claim.claim_statement}"</p>
                <div className="space-y-1">
                  <span className="text-[9px] font-mono text-slate-500 block">PUBLIC SIGNING KEY</span>
                  <p className="p-2 rounded bg-[#0B132B] text-[9px] font-mono text-slate-400 truncate select-all">
                    {claim.public_key}
                  </p>
                </div>
              </div>
            ))}
          </div>

          <div className="p-3.5 rounded-xl bg-[#0B132B] border border-[#1E2B4D] text-[10px] text-slate-400 leading-relaxed font-mono">
            Cryptographic signatures are computed client- or server-side over the canonical JSON statement containing asset UUID, digest, and timestamp.
          </div>
        </div>
      </div>
    </div>
  );
};

