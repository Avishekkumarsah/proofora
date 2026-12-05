import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { FolderLock, PlusCircle, ArrowRight, FileText, Loader2 } from 'lucide-react';
import { api } from '../services/api';
import { PageHeader } from '../components/PageHeader';
import { EmptyState } from '../components/EmptyState';

export const AssetsListPage: React.FC = () => {
  const { data: assets = [], isLoading } = useQuery({
    queryKey: ['registeredAssets'],
    queryFn: () => api.listAssets(),
  });

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Authorship Registry"
        title="My Registered Works"
        description="View cryptographically signed assets, version revision lineages, and verification receipts."
        icon={FolderLock}
        actions={
          <Link to="/register-asset" className="verity-btn-primary py-2 px-4 text-xs">
            <PlusCircle className="h-4 w-4" />
            <span>Register New Work</span>
          </Link>
        }
      />

      {isLoading ? (
        <div className="verity-card p-10 flex items-center justify-center text-xs text-slate-400 font-mono">
          <Loader2 className="h-4 w-4 animate-spin mr-2 text-[#00E5FF]" /> Loading registered assets...
        </div>
      ) : assets.length === 0 ? (
        <EmptyState
          icon={FolderLock}
          title="No Registered Works Yet"
          description="Register an image, video, or document to receive an Ed25519 signed receipt and anchor its hash on-chain."
          action={
            <Link to="/register-asset" className="verity-btn-primary py-2 px-4 text-xs">
              Register First Asset
            </Link>
          }
        />
      ) : (
        <div className="grid md:grid-cols-2 gap-4">
          {assets.map((asset) => (
            <Link
              key={asset.id}
              to={`/assets/${asset.id}`}
              className="verity-card p-5 hover:border-[#00E5FF]/50 transition-all group space-y-3"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center space-x-3 min-w-0">
                  <div className="h-9 w-9 rounded-xl bg-[#121D3A] border border-[#243258] flex items-center justify-center text-[#00E5FF] flex-shrink-0">
                    <FileText className="h-4 w-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="text-sm font-bold text-white truncate group-hover:text-[#00E5FF]">
                      {asset.filename}
                    </p>
                    <p className="text-[11px] font-mono text-[#00E5FF]">{asset.asset_uuid}</p>
                  </div>
                </div>
                <span className="px-2 py-0.5 rounded-full text-[10px] font-mono uppercase bg-emerald-500/10 border border-emerald-500/30 text-emerald-300">
                  v{asset.versions?.length || 1}
                </span>
              </div>

              <div className="verity-panel p-2.5 text-[11px] font-mono text-slate-400 truncate">
                SHA-256: {asset.original_sha256}
              </div>

              <div className="flex items-center justify-between text-[11px] text-slate-400">
                <span>{new Date(asset.created_at).toLocaleString()}</span>
                <span className="inline-flex items-center text-[#00E5FF] font-semibold">
                  Inspect & Anchor <ArrowRight className="h-3.5 w-3.5 ml-1" />
                </span>
              </div>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
};
