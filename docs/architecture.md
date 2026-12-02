# VERITY - System Architecture

## 1. System Overview
VERITY is a comprehensive digital trust, content provenance, and media forensics platform. It bridges signal-processing forensics, cryptographic authorship claims, perceptual hashing, robust frequency-domain watermarking, and EVM blockchain commitments.

```
                              ┌──────────────────────────────────┐
                              │     Vite + React 18 Frontend     │
                              │ Tailwind CSS • TanStack • Router │
                              └────────────────┬─────────────────┘
                                               │ REST API / JWT
                                               ▼
                              ┌──────────────────────────────────┐
                              │     FastAPI 0.115+ Backend       │
                              │ Pydantic v2 • SQLAlchemy • Async │
                              └────────────────┬─────────────────┘
                                               │
         ┌──────────────────┬──────────────────┼──────────────────┬──────────────────┐
         ▼                  ▼                  ▼                  ▼                  ▼
┌─────────────────┐┌─────────────────┐┌─────────────────┐┌─────────────────┐┌─────────────────┐
│ Media Forensics ││ Content Registry││ Watermarking &  ││ Reuse Matching  ││   Blockchain    │
│ 2D FFT Spectrum ││ Ed25519 Signed  ││ DCT Mid-Freq &  ││ SHA-256 Exact & ││ EVM Commitments │
│ ELA • EXIF Meta ││ Lineage History ││ LSB Steganogr.  ││ pHash / N-Grams ││ Smart Contract  │
└─────────────────┘└─────────────────┘└─────────────────┘└─────────────────┘└─────────────────┘
         │                  │                  │                  │                  │
         └──────────────────┴──────────────────┼──────────────────┴──────────────────┘
                                               ▼
                         ┌──────────────────────────────────────────────┐
                         │ Storage & Database Layer                     │
                         │ PostgreSQL 16 (or local SQLite)              │
                         │ Redis 7 / MinIO Private S3 Storage           │
                         └──────────────────────────────────────────────┘
```

## 2. Core Modules
- **Module A (Media Forensics)**: Analyzes images (PNG, JPEG, WEBP) and videos (MP4, MOV, WEBM) via radial power spectrum FFT roll-off, Error Level Analysis (ELA) localized variance, and EXIF camera tags.
- **Module B (Authorship Claims & Lineage)**: Generates SHA-256 digests, assigns unique `VERITY-ASSET-XXXX` identifiers, signs canonical claim statements with Ed25519 asymmetric cryptography, and supports non-destructive version revisions.
- **Module C (Watermarking & Steganography)**: Encodes authenticated identifiers into mid-frequency 2D DCT luminance coefficients resilient against 80% JPEG re-compression; supports visible watermarks and lossless LSB steganography with CRC32 checks.
- **Module D (Exact & Perceptual Matching)**: 2-tier matching using bit-level SHA-256 exact matching, perceptual hashing (pHash, dHash, aHash with Hamming distance threshold), and document n-gram Jaccard shingling.
- **Module E (Internet Monitoring)**: Permitted candidate URL inspection with strict SSRF defense (blocking private/loopback/multicast ranges) and robots.txt compliance.
- **Module F (Blockchain Commitments)**: Smart contract (`VerityProvenance.sol`) anchoring 32-byte cryptographic commitments on-chain without exposing private user data.
- **Module G (Reporting)**: Generates tamper-evident PDF inspection documents and certificates using ReportLab.

