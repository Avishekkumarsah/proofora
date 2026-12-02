import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  FileText,
  Download,
  Cpu,
  FileCheck,
  Clock,
  ShieldCheck,
  ExternalLink
} from 'lucide-react';
import { api } from '../services/api';
import { Asset } from '../types';

export const ReportsPage: React.FC = () => {
  const { data: analyses = [], isLoading: analysesLoading } = useQuery({
    queryKey: ['analysesList'],
    queryFn: () => api.listAnalyses(),
  });

  const { data: assets = [], isLoading: assetsLoading } = useQuery<Asset[]>({
    queryKey: ['assetsList'],
    queryFn: () => api.listAssets(),
  });

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-1.5">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
          <FileText className="h-3.5 w-3.5" />
          <span>VERIFICATION & AUDIT DOCUMENTATION</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Verifiable Reports & Certificates</h1>
        <p className="text-xs text-slate-400">
          Download tamper-evident PDF inspection documents for legal portfolios, research archiving, or independent audits.
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-8">
        {/* Forensic Analysis Reports */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-3">
            <h2 className="text-sm font-bold text-white flex items-center space-x-2">
              <Cpu className="h-4 w-4 text-[#00E5FF]" />
              <span>Forensic Inspection Reports</span>
            </h2>
            <span className="text-[11px] font-mono text-slate-400">{analyses.length} Available</span>
          </div>

          <div className="divide-y divide-[#1E2B4D]">
            {analysesLoading ? (
              <p className="py-8 text-center text-xs text-slate-500">Loading reports...</p>
            ) : analyses.length === 0 ? (
              <p className="py-8 text-center text-xs text-slate-500">No forensic reports generated yet.</p>
            ) : (
              analyses.map((a: any) => (
                <div key={a.id} className="py-3.5 flex items-center justify-between gap-4">
                  <div className="space-y-1">
                    <span className="text-xs font-semibold text-white block">
                      {a.result_preview?.verdict || 'Forensic Job'}
                    </span>
                    <p className="text-[10px] font-mono text-slate-400">
                      ID: {a.id.substring(0, 8)} • {new Date(a.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <a
                    href={api.getForensicPdfUrl(a.id)}
                    className="px-3 py-1.5 rounded-lg bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-xs text-[#00E5FF] font-semibold transition-colors flex items-center space-x-1"
                  >
                    <Download className="h-3.5 w-3.5" />
                    <span>Download PDF</span>
                  </a>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Provenance Certificates */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-3">
            <h2 className="text-sm font-bold text-white flex items-center space-x-2">
              <FileCheck className="h-4 w-4 text-[#00E5FF]" />
              <span>Digital Provenance Certificates</span>
            </h2>
            <span className="text-[11px] font-mono text-slate-400">{assets.length} Assets</span>
          </div>

          <div className="divide-y divide-[#1E2B4D]">
            {assetsLoading ? (
              <p className="py-8 text-center text-xs text-slate-500">Loading certificates...</p>
            ) : assets.length === 0 ? (
              <p className="py-8 text-center text-xs text-slate-500">No registered assets available.</p>
            ) : (
              assets.map((asset) => (
                <div key={asset.id} className="py-3.5 flex items-center justify-between gap-4">
                  <div className="space-y-1">
                    <span className="text-xs font-semibold text-white block truncate max-w-[200px]">
                      {asset.filename}
                    </span>
                    <p className="text-[10px] font-mono text-slate-400">
                      {asset.asset_uuid} • {new Date(asset.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <a
                    href={`/verify/${asset.asset_uuid}`}
                    className="px-3 py-1.5 rounded-lg bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-xs text-white transition-colors flex items-center space-x-1"
                  >
                    <span>Audit Provenance</span>
                    <ExternalLink className="h-3 w-3" />
                  </a>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

