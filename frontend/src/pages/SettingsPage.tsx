import React, { useState } from 'react';
import {
  Settings,
  Lock,
  User,
  ShieldCheck,
  Key,
  CheckCircle,
  AlertCircle,
  Loader2
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handlePasswordSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSuccess(null);
    setError(null);

    if (newPassword !== confirmPassword) {
      setError('New passwords do not match.');
      return;
    }
    if (newPassword.length < 8) {
      setError('New password must be at least 8 characters long.');
      return;
    }

    setSaving(true);
    try {
      await api.changePassword({
        old_password: oldPassword,
        new_password: newPassword,
      });
      setSuccess('Password updated successfully.');
      setOldPassword('');
      setNewPassword('');
      setConfirmPassword('');
    } catch (err: any) {
      setError(err.message || 'Failed to update password.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-8 max-w-4xl">
      {/* Header */}
      <div className="space-y-1.5">
        <div className="inline-flex items-center space-x-2 text-xs font-mono text-[#00E5FF]">
          <Settings className="h-3.5 w-3.5" />
          <span>ACCOUNT SETTINGS</span>
        </div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Security & Account Settings</h1>
        <p className="text-xs text-slate-400">
          Manage your credentials, view identity details, and inspect active cryptographic signing capabilities.
        </p>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        {/* User Profile Card */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-6">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <User className="h-4 w-4 text-[#00E5FF]" />
            <span>Account Profile</span>
          </h2>

          <div className="space-y-4 text-xs font-mono">
            <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
              <span className="text-[10px] text-slate-400 block">DISPLAY NAME</span>
              <span className="text-white font-bold">{user?.display_name}</span>
            </div>
            <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
              <span className="text-[10px] text-slate-400 block">AUTHENTICATED EMAIL</span>
              <span className="text-white">{user?.email}</span>
            </div>
            <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
              <span className="text-[10px] text-slate-400 block">ACCOUNT ROLE</span>
              <span className="text-[#00E5FF] font-bold uppercase">{user?.role}</span>
            </div>
            <div className="p-3.5 rounded-xl bg-[#152140] border border-[#2A365D] space-y-1">
              <span className="text-[10px] text-slate-400 block">ACCOUNT STATUS</span>
              <span className="text-emerald-400 font-bold uppercase">{user?.account_status}</span>
            </div>
          </div>
        </div>

        {/* Change Password Form */}
        <div className="bg-[#0E1730] border border-[#1E2B4D] rounded-2xl p-6 space-y-6">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <Lock className="h-4 w-4 text-[#00E5FF]" />
            <span>Change Account Password</span>
          </h2>

          <form onSubmit={handlePasswordSubmit} className="space-y-4">
            <div className="space-y-1">
              <label className="block text-xs font-medium text-slate-300">Current Password</label>
              <input
                type="password"
                required
                value={oldPassword}
                onChange={(e) => setOldPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-[#00E5FF]"
              />
            </div>

            <div className="space-y-1">
              <label className="block text-xs font-medium text-slate-300">New Password</label>
              <input
                type="password"
                required
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-[#00E5FF]"
              />
            </div>

            <div className="space-y-1">
              <label className="block text-xs font-medium text-slate-300">Confirm New Password</label>
              <input
                type="password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="••••••••••••"
                className="w-full bg-[#152140] border border-[#2A365D] rounded-lg p-2.5 text-xs text-white focus:outline-none focus:border-[#00E5FF]"
              />
            </div>

            {error && (
              <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
                <AlertCircle className="h-4 w-4 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {success && (
              <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs flex items-center space-x-2">
                <CheckCircle className="h-4 w-4 flex-shrink-0" />
                <span>{success}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={saving}
              className="w-full py-2.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] disabled:opacity-40 text-[#0B132B] font-bold text-xs transition-colors flex items-center justify-center space-x-2 shadow-md"
            >
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Lock className="h-4 w-4" />}
              <span>Update Password</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};

