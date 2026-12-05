import React from 'react';
import { Routes, Route, Navigate, Link, useLocation } from 'react-router-dom';
import { Shield, LogIn, UserPlus } from 'lucide-react';
import { AppLayout } from './layouts/AppLayout';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { MediaAnalysisPage } from './pages/MediaAnalysisPage';
import { ComparePage } from './pages/ComparePage';
import { ReportsPage } from './pages/ReportsPage';
import { SettingsPage } from './pages/SettingsPage';
import { RegisterAssetPage } from './pages/RegisterAssetPage';
import { AssetsListPage } from './pages/AssetsListPage';
import { AssetDetailPage } from './pages/AssetDetailPage';
import { BlockchainPage } from './pages/BlockchainPage';
import { VerifyPage } from './pages/VerifyPage';
import { useAuth } from './hooks/useAuth';

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#080F24] flex items-center justify-center text-xs text-slate-400 font-mono">
        Verifying session...
      </div>
    );
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }
  return <>{children}</>;
};

const PublicOrWorkspaceVerify: React.FC = () => {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#080F24] flex items-center justify-center text-xs text-slate-400 font-mono">
        Loading verification portal...
      </div>
    );
  }
  if (isAuthenticated) {
    return <AppLayout />;
  }
  return (
    <div className="min-h-screen bg-[#07081A] text-slate-100 flex flex-col font-sans">
      <header className="h-16 border-b border-[#1D2144] bg-[#0A0C22]/90 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-5xl mx-auto h-full px-4 sm:px-6 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center space-x-3">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-tr from-[#00E5FF]/20 to-[#8B5CF6]/30 border border-[#00E5FF]/40 flex items-center justify-center">
              <Shield className="h-5 w-5 text-[#00E5FF]" />
            </div>
            <div>
              <span className="text-base font-bold tracking-wider text-white">VERITY</span>
              <span className="block text-[9px] uppercase font-mono tracking-widest text-[#00E5FF]">
                PUBLIC VERIFIER
              </span>
            </div>
          </Link>
          <div className="flex items-center space-x-2.5">
            <Link to="/login" className="verity-btn-secondary py-2 px-3.5 text-xs">
              <LogIn className="h-3.5 w-3.5 text-[#00E5FF]" />
              <span>Sign In</span>
            </Link>
            <Link to="/register" className="verity-btn-primary py-2 px-3.5 text-xs">
              <UserPlus className="h-3.5 w-3.5" />
              <span>Create Account</span>
            </Link>
          </div>
        </div>
      </header>
      <main className="flex-1 max-w-5xl mx-auto w-full p-4 sm:p-8">
        <VerifyPage />
      </main>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <Routes>
      {/* Public Homepage & Auth Routes */}
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* Public Independent Verification (no workspace sidebar exposed when signed out) */}
      <Route element={<PublicOrWorkspaceVerify />}>
        <Route path="/verify" element={<VerifyPage />} />
        <Route path="/verify/:assetUuid" element={<VerifyPage />} />
      </Route>

      {/* Authenticated Workspace Routes */}
      <Route
        element={
          <ProtectedRoute>
            <AppLayout />
          </ProtectedRoute>
        }
      >
        <Route path="/media-analysis" element={<MediaAnalysisPage />} />
        <Route path="/media-analysis/:id" element={<MediaAnalysisPage />} />
        <Route path="/compare" element={<ComparePage />} />
        <Route path="/register-asset" element={<RegisterAssetPage />} />
        <Route path="/assets" element={<AssetsListPage />} />
        <Route path="/assets/:id" element={<AssetDetailPage />} />
        <Route path="/blockchain" element={<BlockchainPage />} />
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};
