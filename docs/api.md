# VERITY - REST API Specification

Base URL: `/api/v1`

## 1. Authentication (`/auth`)
- `POST /auth/register`: Create user account (`email`, `password`, `display_name`).
- `POST /auth/login`: Authenticate and retrieve JWT access token.
- `POST /auth/logout`: Invalidate client session.
- `GET /auth/me`: Retrieve current user profile.
- `POST /auth/change-password`: Update authenticated user password.

## 2. Asset Management (`/assets`)
- `POST /assets/register`: Upload and register asset (`file`, `claim_type`, `claim_statement`). Issues Ed25519 receipt.
- `GET /assets`: List assets owned by the user.
- `GET /assets/{id}`: Detailed asset metadata, claims, and version lineage.
- `POST /assets/{id}/versions`: Upload revised version linked to previous version.
- `GET /assets/{id}/download`: Securely download original asset bytes.

## 3. Media Forensics (`/media`)
- `POST /media/analyze`: Upload image or video for frequency domain, ELA, and AI artifact analysis.
- `GET /media/analysis/{id}`: Retrieve analysis job status and results.
- `GET /media/analysis`: List past analyses.
- `GET /media/analysis/{id}/pdf`: Download official PDF forensic report.

## 4. Content Protection (`/protection`)
- `POST /protection/watermark`: Embed invisible DCT or visible watermark into an asset.
- `POST /protection/detect`: Scan candidate image for embedded VERITY watermarks or steganography.
- `GET /protection/watermarked/{watermark_id}/download`: Download watermarked derivative.

## 5. Matching & Reuse Detection (`/matches`)
- `POST /matches/check`: Check candidate file against all registered assets for exact or perceptual matches.
- `POST /matches/compare`: Direct side-by-side comparison of two files.
- `GET /matches/events`: Retrieve detected match events for user assets.

## 6. Internet Monitoring (`/monitoring`)
- `POST /monitoring/check-url`: Verify public URL for matching assets with SSRF protection.
- `POST /monitoring/sources`: Register new monitoring feed or domain.
- `GET /monitoring/sources`: List active monitoring sources.
- `GET /monitoring/alerts`: Retrieve reuse discovery alerts.
- `PATCH /monitoring/alerts/{id}/status`: Update review status (`authorized_use`, `suspected_unauthorized_reuse`, `false_positive`, `resolved`).

## 7. Blockchain Verification (`/blockchain`)
- `POST /blockchain/anchor`: Anchor cryptographic commitment on-chain.
- `GET /blockchain/records`: List confirmed commitments for user assets.
- `POST /blockchain/verify`: Independent verification of commitment hash.

## 8. Verification & Dashboard (`/verify`, `/dashboard`)
- `POST /verify`: Full 360-degree verification of uploaded file.
- `GET /verify/{asset_uuid}`: Public lookup by asset UUID.
- `GET /dashboard/stats`: Aggregated operational metrics and recent activity log.

