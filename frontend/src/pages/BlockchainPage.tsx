import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Blocks,
  CheckCircle,
  XCircle,
  Search,
  ExternalLink,
  ShieldCheck,
  Loader2,
  Copy,
  Clock
} from 'lucide-react';
import { api } from '../services/api';
import { BlockchainRecord } from '../types';

export const BlockchainPage: React.FC = () => {
  const [queryInput, setQueryInput] = useState('');
  const [verifying, setVerifying] = useState(false);
  const [verifyResult, setVerifyResult] = useState<any | null>(null);

  const { data: records = [], isLoading } = useQuery<BlockchainRecord[]>({
    queryKey: ['blockchainRecords'],
    queryFn: () => api.listBlockchainRecords(),
  });

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!queryInput.trim()) return;

    setVerifying(true);
    setVerifyResult(null);

    try {
      const res = await api.verifyBlockchainCommitment(queryInput.trim());
      setVerifyResult(res);
    } catch (err: any) {
      setVerifyResult({
        verified: false,
        message: err.message || 'Verification query failed.'
      });
    } finally {
      setVerifying(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-1.5">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
          <Blocks className="h-3.5 w-3.5" />
          <span>MODULE F • BLOCKCHAIN ANCHORING & CRYPTOGRAPHIC PROOFS</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Blockchain Verification Records</h1>
        <p className="text-xs text-slate-400">
          Timestamped cryptographic commitments anchored into EVM smart contracts for immutable provenance tracking.
        </p>
      </div>

      {/* Independent Commitment Verifier Form */}
      <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-4">
        <h2 className="text-sm font-bold text-white flex items-center space-x-2">
          <Search className="h-4 w-4 text-[#00E5FF]" />
          <span>Independent On-Chain Commitment Verifier</span>
        </h2>
        <form onSubmit={handleVerify} className="flex flex-col sm:flex-row gap-3">
          <input
            type="text"
            required
            placeholder="Enter commitment hash (0x...) or transaction hash to verify..."
            value={queryInput}
            onChange={(e) => setQueryInput(e.target.value)}
            className="flex-1 bg-[#152140] border border-[#2A365D] rounded-xl px-4 py-2.5 text-xs text-white placeholder-slate-500 font-mono focus:outline-none focus:border-[#00E5FF]"
          />
          <button
            type="submit"
            disabled={!queryInput || verifying}
            className="px-6 py-2.5 rounded-xl bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-40 text-[#0B132B] font-bold text-xs transition-colors flex items-center justify-center space-x-2 shadow-md flex-shrink-0"
          >
            {verifying ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            <span>Verify Commitment</span>
          </button>
        </form>

        {verifyResult && (
          <div className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-3 text-xs">
            <div className="flex items-center justify-between border-b border-[#2A365D] pb-3">
              <span className="font-bold text-white">Verification Status:</span>
              <div className={`px-2.5 py-1 rounded text-[11px] font-bold border ${
                verifyResult.verified
                  ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                  : 'bg-rose-500/10 border-rose-500/30 text-rose-300'
              }`}>
                {verifyResult.verified ? 'MATHEMATICALLY VERIFIED' : 'UNVERIFIED / NOT FOUND'}
              </div>
            </div>

            <p className="text-slate-300">{verifyResult.message}</p>

            {verifyResult.contract_address && (
              <div className="space-y-1 font-mono text-[11px] text-slate-400">
                <p>Contract: <span className="text-white">{verifyResult.contract_address}</span></p>
                <p>Network: <span className="text-white">{verifyResult.network}</span> • Block: <span className="text-white">{verifyResult.block_number}</span></p>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Confirmed Blockchain Commitments Table */}
      <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-xl overflow-hidden shadow-sm space-y-4 p-6">
        <h2 className="text-sm font-bold text-white">Anchored Provenance Commitments</h2>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-[#14203D] border-b border-[#1E2B4D] text-[10px] uppercase font-mono text-slate-400">
              <tr>
                <th className="px-4 py-3">Commitment Hash</th>
                <th className="px-4 py-3">Transaction Hash</th>
                <th className="px-4 py-3">Network</th>
                <th className="px-4 py-3">Block</th>
                <th className="px-4 py-3">Anchored Timestamp</th>
                <th className="px-4 py-3 text-right">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E2B4D] font-mono text-[11px]">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    Loading blockchain records...
                  </td>
                </tr>
              ) : records.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    No blockchain records anchored yet. Register an asset and click "Anchor on Blockchain".
                  </td>
                </tr>
              ) : (
                records.map((r) => (
                  <tr key={r.id} className="hover:bg-[#152140] transition-colors">
                    <td className="px-4 py-3.5 text-[#00E5FF] font-semibold truncate max-w-[140px]" title={r.commitment}>
                      {r.commitment.substring(0, 16)}...
                    </td>
                    <td className="px-4 py-3.5 text-slate-300 truncate max-w-[160px]" title={r.transaction_hash}>
                      {r.transaction_hash.substring(0, 18)}...
                    </td>
                    <td className="px-4 py-3.5 text-slate-400">{r.network}</td>
                    <td className="px-4 py-3.5 text-slate-300">#{r.block_number}</td>
                    <td className="px-4 py-3.5 text-slate-400">
                      {new Date(r.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
                        CONFIRMED
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

