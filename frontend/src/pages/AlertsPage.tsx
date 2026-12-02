import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Bell,
  CheckCircle,
  AlertTriangle,
  Clock,
  Filter,
  ExternalLink,
  ShieldAlert,
  Loader2
} from 'lucide-react';
import { api } from '../services/api';

export const AlertsPage: React.FC = () => {
  const [filter, setFilter] = useState('');
  const [updatingId, setUpdatingId] = useState<string | null>(null);

  const { data: alerts = [], isLoading, refetch } = useQuery({
    queryKey: ['monitoringAlerts', filter],
    queryFn: () => api.listMonitoringAlerts(filter || undefined),
  });

  const handleStatusChange = async (id: string, newStatus: string) => {
    setUpdatingId(id);
    try {
      await api.updateAlertStatus(id, newStatus);
      refetch();
    } catch {
      // ignore
    } finally {
      setUpdatingId(null);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
            <Bell className="h-3.5 w-3.5" />
            <span>DISCOVERY & REUSE ALERTS</span>
          </div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Potential Reuse Detections</h1>
          <p className="text-xs text-slate-400">
            Review potential online copies, classify authorized usage, or investigate suspected unauthorized reuse.
          </p>
        </div>

        {/* Filter select */}
        <div className="flex items-center space-x-2">
          <Filter className="h-4 w-4 text-slate-500" />
          <select
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            className="bg-[#0E1730] border border-[#1E2B4D] rounded-lg px-3 py-2 text-xs text-white focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="new_detection">New Detection</option>
            <option value="awaiting_review">Awaiting Review</option>
            <option value="authorized_use">Authorized Use</option>
            <option value="suspected_unauthorized_reuse">Suspected Unauthorized</option>
            <option value="false_positive">False Positive</option>
            <option value="resolved">Resolved</option>
          </select>
        </div>
      </div>

      {/* Alerts List */}
      <div className="space-y-4">
        {isLoading ? (
          <div className="py-24 text-center text-slate-500 flex flex-col items-center justify-center space-y-3">
            <Loader2 className="h-6 w-6 animate-spin text-[#00E5FF]" />
            <span className="text-xs">Loading reuse alerts...</span>
          </div>
        ) : alerts.length === 0 ? (
          <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-xl p-12 text-center text-slate-500 space-y-2">
            <Bell className="h-8 w-8 mx-auto text-slate-600" />
            <p className="text-sm font-semibold text-slate-300">No alerts found</p>
            <p className="text-xs text-slate-500">Run internet target scans to detect potential unauthorized copies.</p>
          </div>
        ) : (
          alerts.map((alert: any) => {
            const isSuspect = alert.status === 'suspected_unauthorized_reuse';
            const isNew = alert.status === 'new_detection';
            const isAuth = alert.status === 'authorized_use';

            const badgeColor = isSuspect ? 'bg-rose-500/10 border-rose-500/30 text-rose-300' :
              isNew ? 'bg-amber-500/10 border-amber-500/30 text-amber-300' :
              isAuth ? 'bg-emerald-500/10 border-emerald-500/30 text-emerald-300' :
              'bg-slate-500/10 border-slate-500/30 text-slate-400';

            return (
              <div
                key={alert.discovery_id}
                className="bg-[#0E1730] border border-[#1E2B4D] rounded-xl p-5 space-y-4 hover:border-slate-500 transition-colors"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-[#1E2B4D] pb-3">
                  <div className="flex items-center space-x-3">
                    <span className={`px-2.5 py-1 rounded text-[10px] font-mono font-bold uppercase border ${badgeColor}`}>
                      {alert.status.replace(/_/g, ' ')}
                    </span>
                    <span className="text-xs text-slate-400 font-mono flex items-center space-x-1">
                      <Clock className="h-3 w-3" />
                      <span>{new Date(alert.discovered_at).toLocaleString()}</span>
                    </span>
                  </div>

                  {alert.similarity_score && (
                    <span className="text-xs font-mono font-bold text-amber-400">
                      Match Confidence: {(alert.similarity_score * 100).toFixed(1)}%
                    </span>
                  )}
                </div>

                <div className="space-y-1">
                  <span className="text-[10px] text-slate-500 font-mono block">SOURCE URL TARGET</span>
                  <a
                    href={alert.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="text-xs font-semibold text-white hover:text-[#00E5FF] transition-colors inline-flex items-center space-x-1 break-all"
                  >
                    <span>{alert.source_url}</span>
                    <ExternalLink className="h-3 w-3 flex-shrink-0" />
                  </a>
                </div>

                {alert.matched_asset_uuid && (
                  <div className="p-3 rounded-lg bg-[#152140] border border-[#2A365D] flex items-center justify-between text-xs">
                    <div>
                      <span className="text-[10px] text-slate-400 font-mono block">MATCHED REGISTERED ASSET</span>
                      <span className="font-bold text-[#00E5FF] font-mono">{alert.matched_asset_uuid}</span>
                      <span className="text-slate-400 text-[11px] block">{alert.match_technique}</span>
                    </div>
                    <a
                      href={`/assets/${alert.matched_asset_id}`}
                      className="px-3 py-1.5 rounded-lg bg-[#0E1730] hover:bg-[#1C2541] border border-[#2A365D] text-xs text-white"
                    >
                      Inspect Original
                    </a>
                  </div>
                )}

                {/* Workflow Status Actions */}
                <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-[#1E2B4D] text-xs">
                  <span className="text-slate-400 text-[11px]">Lifecycle Review Status:</span>
                  <div className="flex flex-wrap gap-2">
                    {[
                      { label: 'Authorized Use', value: 'authorized_use' },
                      { label: 'Suspected Unauthorized', value: 'suspected_unauthorized_reuse' },
                      { label: 'False Positive', value: 'false_positive' },
                      { label: 'Resolve', value: 'resolved' },
                    ].map((btn) => (
                      <button
                        key={btn.value}
                        onClick={() => handleStatusChange(alert.discovery_id, btn.value)}
                        disabled={updatingId === alert.discovery_id}
                        className="px-2.5 py-1 rounded bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-[11px] text-slate-300 hover:text-white transition-colors"
                      >
                        {btn.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>
    </div>
  );
};

