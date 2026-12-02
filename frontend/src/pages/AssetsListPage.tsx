import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import {
  FolderLock,
  Search,
  FileCheck,
  Download,
  Eye,
  Lock,
  Blocks,
  Clock,
  Layers
} from 'lucide-react';
import { api } from '../services/api';
import { Asset } from '../types';

export const AssetsListPage: React.FC = () => {
  const [search, setSearch] = useState('');
  const { data: assets = [], isLoading } = useQuery<Asset[]>({
    queryKey: ['assetsList'],
    queryFn: () => api.listAssets(),
  });

  const filtered = assets.filter(
    (a) =>
      a.filename.toLowerCase().includes(search.toLowerCase()) ||
      a.asset_uuid.toLowerCase().includes(search.toLowerCase()) ||
      a.original_sha256.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
            <FolderLock className="h-3.5 w-3.5" />
            <span>CONTENT REGISTRY</span>
          </div>
          <h1 className="text-2xl font-bold text-white tracking-tight">Registered Assets</h1>
          <p className="text-xs text-slate-400">
            Immutable provenance logs, digital authorship records, and version lineages.
          </p>
        </div>

        <Link
          to="/register-asset"
          className="px-4 py-2.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] text-[#0B132B] font-bold text-xs transition-colors flex items-center space-x-2 shadow-md w-fit"
        >
          <FileCheck className="h-4 w-4" />
          <span>Register New Content</span>
        </Link>
      </div>

      {/* Filter / Search Bar */}
      <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-xl p-4 flex items-center space-x-3">
        <Search className="h-4 w-4 text-slate-500" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Filter by filename, Asset ID (VERITY-ASSET-...), or SHA-256 digest..."
          className="bg-transparent text-xs text-white placeholder-slate-500 w-full focus:outline-none"
        />
      </div>

      {/* Assets Table */}
      <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-xl overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="bg-[#14203D] border-b border-[#1E2B4D] text-[10px] uppercase font-mono text-slate-400">
              <tr>
                <th className="px-6 py-3.5">Asset / Filename</th>
                <th className="px-6 py-3.5">Asset ID</th>
                <th className="px-6 py-3.5">MIME / Size</th>
                <th className="px-6 py-3.5">SHA-256 Digest</th>
                <th className="px-6 py-3.5">Registered</th>
                <th className="px-6 py-3.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E2B4D]">
              {isLoading ? (
                <tr>
                  <td colSpan={6} className="px-6 py-12 text-center text-slate-500">
                    Loading registered assets...
                  </td>
                </tr>
              ) : filtered.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-6 py-12 text-center text-slate-500">
                    No registered assets found. Click "Register New Content" to get started.
                  </td>
                </tr>
              ) : (
                filtered.map((asset) => (
                  <tr key={asset.id} className="hover:bg-[#152140] transition-colors">
                    <td className="px-6 py-4 font-semibold text-white">
                      <Link to={`/assets/${asset.id}`} className="hover:text-[#00E5FF] transition-colors">
                        {asset.filename}
                      </Link>
                    </td>
                    <td className="px-6 py-4 font-mono text-[#00E5FF]">
                      {asset.asset_uuid}
                    </td>
                    <td className="px-6 py-4 font-mono text-slate-400 text-[11px]">
                      {asset.mime_type} • {(asset.file_size / (1024 * 1024)).toFixed(2)} MB
                    </td>
                    <td className="px-6 py-4 font-mono text-slate-400 text-[11px]">
                      {asset.original_sha256.substring(0, 16)}...
                    </td>
                    <td className="px-6 py-4 font-mono text-slate-400 text-[11px]">
                      {new Date(asset.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4 text-right">
                      <div className="flex items-center justify-end space-x-2">
                        <Link
                          to={`/assets/${asset.id}`}
                          title="View Details & Versions"
                          className="p-1.5 rounded-lg bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-slate-300 hover:text-white transition-colors"
                        >
                          <Eye className="h-3.5 w-3.5" />
                        </Link>
                        <a
                          href={api.getAssetDownloadUrl(asset.id)}
                          title="Download Original"
                          className="p-1.5 rounded-lg bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-[#00E5FF] hover:text-[#00c8df] transition-colors"
                        >
                          <Download className="h-3.5 w-3.5" />
                        </a>
                      </div>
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

