import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link2, ShieldCheck, Layers, Search, Loader2, CheckCircle2, AlertTriangle } from 'lucide-react';
import { api } from '../services/api';
import { BlockchainBatchAnchorResponse, IndependentBlockchainVerifyResult } from '../types';
import { PageHeader } from '../components/PageHeader';
import { CopyButton } from '../components/CopyButton';
import { EmptyState } from '../components/EmptyState';
import { useAuth } from '../hooks/useAuth';
import { useToast } from '../components/Toast';

export const BlockchainPage: React.FC = () => {
  const { isAuthenticated } = useAuth();
  const { showToast } = useToast();
  const [lookupInput, setLookupInput] = useState('');
  const [verifying, setVerifying] = useState(false);
  const [verifyResult, setVerifyResult] = useState<IndependentBlockchainVerifyResult | null>(null);
  const [batching, setBatching] = useState(false);
  const [batchResult, setBatchResult] = useState<BlockchainBatchAnchorResponse | null>(null);
  const [batchError, setBatchError] = useState<string | null>(null);

  const { data: records = [], refetch } = useQuery({
    queryKey: ['blockchainRecords'],
    queryFn: () => api.listBlockchainRecords(),
    enabled: isAuthenticated,
  });

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!lookupInput.trim()) return;
    setVerifying(true);
    setVerifyResult(null);
    try {
      const res = await api.verifyBlockchainCommitment(lookupInput.trim());
      setVerifyResult(res);
    } finally {
      setVerifying(false);
    }
  };

  const handleBatchAnchor = async () => {
    setBatching(true);
    setBatchError(null);
    try {
      const res = await api.anchorMerkleBatch();
      setBatchResult(res);
      showToast(`Anchored ${res.anchored_count} version(s) in Merkle batch!`, 'success');
      refetch();
    } catch (err: any) {
      setBatchError(err.message || 'No unanchored versions available.');
    } finally {
      setBatching(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="EVM Provenance & Merkle Ledger"
        title="Blockchain Anchoring & Proof Checker"
        description="Anchor privacy-preserving SHA-256 commitments and Merkle roots on-chain, and independently verify any commitment or transaction hash."
        icon={Link2}
        actions={
          isAuthenticated && (
            <button onClick={handleBatchAnchor} disabled={batching} className="verity-btn-primary py-2 px-4 text-xs">
              {batching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Layers className="h-4 w-4" />}
              <span>Batch Merkle-Anchor Unanchored Works</span>
            </button>
          )
        }
      />

      {batchError && (
        <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs">
          {batchError}
        </div>
      )}

      {batchResult && (
        <div className="verity-card p-5 border-emerald-500/30 space-y-2 text-xs font-mono">
          <div className="text-emerald-400 font-bold">
            MERKLE BATCH ANCHORED ({batchResult.anchored_count} items) — Block #{batchResult.block_number}
          </div>
          <div className="text-slate-300 break-all">Merkle Root: {batchResult.merkle_root}</div>
          <div className="text-[#00E5FF] break-all">Tx Hash: {batchResult.transaction_hash}</div>
        </div>
      )}

      <form onSubmit={handleVerify} className="verity-card p-6 space-y-4">
        <h2 className="text-sm font-bold text-white flex items-center gap-2">
          <Search className="h-4 w-4 text-[#00E5FF]" />
          <span>Independent Commitment / Tx Verification</span>
        </h2>
        <div className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            value={lookupInput}
            onChange={(e) => setLookupInput(e.target.value)}
            placeholder="Paste 0x... commitment digest or transaction hash"
            className="verity-input flex-1 font-mono"
          />
          <button type="submit" disabled={!lookupInput.trim() || verifying} className="verity-btn-primary py-2.5 px-5 text-xs">
            {verifying ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            <span>Verify On-Chain</span>
          </button>
        </div>

        {verifyResult && (
          <div className={`verity-panel p-4 space-y-2 border ${verifyResult.verified ? 'border-emerald-500/40' : 'border-rose-500/40'}`}>
            <div className="flex items-center gap-2 text-sm font-bold">
              {verifyResult.verified ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              ) : (
                <AlertTriangle className="h-4 w-4 text-rose-400" />
              )}
              <span className={verifyResult.verified ? 'text-emerald-300' : 'text-rose-300'}>
                {verifyResult.message}
              </span>
            </div>
            <div className="grid sm:grid-cols-2 gap-2 text-[11px] font-mono text-slate-300">
              <div>Network: {verifyResult.network}</div>
              <div>Block: {verifyResult.block_number ?? 'N/A'}</div>
              <div className="sm:col-span-2 break-all">Commitment: {verifyResult.commitment_on_chain}</div>
              {verifyResult.merkle_root && (
                <div className="sm:col-span-2 break-all text-[#00E5FF]">
                  Merkle Root: {verifyResult.merkle_root} ({verifyResult.merkle_proof_valid ? 'Proof Valid' : 'Proof Invalid'})
                </div>
              )}
            </div>
          </div>
        )}
      </form>

      {isAuthenticated && (
        <div className="space-y-3">
          <h2 className="text-sm font-bold text-white">Your Anchored Blockchain Records</h2>
          {records.length === 0 ? (
            <EmptyState
              icon={Link2}
              title="No Anchored Records Yet"
              description="Register an asset first, then anchor it individually or via Merkle batching."
            />
          ) : (
            <div className="space-y-3">
              {records.map((r) => (
                <div key={r.id} className="verity-card p-4 space-y-2.5 text-xs font-mono">
                  <div className="flex items-center justify-between">
                    <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-[10px] font-bold uppercase">
                      {r.confirmation_status.replace(/_/g, ' ')}
                    </span>
                    <span className="text-slate-400">
                      {r.network} • Block #{r.block_number}
                    </span>
                  </div>
                  <div className="grid sm:grid-cols-2 gap-2">
                    <div className="verity-panel px-3 py-2 flex items-center justify-between gap-2">
                      <span className="text-slate-400 truncate">Commitment: <span className="text-slate-200">{r.commitment.slice(0, 12)}...{r.commitment.slice(-8)}</span></span>
                      <CopyButton value={r.commitment} toastMessage="Commitment copied" />
                    </div>
                    <div className="verity-panel px-3 py-2 flex items-center justify-between gap-2">
                      <span className="text-slate-400 truncate">Tx: <span className="text-[#00E5FF]">{r.transaction_hash.slice(0, 12)}...{r.transaction_hash.slice(-8)}</span></span>
                      <CopyButton value={r.transaction_hash} toastMessage="Tx hash copied" />
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
