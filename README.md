# VERITY
### AI Media Forensics, Digital Authorship, Content Protection & Blockchain-Based Provenance Platform

> "VERITY helps establish, protect, trace, and verify the provenance of digital content."

---

## 1. Executive Summary
**VERITY** is an end-to-end digital trust and provenance web platform designed for content creators, journalists, researchers, and enterprises. The platform combines:

1. **AI Media Forensics**: Radial power spectrum 2D FFT roll-off, Error Level Analysis (ELA) variance detection, and EXIF camera tag inspection for images and videos.
2. **Authorship Claims & Provenance Registration**: Tamper-evident SHA-256 fingerprinting, unique `VERITY-ASSET-XXXX` identifiers, Ed25519 asymmetric cryptographic signing statements, and immutable version revision lineage.
3. **Content Protection & Steganography**: Mid-frequency 2D DCT invisible watermarking (resilient to 80% JPEG compression), visible security overlays, and lossless LSB steganography with CRC32 checks.
4. **Exact & Approximate Reuse Detection**: Bit-level SHA-256 duplicate detection, perceptual hashing (pHash, dHash, aHash with calibrated Hamming distances), and document n-gram token overlap.
5. **Internet Monitoring**: Permitted candidate target URL scanner with strict SSRF defense (blocking private, loopback, and multicast IP ranges) and robots.txt compliance.
6. **Blockchain Verification**: Solidity smart contract (`VerityProvenance.sol`) anchoring 32-byte cryptographic commitments on-chain without storing private user files or metadata.
7. **Verifiable Audit Reports**: Downloadable official PDF provenance certificates and forensic inspection reports generated via ReportLab.

---

## 2. Technology Stack

### Frontend
- **Framework**: React 18, TypeScript, Vite
- **Styling**: Tailwind CSS (Cyber Forensics Dark Palette: `#0B132B`, `#111C38`, `#00E5FF`)
- **Routing & State**: React Router v6, TanStack React Query v5
- **Icons**: Lucide Icons

### Backend
- **Framework**: Python 3.10+ / 3.12+, FastAPI, Pydantic v2
- **Database & ORM**: PostgreSQL 16 (production), SQLite (local dev), SQLAlchemy 2.0, Alembic
- **Caching & Workers**: Redis 7, Celery / Async Worker Queue
- **Object Storage**: S3-compatible private storage (MinIO) & Local file storage adapter
- **Signal Processing & Forensics**: Pillow, SciPy (2D DCT/FFT), NumPy, ReportLab, imageio-ffmpeg
- **Cryptography**: Ed25519 (cryptography package), Argon2id / bcrypt, PyJWT

### Blockchain
- **Smart Contract**: Solidity 0.8.20 (`VerityProvenance.sol`)
- **Tooling**: Hardhat, Ethers.js, EVM Testnet Node

---

## 3. Quick Start Guide

### Option A: Local Development (Instant Startup)

#### 1. Backend:
```bash
# Install dependencies
pip install -r backend/requirements.txt

# Run the FastAPI server
python -m uvicorn app.main:app --app-dir backend --reload --port 8000
```
API Documentation & Interactive Swagger UI available at: `http://localhost:8000/docs`

#### 2. Frontend:
```bash
cd frontend
npm install
npm run dev
```
Web Application accessible at: `http://localhost:5173`

---

### Option B: Docker Compose (Full Production Stack)

To run the entire 7-service containerized architecture (Backend, Worker, Frontend, PostgreSQL, Redis, MinIO, and EVM Node):

```bash
cp .env.example .env
docker-compose up -d --build
```

Services:
- **Frontend App**: `http://localhost:3000`
- **Backend API**: `http://localhost:8000`
- **MinIO Console**: `http://localhost:9001`
- **PostgreSQL**: `localhost:5432`
- **Redis**: `localhost:6379`
- **EVM Blockchain Node**: `http://localhost:8545`

---

## 4. Running Automated Tests

### A. Run Pytest Suite:
```bash
python -m pytest backend/tests -v
```

### B. Run Full Autonomous End-to-End Self-Test:
```bash
python scripts/self_test_e2e.py
```
This script exercises all 12 platform workflows end-to-end (diagnostics, authentication, asset registration, version chaining, AI forensics, PDF report creation, invisible DCT watermarking, exact/perceptual match engine, document n-gram shingling, blockchain anchoring, public verification, and dashboard analytics).

All 21 unit and acceptance tests (Acceptance Tests A through H) are verified:
```
backend/tests/test_assets.py: 2 passed
backend/tests/test_auth.py: 3 passed
backend/tests/test_blockchain.py: 1 passed
backend/tests/test_e2e_acceptance.py: 8 passed (Acceptance Tests A through H)
backend/tests/test_forensics.py: 1 passed
backend/tests/test_matching.py: 1 passed
backend/tests/test_security.py: 2 passed
backend/tests/test_watermark.py: 3 passed
======================= 21 passed in 4.19s =======================
```

---

## 5. Methodological & Legal Principles
- **Never represent AI detection as absolute truth**: AI detectors evaluate probabilistic statistical signals.
- **Never equate registration with definitive legal ownership**: VERITY records cryptographic timestamping of claims, not legal copyright adjudication.
- **Never equate watermarking with proof of authorship**: Watermarks provide derivative binding and payload recovery.
- **Blockchain commitment verification**: Confirms existence and block height of a cryptographic hash, not the veracity of the claim.

---

## 6. License
Licensed under the MIT License.

