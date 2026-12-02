import React, { useState } from 'react';
import { Outlet, Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Shield,
  LayoutDashboard,
  Cpu,
  FileCheck,
  FolderLock,
  Lock,
  Search,
  Split,
  Globe,
  Bell,
  Blocks,
  FileText,
  Settings,
  ShieldAlert,
  LogOut,
  Menu,
  X,
  ExternalLink
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

export const AppLayout: React.FC = () => {
  const { user, logout, isAdmin } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  const navItems = [
    { label: 'Overview', path: '/dashboard', icon: LayoutDashboard },
    { label: 'Media Forensics', path: '/media-analysis', icon: Cpu },
    { label: 'Register Content', path: '/register-asset', icon: FileCheck },
    { label: 'Assets Registry', path: '/assets', icon: FolderLock },
    { label: 'Content Protection', path: '/protect-content', icon: Lock },
    { label: 'Verify Content', path: '/verify', icon: Search },
    { label: 'Compare Files', path: '/compare', icon: Split },
    { label: 'Internet Monitoring', path: '/monitoring', icon: Globe },
    { label: 'Reuse Alerts', path: '/alerts', icon: Bell },
    { label: 'Blockchain Records', path: '/blockchain', icon: Blocks },
    { label: 'Reports', path: '/reports', icon: FileText },
    { label: 'Security & Settings', path: '/settings', icon: Settings },
  ];

  if (isAdmin) {
    navItems.push({ label: 'Administration', path: '/admin', icon: ShieldAlert });
  }

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="flex h-screen bg-[#0B132B] text-slate-100 overflow-hidden font-sans">
      {/* Mobile Sidebar Overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 lg:hidden backdrop-blur-sm"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:static inset-y-0 left-0 z-50 w-64 bg-[#0E1730] border-r border-[#1E2B4D] flex flex-col transition-transform duration-300 ease-in-out ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
      >
        {/* Brand */}
        <div className="h-16 px-6 flex items-center justify-between border-b border-[#1E2B4D]">
          <Link to="/dashboard" className="flex items-center space-x-3">
            <div className="h-9 w-9 rounded-lg bg-gradient-to-tr from-[#00E5FF]/20 to-[#8B5CF6]/30 border border-[#00E5FF]/40 flex items-center justify-center">
              <Shield className="h-5 w-5 text-[#00E5FF]" />
            </div>
            <div>
              <span className="text-lg font-bold tracking-wider text-white">VERITY</span>
              <span className="block text-[10px] uppercase font-mono tracking-widest text-[#00E5FF]">PROVENANCE</span>
            </div>
          </Link>
          <button
            onClick={() => setSidebarOpen(false)}
            className="lg:hidden p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-[#1C2541]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            const isActive = location.pathname === item.path || (item.path !== '/dashboard' && location.pathname.startsWith(item.path));
            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setSidebarOpen(false)}
                className={`flex items-center px-3.5 py-2.5 rounded-lg text-xs font-medium transition-all ${
                  isActive
                    ? 'bg-[#1C294B] text-[#00E5FF] border-l-2 border-[#00E5FF] shadow-sm font-semibold'
                    : 'text-slate-300 hover:text-white hover:bg-[#152140]'
                }`}
              >
                <Icon className={`h-4 w-4 mr-3 flex-shrink-0 ${isActive ? 'text-[#00E5FF]' : 'text-slate-400'}`} />
                <span className="truncate">{item.label}</span>
              </Link>
            );
          })}
        </nav>

        {/* User Card & Logout */}
        <div className="p-4 border-t border-[#1E2B4D] bg-[#0A1124]">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3 min-w-0">
              <div className="h-8 w-8 rounded-full bg-[#1C2541] border border-[#2A365D] flex items-center justify-center text-xs font-bold text-[#00E5FF]">
                {user?.display_name?.charAt(0).toUpperCase() || 'U'}
              </div>
              <div className="truncate">
                <p className="text-xs font-medium text-white truncate">{user?.display_name}</p>
                <p className="text-[10px] text-slate-400 font-mono truncate">{user?.role?.toUpperCase()}</p>
              </div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign Out"
              className="p-1.5 rounded-md text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition-colors"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Container */}
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Top Header */}
        <header className="h-16 bg-[#0E1730]/90 backdrop-blur-md border-b border-[#1E2B4D] px-4 lg:px-8 flex items-center justify-between flex-shrink-0 z-30">
          <div className="flex items-center space-x-4">
            <button
              onClick={() => setSidebarOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-400 hover:text-white hover:bg-[#1C2541]"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center space-x-2 text-xs text-slate-400 font-mono">
              <span className="inline-block h-2 w-2 rounded-full bg-emerald-400 animate-pulse"></span>
              <span className="hidden sm:inline">NETWORK:</span>
              <span className="text-emerald-400 font-medium">EVM PROVENANCE ACTIVE</span>
              <span className="text-slate-600 hidden md:inline">•</span>
              <span className="hidden md:inline text-slate-400">SIGNING: Ed25519</span>
            </div>
          </div>

          <div className="flex items-center space-x-3">
            <Link
              to="/verify"
              className="hidden sm:flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-[#152140] hover:bg-[#1C294B] border border-[#2A365D] text-xs text-slate-200 transition-colors"
            >
              <Search className="h-3.5 w-3.5 text-[#00E5FF]" />
              <span>Public Verify</span>
            </Link>
            <Link
              to="/register-asset"
              className="flex items-center space-x-2 px-3 py-1.5 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] text-[#0B132B] font-semibold text-xs transition-colors shadow-sm"
            >
              <FileCheck className="h-3.5 w-3.5" />
              <span>Register Content</span>
            </Link>
          </div>
        </header>

        {/* Content Viewport */}
        <main className="flex-1 overflow-y-auto bg-[#0B132B] p-4 lg:p-8">
          <div className="max-w-7xl mx-auto space-y-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
};

