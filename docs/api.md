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
- `GET /assets/{id}/certificate/pdf`: Generate and download official PDF provenance certificate.

## 3. Media Forensics (`/media`)
- `POST /media/analyze`: Upload image or video for frequency domain, ELA, and AI artifact analysis.
- `GET /media/analysis/{id}`: Retrieve analysis job status and results.
- `GET /media/analysis`: List past analyses.
- `GET /media/analysis/{id}/pdf`: Download official PDF forensic report.

## 4. Content Protection (`/protection`)
- `POST /protection/watermark`: Embed invisible DCT, LSB steganography, visible overlay, or PDF provenance watermark into an asset.
- `GET /protection/watermarks`: List watermarked derivatives owned by the current user.
- `POST /protection/detect`: Scan candidate image for embedded VERITY watermarks or steganography.
- `GET /protection/watermarked/{watermark_id}/download`: Download watermarked derivative (owner/admin only).

## 5. Matching & Reuse Detection (`/matches`)
- `POST /matches/check`: Check candidate file against all registered assets for exact or perceptual matches.
- `POST /matches/compare`: Direct side-by-side comparison of two files.
- `GET /matches/events`: Retrieve detected match events for user assets.

## 6. Internet Monitoring (`/monitoring`)
- `POST /monitoring/check-url`: Verify public URL for matching assets with SSRF protection.
- `POST /monitoring/sources`: Register new monitoring feed or domain.
- `GET /monitoring/sources`: List active monitoring sources.
- `PATCH /monitoring/sources/{id}/toggle`: Enable or pause a monitoring source.
- `DELETE /monitoring/sources/{id}`: Delete a monitoring source.
- `POST /monitoring/sources/{id}/scan`: Trigger an immediate scan of a monitoring source.
- `GET /monitoring/alerts`: Retrieve user-scoped reuse discovery alerts.
- `PATCH /monitoring/alerts/{id}/status`: Update review status (`authorized_use`, `suspected_unauthorized_reuse`, `false_positive`, `resolved`).

## 7. Blockchain Verification (`/blockchain`)
- `POST /blockchain/anchor`: Anchor cryptographic commitment on-chain.
- `GET /blockchain/records`: List confirmed commitments for user assets.
- `POST /blockchain/verify`: Independent verification of commitment hash.

## 8. Verification & Dashboard (`/verify`, `/dashboard`)
- `POST /verify`: Full 360-degree verification of uploaded file.
- `GET /verify/{asset_uuid}`: Public lookup by asset UUID.
- `GET /dashboard/stats`: Aggregated operational metrics and recent activity log.
- `POST /dashboard/notifications/{id}/read`: Mark a notification as read.
- `POST /dashboard/notifications/read-all`: Mark all notifications as read.

## 9. System Administration (`/admin`)
- `GET /admin/system-status`: Live database, storage, Redis, and EVM RPC health metrics (admin only).
- `GET /admin/users`: List registered user accounts (admin only).
- `PATCH /admin/users/{id}/status`: Activate or suspend a user account (admin only).
- `GET /admin/audit-logs`: Retrieve global audit log stream (admin only).

