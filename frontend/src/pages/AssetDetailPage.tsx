import React, { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  FileCheck2,
  GitBranch,
  Link2,
  Loader2,
  ShieldCheck,
  Upload,
  AlertCircle,
} from 'lucide-react';
import { api } from '../services/api';
import { PageHeader } from '../components/PageHeader';
import { CopyButton } from '../components/CopyButton';
import { FileDropzone } from '../components/FileDropzone';
import { useToast } from '../components/Toast';

export const AssetDetailPage: React.FC = () => {
  const { id = '' } = useParams<{ id: string }>();
  const { showToast } = useToast();
  const [revFile, setRevFile] = useState<File | null>(null);
  const [changeSummary, setChangeSummary] = useState('');
  const [uploadingRev, setUploadingRev] = useState(false);
  const [anchoring, setAnchoring] = useState(false);
  const [anchorTx, setAnchorTx] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const { data: asset, isLoading, refetch } = useQuery({
    queryKey: ['assetDetail', id],
    queryFn: () => api.getAsset(id),
    enabled: Boolean(id),
  });

  const handleAnchor = async () => {
    if (!asset) return;
    setAnchoring(true);
    setError(null);
    try {
      const rec = await api.anchorAssetToBlockchain(asset.id);
      setAnchorTx(rec.transaction_hash);
      showToast(`Anchored to block #${rec.block_number}`, 'success');
    } catch (err: any) {
      setError(err.message || 'Blockchain anchoring failed.');
    } finally {
      setAnchoring(false);
    }
  };

  const handleAddVersion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!asset || !revFile) return;
    setUploadingRev(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('file', revFile);
      formData.append('change_summary', changeSummary || 'Updated revision');
      await api.createAssetVersion(asset.id, formData);
      setRevFile(null);
      setChangeSummary('');
      showToast('New version linked cleanly!', 'success');
      refetch();
    } catch (err: any) {
      setError(err.message || 'Failed to add version.');
    } finally {
      setUploadingRev(false);
    }
  };

  if (isLoading || !asset) {
    return (
      <div className="verity-card p-10 flex items-center justify-center text-xs text-slate-400 font-mono">
        <Loader2 className="h-4 w-4 animate-spin mr-2 text-[#00E5FF]" /> Loading asset provenance...
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl">
      <PageHeader
        eyebrow={asset.asset_uuid}
        title={asset.filename}
        description="Ed25519 authorship claim details, non-destructive version lineage, and blockchain commitment controls."
        icon={FileCheck2}
        actions={
          <div className="flex items-center gap-2">
            <button onClick={handleAnchor} disabled={anchoring} className="verity-btn-secondary py-2 px-3 text-xs">
              {anchoring ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Link2 className="h-3.5 w-3.5 text-[#00E5FF]" />}
              <span>Anchor Latest Version</span>
            </button>
            <Link to={`/verify/${asset.asset_uuid}`} className="verity-btn-primary py-2 px-3 text-xs">
              <ShieldCheck className="h-3.5 w-3.5" />
              <span>Open Public Verify</span>
            </Link>
          </div>
        }
      />

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
          <AlertCircle className="h-4 w-4" />
          <span>{error}</span>
        </div>
      )}

      {anchorTx && (
        <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs font-mono flex items-center justify-between">
          <span className="truncate">Anchored Tx: {anchorTx}</span>
          <CopyButton value={anchorTx} toastMessage="Transaction hash copied" />
        </div>
      )}

      <div className="grid md:grid-cols-2 gap-6">
        <div className="verity-card p-5 space-y-4">
          <h2 className="text-sm font-bold text-white flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
            <span>Ed25519 Authorship Claims</span>
          </h2>
          {asset.claims.map((c) => (
            <div key={c.id} className="verity-panel p-4 space-y-2 text-xs font-mono">
              <div className="flex items-center justify-between">
                <span className="text-[#00E5FF] uppercase font-bold">{c.claim_type}</span>
                <span className="text-emerald-400">{c.status.toUpperCase()}</span>
              </div>
              <p className="font-sans text-slate-200">{c.claim_statement}</p>
              <div className="pt-1 border-t border-[#1E2B4D]">
                <span className="text-[10px] text-slate-400 block">SIGNATURE</span>
                <p className="text-[10px] text-slate-300 break-all">{c.signature}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="verity-card p-5 space-y-4">
          <h2 className="text-sm font-bold text-white flex items-center gap-2">
            <GitBranch className="h-4 w-4 text-[#00E5FF]" />
            <span>Version Lineage ({asset.versions.length})</span>
          </h2>
          <div className="space-y-2.5">
            {asset.versions.map((v) => (
              <div key={v.id} className="verity-panel p-3.5 space-y-1 text-xs font-mono">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-white">Version v{v.version_number}</span>
                  <span className="text-[10px] text-slate-400">{new Date(v.created_at).toLocaleString()}</span>
                </div>
                {v.change_summary && <p className="font-sans text-slate-300">{v.change_summary}</p>}
                <p className="text-[10px] text-[#00E5FF] break-all">SHA-256: {v.sha256}</p>
              </div>
            ))}
          </div>
        </div>
      </div>

      <form onSubmit={handleAddVersion} className="verity-card p-6 space-y-4">
        <h2 className="text-sm font-bold text-white flex items-center gap-2">
          <Upload className="h-4 w-4 text-[#00E5FF]" />
          <span>Register New Revision Version</span>
        </h2>
        <FileDropzone
          file={revFile}
          onFileSelect={setRevFile}
          compact
          label="Upload updated version"
          hint="Original v1 remains immutable in history"
        />
        <input
          type="text"
          value={changeSummary}
          onChange={(e) => setChangeSummary(e.target.value)}
          placeholder="Summary of changes (e.g. Cropped resolution export)"
          className="verity-input"
        />
        <button type="submit" disabled={!revFile || uploadingRev} className="verity-btn-primary py-2.5 px-5 text-xs">
          {uploadingRev ? 'Linking Revision...' : 'Append Version Revision'}
        </button>
      </form>
    </div>
  );
};
