import React from 'react';
import { Link, Navigate } from 'react-router-dom';
import {
  Shield,
  ShieldCheck,
  Cpu,
  FileCheck2,
  Link2,
  ArrowRight,
  Lock,
  Split,
  CheckCircle2,
  LogIn,
  UserPlus,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

export const LandingPage: React.FC = () => {
  const { isAuthenticated, isLoading } = useAuth();

  if (!isLoading && isAuthenticated) {
    return <Navigate to="/media-analysis" replace />;
  }

  const pillars = [
    {
      icon: Cpu,
      title: 'Multi-Signal AI Forensics',
      description:
        'Analyzes images, videos, PDFs, DOCX, pasted text, and URLs with neural ensembles, ELA, 2D FFT, and calibrated "Inconclusive" boundaries.',
    },
    {
      icon: FileCheck2,
      title: 'Signed Authorship & Copy Search',
      description:
        'Issues Ed25519 cryptographically signed receipts (VERITY-ASSET-XXXX) with version lineage and detects cropped or paraphrased reuse.',
    },
    {
      icon: Link2,
      title: 'Blockchain Provenance & Verify',
      description:
        'Anchors privacy-preserving SHA-256 and Merkle root commitments on-chain so anyone can verify records independently.',
    },
  ];

  const steps = [
    '1. Sign In & Upload',
    '2. Validate & Malware Scan',
    '3. AI Forensics & Limits',
    '4. Copy & Semantic Search',
    '5. Ed25519 Sign & Register',
    '6. Blockchain Anchor & Verify',
  ];

  return (
    <div className="min-h-screen bg-[#07081A] text-slate-100 flex flex-col font-sans">
      {/* Top Public Navbar */}
      <header className="h-16 border-b border-[#1D2144] bg-[#0A0C22]/90 backdrop-blur-md sticky top-0 z-30">
        <div className="max-w-6xl mx-auto h-full px-4 sm:px-6 flex items-center justify-between gap-4">
          <Link to="/" className="flex items-center space-x-3">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-tr from-[#00E5FF]/20 to-[#8B5CF6]/30 border border-[#00E5FF]/40 flex items-center justify-center">
              <Shield className="h-5 w-5 text-[#00E5FF]" />
            </div>
            <div>
              <span className="text-base font-bold tracking-wider text-white">VERITY</span>
              <span className="block text-[9px] uppercase font-mono tracking-widest text-[#00E5FF]">
                DIGITAL TRUST PLATFORM
              </span>
            </div>
          </Link>

          <nav className="flex items-center space-x-2.5 sm:space-x-3">
            <Link to="/verify" className="verity-btn-secondary py-2 px-3.5 text-xs">
              <ShieldCheck className="h-3.5 w-3.5 text-[#00E5FF]" />
              <span>Public Verify</span>
            </Link>
            <Link to="/login" className="verity-btn-secondary py-2 px-3.5 text-xs">
              <LogIn className="h-3.5 w-3.5 text-slate-300" />
              <span>Sign In</span>
            </Link>
            <Link to="/register" className="verity-btn-primary py-2 px-3.5 text-xs">
              <UserPlus className="h-3.5 w-3.5" />
              <span>Get Started</span>
            </Link>
          </nav>
        </div>
      </header>

      {/* Main Hero */}
      <main className="flex-1 max-w-6xl mx-auto w-full px-4 sm:px-6 py-14 sm:py-20 space-y-16">
        <section className="text-center max-w-3xl mx-auto space-y-6">
          <div className="inline-flex items-center space-x-2 px-3.5 py-1.5 rounded-full bg-[#121D3A] border border-[#243258] text-[11px] font-mono text-[#00E5FF]">
            <Lock className="h-3.5 w-3.5" />
            <span>AI Forensics • Ed25519 Authorship • EVM Merkle Provenance</span>
          </div>

          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight text-white leading-tight">
            Verify AI Media, Protect Authorship & Prove Content Provenance
          </h1>

          <p className="text-sm sm:text-base text-slate-300 leading-relaxed">
            VERITY combines multi-signal AI content detection, perceptual & semantic copy matching,
            Ed25519 digital signatures, and tamper-evident blockchain proofs — showing transparent
            evidence with clear limits instead of absolute guesses.
          </p>

          <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
            <Link to="/login" className="verity-btn-primary py-3 px-6 text-sm">
              <span>Sign In to Workspace</span>
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link to="/register" className="verity-btn-secondary py-3 px-6 text-sm">
              <span>Create Account</span>
            </Link>
            <Link
              to="/verify"
              className="inline-flex items-center space-x-2 px-5 py-3 rounded-xl border border-[#243258] bg-[#0D142B] hover:border-[#00E5FF]/50 text-xs sm:text-sm font-semibold text-[#00E5FF] transition-colors"
            >
              <ShieldCheck className="h-4 w-4" />
              <span>Verify a Receipt / File Publicly</span>
            </Link>
          </div>
        </section>

        {/* 3 Core Pillars */}
        <section className="grid md:grid-cols-3 gap-6">
          {pillars.map((p) => {
            const Icon = p.icon;
            return (
              <div key={p.title} className="verity-card p-6 space-y-3">
                <div className="h-10 w-10 rounded-xl bg-[#121D3A] border border-[#243258] flex items-center justify-center text-[#00E5FF]">
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="text-base font-bold text-white">{p.title}</h2>
                <p className="text-xs text-slate-400 leading-relaxed">{p.description}</p>
              </div>
            );
          })}
        </section>

        {/* 6-Step Methodology Strip */}
        <section className="verity-card p-6 sm:p-8 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <span className="text-[10px] font-mono uppercase tracking-wider text-[#00E5FF]">
                Authenticated Workspace Flow
              </span>
              <h2 className="text-lg font-bold text-white">End-to-End 6-Stage Digital Trust Pipeline</h2>
            </div>
            <div className="flex items-center space-x-2 text-xs text-emerald-400 font-mono">
              <CheckCircle2 className="h-4 w-4" />
              <span>Account-Protected Tools • Public Receipt Verification</span>
            </div>
          </div>

          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {steps.map((s) => (
              <div
                key={s}
                className="verity-panel px-4 py-3 text-xs font-mono text-slate-200 flex items-center space-x-2"
              >
                <Split className="h-3.5 w-3.5 text-[#00E5FF] flex-shrink-0" />
                <span>{s}</span>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-[#1D2144] py-5 text-center text-[11px] text-slate-500 font-mono">
        VERITY Digital Trust Platform • Probabilistic Forensics, Cryptographic Signatures & Blockchain Commitments
      </footer>
    </div>
  );
};
