import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  FolderLock,
  Cpu,
  Video,
  FileText,
  Lock,
  Blocks,
  Bell,
  ArrowUpRight,
  ShieldCheck,
  Activity,
  FileCheck,
  Search,
  Clock,
  ExternalLink
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const { data: stats, isLoading, refetch } = useQuery({
    queryKey: ['dashboardStats'],
    queryFn: () => api.getDashboardStats(),
    refetchInterval: 15000,
  });

  const overview = stats?.overview;

  const statCards = [
    {
      label: 'Registered Assets',
      value: overview?.total_registered_assets ?? 0,
      icon: FolderLock,
      color: 'text-[#00E5FF]',
      border: 'border-[#00E5FF]/30',
      bg: 'bg-[#00E5FF]/10',
      path: '/assets'
    },
    {
      label: 'Media Analyzed',
      value: (overview?.images_analyzed ?? 0) + (overview?.videos_analyzed ?? 0),
      icon: Cpu,
      color: 'text-violet-400',
      border: 'border-violet-500/30',
      bg: 'bg-violet-500/10',
      path: '/media-analysis'
    },
    {
      label: 'Watermark Protected',
      value: overview?.protected_watermarked_assets ?? 0,
      icon: Lock,
      color: 'text-emerald-400',
      border: 'border-emerald-500/30',
      bg: 'bg-emerald-500/10',
      path: '/protect-content'
    },
    {
      label: 'Blockchain Anchored',
      value: overview?.blockchain_anchored_commitments ?? 0,
      icon: Blocks,
      color: 'text-cyan-400',
      border: 'border-cyan-500/30',
      bg: 'bg-cyan-500/10',
      path: '/blockchain'
    },
    {
      label: 'Reuse Alerts',
      value: overview?.potential_reuse_alerts ?? 0,
      icon: Bell,
      color: 'text-amber-400',
      border: 'border-amber-500/30',
      bg: 'bg-amber-500/10',
      path: '/alerts'
    },
  ];

  return (
    <div className="space-y-8">
      {/* Welcome Banner */}
      <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 lg:p-8 flex flex-col md:flex-row md:items-center justify-between gap-6 shadow-xl relative overflow-hidden">
        <div className="space-y-2 max-w-2xl relative z-10">
          <div className="inline-flex items-center space-x-2 px-2.5 py-1 rounded-md bg-[#152140] border border-[#2A365D] text-[11px] font-mono text-[#00E5FF]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#00E5FF]"></span>
            <span>FORENSICS & PROVENANCE WORKSPACE</span>
          </div>
          <h1 className="text-2xl lg:text-3xl font-bold text-white tracking-tight">
            Welcome back, {user?.display_name}
          </h1>
          <p className="text-xs text-slate-400 leading-relaxed">
            Manage your cryptographic content registrations, monitor public internet sources for unauthorized reuse,
            and inspect media files using automated frequency-domain forensics.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 relative z-10">
          <Link
            to="/register-asset"
            className="px-4 py-2.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] text-[#0B132B] font-bold text-xs transition-colors flex items-center space-x-2 shadow-md"
          >
            <FileCheck className="h-4 w-4" />
            <span>Register Content</span>
          </Link>
          <Link
            to="/media-analysis"
            className="px-4 py-2.5 rounded-lg bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-white font-medium text-xs transition-colors flex items-center space-x-2"
          >
            <Cpu className="h-4 w-4 text-[#00E5FF]" />
            <span>Analyze Media</span>
          </Link>
        </div>

        {/* Ambient background glow */}
        <div className="absolute right-0 top-0 w-96 h-96 bg-[#00E5FF]/5 rounded-full blur-3xl -z-0 pointer-events-none"></div>
      </div>

      {/* Overview Stat Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
        {statCards.map((card, i) => {
          const Icon = card.icon;
          return (
            <Link
              key={i}
              to={card.path}
              className={`bg-[#0E1730] border ${card.border} hover:border-slate-500 p-5 rounded-xl transition-all shadow-sm group space-y-3`}
            >
              <div className="flex items-center justify-between">
                <div className={`p-2 rounded-lg ${card.bg} ${card.color}`}>
                  <Icon className="h-4 w-4" />
                </div>
                <ArrowUpRight className="h-3.5 w-3.5 text-slate-500 group-hover:text-white transition-colors" />
              </div>
              <div>
                <p className="text-[11px] font-medium text-slate-400">{card.label}</p>
                <p className="text-2xl font-bold text-white tracking-tight pt-1">
                  {isLoading ? '...' : card.value}
                </p>
              </div>
            </Link>
          );
        })}
      </div>

      {/* Detailed Activity & Alerts Split */}
      <div className="grid lg:grid-cols-3 gap-6">
        {/* Recent Activity Timeline (2 cols) */}
        <div className="lg:col-span-2 bg-[#0E1730] border border-[#1E2B4D] rounded-xl p-6 space-y-4">
          <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-4">
            <div className="flex items-center space-x-2">
              <Activity className="h-4 w-4 text-[#00E5FF]" />
              <h2 className="text-sm font-bold text-white">Provenance Audit Log</h2>
            </div>
            <span className="text-[11px] font-mono text-slate-400">Real-time DB records</span>
          </div>

          <div className="divide-y divide-[#1E2B4D]">
            {stats?.recent_activities && stats.recent_activities.length > 0 ? (
              stats.recent_activities.map((act) => (
                <div key={act.id} className="py-3.5 flex items-start justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center space-x-2">
                      <span className="text-xs font-semibold text-white capitalize">
                        {act.event_type.replace(/_/g, ' ')}
                      </span>
                      <span className="px-1.5 py-0.5 rounded text-[10px] font-mono bg-[#152140] text-[#00E5FF] border border-[#2A365D]">
                        {act.entity_type}
                      </span>
                    </div>
                    {act.metadata?.asset_uuid && (
                      <p className="text-[11px] font-mono text-slate-400">
                        Asset UUID: <span className="text-slate-200">{act.metadata.asset_uuid}</span>
                      </p>
                    )}
                    {act.metadata?.tx_hash && (
                      <p className="text-[10px] font-mono text-cyan-400 truncate max-w-md">
                        TX: {act.metadata.tx_hash}
                      </p>
                    )}
                  </div>
                  <div className="text-[10px] font-mono text-slate-500 whitespace-nowrap flex items-center space-x-1">
                    <Clock className="h-3 w-3" />
                    <span>{new Date(act.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                  </div>
                </div>
              ))
            ) : (
              <div className="py-8 text-center text-xs text-slate-500">
                No activity recorded yet. Start by registering an asset or running a forensic analysis.
              </div>
            )}
          </div>
        </div>

        {/* System Notifications & Quick Info (1 col) */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-xl p-6 space-y-4 flex flex-col justify-between">
          <div className="space-y-4">
            <div className="flex items-center space-x-2 border-b border-[#1E2B4D] pb-4">
              <Bell className="h-4 w-4 text-amber-400" />
              <h2 className="text-sm font-bold text-white">System Notifications</h2>
            </div>

            <div className="space-y-3">
              {stats?.notifications && stats.notifications.length > 0 ? (
                stats.notifications.map((n) => (
                  <div key={n.id} className="p-3 rounded-lg bg-[#152140] border border-[#2A365D] space-y-1">
                    <p className="text-xs font-semibold text-white">{n.title}</p>
                    <p className="text-[11px] text-slate-400">{n.message}</p>
                    <p className="text-[9px] font-mono text-slate-500">
                      {new Date(n.timestamp).toLocaleString()}
                    </p>
                  </div>
                ))
              ) : (
                <div className="p-4 rounded-lg bg-[#14203D] border border-[#1E2B4D] text-xs text-slate-400 text-center">
                  No pending notifications. All systems operational.
                </div>
              )}
            </div>
          </div>

          {/* Quick Integrity Reference */}
          <div className="p-3.5 rounded-lg bg-[#0A1124] border border-[#1E2B4D] space-y-2">
            <div className="flex items-center space-x-2 text-[11px] font-bold text-slate-300">
              <ShieldCheck className="h-3.5 w-3.5 text-[#00E5FF]" />
              <span>Integrity Verification Pipeline</span>
            </div>
            <p className="text-[10px] text-slate-400 leading-relaxed">
              Every registered asset is cryptographically anchored with an Ed25519 digital signature statement,
              SHA-256 binary digest, and EVM commitment block.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

