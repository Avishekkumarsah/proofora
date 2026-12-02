import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Globe,
  Search,
  ShieldCheck,
  AlertTriangle,
  Loader2,
  CheckCircle,
  ExternalLink,
  Layers,
  Clock,
  Plus
} from 'lucide-react';
import { api } from '../services/api';

export const MonitoringPage: React.FC = () => {
  const [targetUrl, setTargetUrl] = useState('');
  const [threshold, setThreshold] = useState(0.70);
  const [checking, setChecking] = useState(false);
  const [checkResult, setCheckResult] = useState<any | null>(null);
  const [error, setError] = useState<string | null>(null);

  const { data: sources = [], refetch: refetchSources } = useQuery({
    queryKey: ['monitoringSources'],
    queryFn: () => api.listMonitoringSources(),
  });

  const handleCheckUrl = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!targetUrl.trim()) return;

    setChecking(true);
    setError(null);
    setCheckResult(null);

    try {
      const res = await api.checkUrl(targetUrl.trim(), threshold);
      setCheckResult(res);
    } catch (err: any) {
      setError(err.message || 'URL verification failed.');
    } finally {
      setChecking(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="space-y-1.5">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
          <Globe className="h-3.5 w-3.5" />
          <span>MODULE E • PUBLIC INTERNET MONITORING</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Internet Content Discovery & Source Monitoring</h1>
        <p className="text-xs text-slate-400">
          Discover potential publicly accessible copies of registered content with robots.txt compliance and strict SSRF defenses.
        </p>
      </div>

      <div className="grid lg:grid-cols-3 gap-8">
        {/* URL Target Checker (1 col) */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-6">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <Search className="h-4 w-4 text-[#00E5FF]" />
            <span>Target URL Inspection</span>
          </h2>

          <form onSubmit={handleCheckUrl} className="space-y-4">
            <div className="space-y-1.5">
              <label className="block text-xs font-medium text-slate-300">Public Content URL</label>
              <input
                type="url"
                required
                placeholder="https://example.org/published-image.jpg"
                value={targetUrl}
                onChange={(e) => setTargetUrl(e.target.value)}
                className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-[#00E5FF]"
              />
            </div>

            <div className="space-y-1.5">
              <div className="flex justify-between text-xs text-slate-300">
                <span>Match Threshold</span>
                <span className="font-mono text-[#00E5FF]">{Math.round(threshold * 100)}%</span>
              </div>
              <input
                type="range"
                min="0.5"
                max="0.95"
                step="0.05"
                value={threshold}
                onChange={(e) => setThreshold(parseFloat(e.target.value))}
                className="w-full accent-[#00E5FF]"
              />
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={!targetUrl || checking}
              className="w-full py-2.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-40 text-[#0B132B] font-bold text-xs transition-colors flex items-center justify-center space-x-2 shadow-md"
            >
              {checking ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  <span>Retrieving & Fingerprinting Target...</span>
                </>
              ) : (
                <>
                  <Globe className="h-4 w-4" />
                  <span>Scan Target URL</span>
                </>
              )}
            </button>
          </form>

          {/* SSRF & Ethics Notice */}
          <div className="border-t border-[#1E2B4D] pt-4 space-y-2">
            <div className="flex items-center space-x-1.5 text-xs font-semibold text-slate-300">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-400" />
              <span>Ethical Retrieval Safeguards:</span>
            </div>
            <ul className="text-[10px] space-y-1 text-slate-400 font-mono">
              <li>• Private IP & loopback addresses strictly blocked.</li>
              <li>• Robots directives & rate limits honored.</li>
              <li>• No paywall or authentication bypass attempted.</li>
            </ul>
          </div>
        </div>

        {/* Scan Results & Sources Viewport (2 cols) */}
        <div className="lg:col-span-2 space-y-6">
          {checkResult ? (
            <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 lg:p-8 space-y-6 shadow-xl">
              <div className="flex items-center justify-between border-b border-[#1E2B4D] pb-4">
                <div>
                  <h2 className="text-xl font-bold text-white">Target Retrieval Analysis</h2>
                  <p className="text-xs text-slate-400 font-mono truncate max-w-lg">{checkResult.source_url}</p>
                </div>
                <div className={`px-3 py-1.5 rounded-lg text-xs font-bold border ${
                  checkResult.matches_found > 0
                    ? 'bg-amber-500/10 border-amber-500/30 text-amber-300'
                    : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
                }`}>
                  {checkResult.matches_found > 0 ? `${checkResult.matches_found} MATCHES FOUND` : 'NO REGISTERED ASSETS MATCHED'}
                </div>
              </div>

              {checkResult.matches_found > 0 ? (
                <div className="space-y-4">
                  <span className="text-xs font-bold text-white">Identified Provenance Matches:</span>
                  {checkResult.matches.map((m: any, i: number) => (
                    <div key={i} className="p-4 rounded-xl bg-[#152140] border border-[#2A365D] space-y-2 text-xs">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-[#00E5FF]">{m.matching_asset_uuid}</span>
                        <span className="font-mono text-emerald-400 font-bold">
                          {(m.similarity_score * 100).toFixed(1)}% Match
                        </span>
                      </div>
                      <p className="text-slate-300">{m.matching_technique}</p>
                      <p className="text-slate-400 font-mono text-[10px]">
                        Owner: {m.registering_account} • Version {m.matching_version_number}
                      </p>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-400">
                  Target content successfully fingerprinted. Content does not match any registered asset in the VERITY registry.
                </p>
              )}
            </div>
          ) : (
            <div className="h-full min-h-[350px] border border-dashed border-[#1E2B4D] rounded-2xl flex flex-col items-center justify-center p-8 text-center text-slate-500 space-y-3 bg-[#0A1022]">
              <Globe className="h-12 w-12 text-slate-600" />
              <p className="text-sm font-medium text-slate-400">Submit a target URL to check for content reuse</p>
              <p className="text-xs text-slate-500 max-w-sm">
                Retrieves permitted public assets, computes SHA-256 and perceptual hashes, and resolves against your registered assets.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

