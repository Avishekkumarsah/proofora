import React, { useState } from 'react';
import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom';
import { Shield, Lock, Mail, ArrowRight, AlertCircle, Loader2, Eye, EyeOff, ShieldCheck } from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../hooks/useAuth';

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTarget = (location.state as { from?: { pathname?: string } } | null)?.from?.pathname || '/media-analysis';

  if (isAuthenticated) {
    return <Navigate to="/media-analysis" replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const res = await api.login({ email, password });
      login(res.access_token, res.user);
      navigate(redirectTarget, { replace: true });
    } catch (err: any) {
      setError(err.message || 'Authentication failed. Please verify your credentials.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#080F24] flex items-center justify-center p-4 font-sans">
      <div className="w-full max-w-md verity-card p-8 space-y-6 shadow-2xl">
        <div className="text-center space-y-2">
          <Link to="/" className="inline-flex items-center space-x-2 text-white">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-tr from-[#00E5FF]/20 to-[#8B5CF6]/30 border border-[#00E5FF]/40 flex items-center justify-center">
              <Shield className="h-5 w-5 text-[#00E5FF]" />
            </div>
            <span className="text-xl font-bold tracking-wider">VERITY</span>
          </Link>
          <h2 className="text-xl font-bold text-white pt-2">Sign in to your workspace</h2>
          <p className="text-xs text-slate-400">Access registered assets, forensics, and verification tools</p>
        </div>

        {error && (
          <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-start space-x-2.5">
            <AlertCircle className="h-4 w-4 flex-shrink-0 mt-0.5 text-rose-400" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-300">Email Address</label>
            <div className="relative">
              <Mail className="absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@organization.org"
                className="verity-input pl-10"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="block text-xs font-medium text-slate-300">Password</label>
            <div className="relative">
              <Lock className="absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
              <input
                type={showPassword ? 'text' : 'password'}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="verity-input pl-10 pr-10"
              />
              <button
                type="button"
                onClick={() => setShowPassword((v) => !v)}
                className="absolute right-3 top-2.5 text-slate-400 hover:text-white"
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          <button type="submit" disabled={loading} className="verity-btn-primary w-full py-2.5 mt-2">
            {loading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <>
                <span>Sign In</span>
                <ArrowRight className="h-4 w-4" />
              </>
            )}
          </button>
        </form>

        <div className="pt-4 border-t border-[#1E2B4D] text-center space-y-2 text-xs text-slate-400">
          <div>
            Don't have an account yet?{' '}
            <Link to="/register" className="text-[#00E5FF] hover:underline font-medium">
              Create an account
            </Link>
          </div>
          <div className="flex items-center justify-center space-x-4 text-[11px]">
            <Link to="/" className="text-slate-400 hover:text-white">
              ← Back to Homepage
            </Link>
            <Link to="/verify" className="inline-flex items-center gap-1 text-[#00E5FF] hover:underline">
              <ShieldCheck className="h-3 w-3" />
              <span>Public Verify</span>
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
};
