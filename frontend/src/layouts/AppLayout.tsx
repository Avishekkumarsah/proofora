import React, { useState, useEffect, useRef } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Shield,
  ShieldCheck,
  Cpu,
  Split,
  FileText,
  FileCheck2,
  FolderLock,
  Link2,
  Settings,
  LogOut,
  LogIn,
  Menu,
  X
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

export const AppLayout: React.FC = () => {
  const { user, isAuthenticated, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const mainRef = useRef<HTMLElement>(null);

  useEffect(() => {
    mainRef.current?.scrollTo({ top: 0 });
  }, [location.pathname]);

  const { data: health } = useQuery({
    queryKey: ['systemHealth'],
    queryFn: async () => {
      const res = await fetch('/health');
      if (!res.ok) return null;
      return res.json();
    },
    refetchInterval: 60000,
  });

  const navItems = [
    { label: 'AI Detector', path: '/media-analysis', icon: Cpu },
    { label: 'Compare & Reuse', path: '/compare', icon: Split },
    { label: 'Register Work', path: '/register-asset', icon: FileCheck2 },
    { label: 'My Assets', path: '/assets', icon: FolderLock },
    { label: 'Blockchain Proofs', path: '/blockchain', icon: Link2 },
    { label: 'Public Verify', path: '/verify', icon: ShieldCheck },
    { label: 'History & Reports', path: '/reports', icon: FileText },
    { label: 'Settings', path: '/settings', icon: Settings },
  ];

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  return (
    <div className="flex h-screen bg-[#07081A] text-slate-100 overflow-hidden font-sans">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 lg:hidden backdrop-blur-sm"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Clean Focused Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-50 w-56 bg-[#0A0C22] border-r border-[#1D2144] flex flex-col transition-transform duration-300 ease-in-out ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        <div className="h-16 px-5 flex items-center justify-between border-b border-[#1E2B4D]">
          <Link to="/media-analysis" className="flex items-center space-x-3">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-tr from-[#00E5FF]/20 to-[#8B5CF6]/30 border border-[#00E5FF]/40 flex items-center justify-center">
              <Shield className="h-5 w-5 text-[#00E5FF]" />
            </div>
            <div>
              <span className="text-base font-bold tracking-wider text-white">VERITY</span>
              <span className="block text-[9px] uppercase font-mono tracking-widest text-[#00E5FF]">AI DETECTOR</span>
            </div>
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-[#1C2541]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-5 space-y-1.5">
          <p className="px-3 pb-1 text-[10px] font-mono uppercase tracking-wider text-slate-500">
            Detection Tools
          </p>
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive =
              item.path === '/media-analysis'
                ? location.pathname.startsWith('/media-analysis')
                : location.pathname.startsWith(item.path);
            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center px-3 py-2.5 rounded-xl text-xs transition-all ${
                  isActive
                    ? 'bg-[#172447] text-[#00E5FF] border border-[#00E5FF]/25 shadow-sm font-semibold'
                    : 'text-slate-300 hover:text-white hover:bg-[#131F3E] border border-transparent font-medium'
                }`}
              >
                <Icon className={`h-4 w-4 mr-2.5 flex-shrink-0 ${isActive ? 'text-[#00E5FF]' : 'text-slate-400'}`} />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* Account Footer */}
        <div className="p-3.5 border-t border-[#1E2B4D] bg-[#080F24]/80">
          {isAuthenticated && user ? (
            <div className="flex items-center justify-between gap-2">
              <Link to="/settings" className="flex items-center space-x-2.5 min-w-0 group">
                <div className="h-8 w-8 rounded-full bg-[#162242] border border-[#2A3963] flex items-center justify-center text-xs font-bold text-[#00E5FF] flex-shrink-0">
                  {user.display_name?.charAt(0).toUpperCase() || 'U'}
                </div>
                <div className="truncate">
                  <p className="text-xs font-semibold text-white truncate group-hover:text-[#00E5FF]">
                    {user.display_name}
                  </p>
                  <p className="text-[10px] text-slate-400 font-mono truncate">{user.email}</p>
                </div>
              </Link>
              <button
                onClick={handleLogout}
                title="Sign Out"
                className="p-1.5 rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors"
              >
                <LogOut className="h-4 w-4" />
              </button>
            </div>
          ) : (
            <div className="space-y-2">
              <p className="text-[10px] text-slate-400 leading-relaxed">
                Sign in optionally to save private scan history.
              </p>
              <Link to="/login" className="verity-btn-secondary w-full py-2">
                <LogIn className="h-3.5 w-3.5 text-[#00E5FF]" />
                <span>Sign In</span>
              </Link>
            </div>
          )}
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <header className="h-14 bg-[#0A0C22]/90 backdrop-blur-md border-b border-[#1D2144] px-4 lg:px-8 flex items-center justify-between flex-shrink-0 z-30">
          <div className="flex items-center space-x-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-400 hover:text-white hover:bg-[#1C2541]"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center space-x-2 text-[11px] font-mono px-2.5 py-1 rounded-full bg-[#121D3A] border border-[#243258]">
              <span className={`inline-block h-2 w-2 rounded-full ${health?.status === 'healthy' ? 'bg-emerald-400' : 'bg-amber-400'}`} />
              <span className="text-slate-300">
                {health?.ml_enabled ? 'Neural AI Engine Ready' : health?.status === 'healthy' ? 'Engine Online' : 'Connecting'}
              </span>
            </div>
          </div>

          <div className="flex items-center space-x-2.5">
            {!isAuthenticated && (
              <Link to="/register" className="verity-btn-secondary py-1.5">
                Create Account
              </Link>
            )}
            <Link to="/media-analysis" className="verity-btn-primary py-1.5">
              <Cpu className="h-3.5 w-3.5" />
              <span>New AI Scan</span>
            </Link>
          </div>
        </header>

        <main ref={mainRef} className="flex-1 overflow-y-auto bg-[radial-gradient(ellipse_at_top,_rgba(79,70,229,0.12),_transparent_55%)] bg-[#07081A] p-4 lg:px-8 lg:py-6">
          <div className="max-w-6xl mx-auto space-y-5">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};
