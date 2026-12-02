import React, { useState } from 'react';
import { Settings, Lock, User, CheckCircle, AlertCircle, Loader2, Eye, EyeOff } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';
import { PageHeader } from '../components/PageHeader';
import { useToast } from '../components/Toast';

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const { showToast } = useToast();
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPasswords, setShowPasswords] = useState(false);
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
      showToast('Password updated', 'success');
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
    <div className="space-y-6 max-w-4xl">
      <PageHeader
        eyebrow="Account & Security"
        title="Security & Settings"
        description="View your account identity and update your authentication credentials."
        icon={Settings}
      />

      <div className="grid md:grid-cols-2 gap-6">
        <div className="verity-card p-6 space-y-5">
          <h2 className="text-sm font-bold text-white flex items-center space-x-2">
            <User className="h-4 w-4 text-[#00E5FF]" />
            <span>Account Profile</span>
          </h2>

          <div className="space-y-3 text-xs font-mono">
            <div className="verity-panel p-3.5 space-y-1">
              <span className="text-[10px] text-slate-400 block">DISPLAY NAME</span>
              <span className="text-white font-bold">{user?.display_name}</span>
            </div>
            <div className="verity-panel p-3.5 space-y-1">
              <span className="text-[10px] text-slate-400 block">EMAIL</span>
              <span className="text-white">{user?.email}</span>
            </div>
            <div className="verity-panel p-3.5 space-y-1">
              <span className="text-[10px] text-slate-400 block">ROLE</span>
              <span className="text-[#00E5FF] font-bold uppercase">{user?.role}</span>
            </div>
            <div className="verity-panel p-3.5 space-y-1">
              <span className="text-[10px] text-slate-400 block">STATUS</span>
              <span className="text-emerald-400 font-bold uppercase">{user?.account_status}</span>
            </div>
          </div>
        </div>

        <div className="verity-card p-6 space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-white flex items-center space-x-2">
              <Lock className="h-4 w-4 text-[#00E5FF]" />
              <span>Change Password</span>
            </h2>
            <button
              type="button"
              onClick={() => setShowPasswords((v) => !v)}
              className="text-[11px] text-slate-400 hover:text-white flex items-center gap-1"
            >
              {showPasswords ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
              <span>{showPasswords ? 'Hide' : 'Show'}</span>
            </button>
          </div>

          <form onSubmit={handlePasswordSubmit} className="space-y-4">
            <div className="space-y-1">
              <label className="block text-xs font-medium text-slate-300">Current Password</label>
              <input
                type={showPasswords ? 'text' : 'password'}
                required
                value={oldPassword}
                onChange={(e) => setOldPassword(e.target.value)}
                placeholder="Enter current password"
                className="verity-input"
              />
            </div>

            <div className="space-y-1">
              <label className="block text-xs font-medium text-slate-300">New Password</label>
              <input
                type={showPasswords ? 'text' : 'password'}
                required
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Minimum 8 characters"
                className="verity-input"
              />
            </div>

            <div className="space-y-1">
              <label className="block text-xs font-medium text-slate-300">Confirm New Password</label>
              <input
                type={showPasswords ? 'text' : 'password'}
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Re-enter new password"
                className="verity-input"
              />
            </div>

            {error && (
              <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center space-x-2">
                <AlertCircle className="h-4 w-4 flex-shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {success && (
              <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs flex items-center space-x-2">
                <CheckCircle className="h-4 w-4 flex-shrink-0" />
                <span>{success}</span>
              </div>
            )}

            <button type="submit" disabled={saving} className="verity-btn-primary w-full py-2.5">
              {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Lock className="h-4 w-4" />}
              <span>Update Password</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  );
};
