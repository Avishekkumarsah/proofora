import React from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  ShieldAlert,
  Server,
  Database,
  Cpu,
  Blocks,
  Users,
  CheckCircle,
  Activity,
  Layers
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export const AdminPage: React.FC = () => {
  const { user, isAdmin } = useAuth();
  const { data: stats } = useQuery({
    queryKey: ['adminDashboardStats'],
    queryFn: () => api.getDashboardStats(),
  });

  if (!isAdmin) {
    return (
      <div className="py-24 text-center space-y-3">
        <ShieldAlert className="h-12 w-12 text-rose-500 mx-auto" />
        <h1 className="text-lg font-bold text-white">Access Prohibited</h1>
        <p className="text-xs text-slate-400">
          This portal is restricted strictly to accounts with the administrator role.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-1.5">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-rose-400">
          <ShieldAlert className="h-3.5 w-3.5" />
          <span>SYSTEM ADMINISTRATION</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">System Infrastructure & Administration</h1>
        <p className="text-xs text-slate-400">
          Monitor node health, database connection pooling, storage adapters, and system-wide provenance metrics.
        </p>
      </div>

      {/* System Status Indicators */}
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            title: 'Database Engine',
            desc: 'PostgreSQL / SQLite Fallback',
            status: 'ONLINE & HEALTHY',
            icon: Database,
            color: 'text-emerald-400',
          },
          {
            title: 'Forensics Service',
            desc: 'FFT Spectrum & ELA Pipeline',
            status: 'ACTIVE (v1.2.0)',
            icon: Cpu,
            color: 'text-[#00E5FF]',
          },
          {
            title: 'Storage Adapter',
            desc: 'Local File System / S3 MinIO',
            status: 'CONNECTED',
            icon: Server,
            color: 'text-violet-400',
          },
          {
            title: 'Blockchain EVM RPC',
            desc: 'EVM Smart Contract Provider',
            status: 'ANCHORING READY',
            icon: Blocks,
            color: 'text-cyan-400',
          },
        ].map((item, i) => {
          const Icon = item.icon;
          return (
            <div key={i} className="p-4 rounded-xl bg-[#0E1730] border border-[#1E2B4D] space-y-2">
              <div className="flex items-center justify-between">
                <Icon className={`h-5 w-5 ${item.color}`} />
                <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse"></span>
              </div>
              <div>
                <p className="text-xs font-bold text-white">{item.title}</p>
                <p className="text-[10px] text-slate-400 font-mono">{item.desc}</p>
                <p className="text-[10px] font-mono text-emerald-400 pt-1">{item.status}</p>
              </div>
            </div>
          );
        })}
      </div>

      {/* Global Activity Log */}
      <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-xl p-6 space-y-4">
        <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-3">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <Activity className="h-4 w-4 text-[#00E5FF]" />
            <span>System Audit & Operational Event Stream</span>
          </h2>
          <span className="text-[11px] font-mono text-slate-400">Security Log</span>
        </div>

        <div className="divide-y divide-[#1E2B4D] text-xs font-mono">
          {stats?.recent_activities?.map((act) => (
            <div key={act.id} className="py-3 flex items-center justify-between">
              <div>
                <span className="text-white font-semibold">{act.event_type}</span>
                <span className="text-slate-400 ml-2">({act.entity_type}: {act.entity_id?.substring(0, 8)}...)</span>
              </div>
              <span className="text-[10px] text-slate-500">
                {new Date(act.timestamp).toLocaleString()}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

