import React from 'react';
import { Link } from 'react-router-dom';
import {
  Shield,
  Search,
  Lock,
  Cpu,
  FileCheck,
  Blocks,
  Globe,
  Split,
  FileText,
  ArrowRight,
  CheckCircle,
  AlertTriangle
} from 'lucide-react';

export const LandingPage: React.FC = () => {
  return (
    <div className="min-h-screen bg-[#0B132B] text-slate-100 flex flex-col font-sans">
      {/* Top Navbar */}
      <header className="h-18 px-6 lg:px-12 border-b border-[#1E2B4D] flex items-center justify-between bg-[#0B132B]/90 backdrop-blur-md sticky top-0 z-50">
        <div className="flex items-center space-x-3">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-tr from-[#00E5FF]/20 to-[#8B5CF6]/30 border border-[#00E5FF]/40 flex items-center justify-center">
            <Shield className="h-6 w-6 text-[#00E5FF]" />
          </div>
          <div>
            <span className="text-xl font-extrabold tracking-wider text-white">VERITY</span>
            <span className="block text-[9px] uppercase font-mono tracking-widest text-[#00E5FF]">DIGITAL PROVENANCE</span>
          </div>
        </div>

        <nav className="hidden md:flex items-center space-x-8 text-xs font-medium text-slate-300">
          <a href="#capabilities" className="hover:text-[#00E5FF] transition-colors">Capabilities</a>
          <a href="#principles" className="hover:text-[#00E5FF] transition-colors">Core Principles</a>
          <a href="#architecture" className="hover:text-[#00E5FF] transition-colors">Architecture</a>
          <Link to="/verify" className="hover:text-[#00E5FF] transition-colors flex items-center space-x-1">
            <Search className="h-3.5 w-3.5" />
            <span>Public Verification</span>
          </Link>
        </nav>

        <div className="flex items-center space-x-3">
          <Link
            to="/login"
            className="px-4 py-2 text-xs font-medium text-slate-300 hover:text-white transition-colors"
          >
            Sign In
          </Link>
          <Link
            to="/register"
            className="px-4 py-2 rounded-lg bg-[#00E5FF] hover:bg-[#00c8df] text-[#0B132B] text-xs font-semibold transition-all shadow-md flex items-center space-x-1.5"
          >
            <span>Launch Platform</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </header>

      {/* Hero Section */}
      <section className="py-20 lg:py-28 px-6 lg:px-12 max-w-6xl mx-auto text-center space-y-8">
        <div className="inline-flex items-center space-x-2 px-3 py-1.5 rounded-full bg-[#152140] border border-[#2A365D] text-xs font-mono text-[#00E5FF]">
          <span className="h-2 w-2 rounded-full bg-[#00E5FF] animate-pulse"></span>
          <span>ESTABLISH • PROTECT • TRACE • VERIFY</span>
        </div>

        <h1 className="text-4xl lg:text-6xl font-extrabold text-white tracking-tight leading-tight max-w-4xl mx-auto">
          Cryptographic Content Provenance & <span className="text-transparent bg-clip-text bg-gradient-to-r from-[#00E5FF] to-[#8B5CF6]">AI Media Forensics</span>
        </h1>

        <p className="text-base lg:text-lg text-slate-400 max-w-3xl mx-auto leading-relaxed">
          VERITY helps creators, researchers, journalists, and organizations anchor digital authorship claims,
          inspect media authenticity with frequency-domain forensics, embed tamper-evident watermarks, and verify blockchain commitments.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-4 pt-4">
          <Link
            to="/register"
            className="px-6 py-3.5 rounded-xl bg-[#00E5FF] hover:bg-[#00c8df] text-[#0B132B] font-bold text-sm transition-all shadow-lg flex items-center space-x-2"
          >
            <span>Register & Protect Content</span>
            <ArrowRight className="h-4 w-4" />
          </Link>
          <Link
            to="/verify"
            className="px-6 py-3.5 rounded-xl bg-[#14203D] hover:bg-[#1A2A50] border border-[#2A365D] text-white font-medium text-sm transition-all flex items-center space-x-2"
          >
            <Search className="h-4 w-4 text-[#00E5FF]" />
            <span>Verify File Integrity</span>
          </Link>
        </div>

        {/* Essential Legal Distinction Alert */}
        <div className="max-w-3xl mx-auto text-left bg-[#101A33] border border-[#1E2B4D] rounded-xl p-4 flex items-start space-x-3.5 text-xs text-slate-300">
          <AlertTriangle className="h-5 w-5 text-amber-400 flex-shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold text-white block mb-0.5">Methodological Integrity Disclaimer</span>
            VERITY distinguishes between registered authorship claims, cryptographic timestamping, and legal copyright.
            AI detection scores represent statistical signal-processing estimations and are never represented as absolute truth.
          </div>
        </div>
      </section>

      {/* 9 Core Capabilities Grid */}
      <section id="capabilities" className="py-16 px-6 lg:px-12 bg-[#090F21] border-y border-[#1E2B4D]">
        <div className="max-w-6xl mx-auto space-y-12">
          <div className="text-center space-y-2">
            <h2 className="text-2xl lg:text-3xl font-bold text-white">Full-Spectrum Provenance Architecture</h2>
            <p className="text-xs lg:text-sm text-slate-400">Nine interconnected subsystems securing the digital content lifecycle</p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[
              {
                icon: Cpu,
                title: "AI Media Forensics",
                desc: "2D FFT frequency spectrum roll-off inspection, Error Level Analysis (ELA), and EXIF camera tag consistency checks."
              },
              {
                icon: FileCheck,
                title: "Digital Authorship Claims",
                desc: "Immutable SHA-256 asset registration with Ed25519 digital signature receipts and complete versioning lineage."
              },
              {
                icon: Lock,
                title: "DCT Watermarking",
                desc: "Mid-frequency Discrete Cosine Transform watermarking embedding authenticated identifiers resilient to JPEG compression."
              },
              {
                icon: Shield,
                title: "LSB Steganography",
                desc: "Pixel-level lossless embedding with magic headers, length indicators, and CRC32 verification checks."
              },
              {
                icon: Split,
                title: "Exact & Reuse Matching",
                desc: "Multi-layered detection: exact cryptographic hashes, pHash/dHash perceptual distances, and document n-gram token overlap."
              },
              {
                icon: Globe,
                title: "Internet Monitoring",
                desc: "SSRF-protected content discovery engine scanning candidate web targets with robots.txt compliance."
              },
              {
                icon: Blocks,
                title: "Blockchain Commitments",
                desc: "EVM smart contract anchoring with privacy-preserving Keccak256 commitments and independent verification."
              },
              {
                icon: FileText,
                title: "Downloadable PDF Reports",
                desc: "Formal provenance certificates and forensic inspection reports complete with hash digests, metrics, and methodology disclosures."
              },
              {
                icon: Search,
                title: "Public Verification Portal",
                desc: "Zero-barrier 360-degree verification lookup resolving hash matches, watermark payloads, and on-chain records."
              }
            ].map((card, i) => {
              const Icon = card.icon;
              return (
                <div key={i} className="bg-[#0E1730] border border-[#1E2B4D] hover:border-[#00E5FF]/50 p-6 rounded-xl transition-all space-y-3">
                  <div className="h-10 w-10 rounded-lg bg-[#152140] border border-[#2A365D] flex items-center justify-center text-[#00E5FF]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-semibold text-white">{card.title}</h3>
                  <p className="text-xs text-slate-400 leading-relaxed">{card.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="mt-auto py-8 px-6 lg:px-12 border-t border-[#1E2B4D] bg-[#070D1D] text-xs text-slate-400">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center space-x-2">
            <Shield className="h-4 w-4 text-[#00E5FF]" />
            <span className="font-semibold text-white">VERITY Digital Trust & Provenance</span>
          </div>
          <p>© 2026 VERITY Platform. Built for authentic digital media preservation.</p>
          <div className="flex space-x-6 text-slate-400 font-mono text-[11px]">
            <Link to="/verify" className="hover:text-[#00E5FF]">Public Verify</Link>
            <Link to="/login" className="hover:text-[#00E5FF]">Sign In</Link>
            <Link to="/register" className="hover:text-[#00E5FF]">Create Account</Link>
          </div>
        </div>
      </footer>
    </div>
  );
};

