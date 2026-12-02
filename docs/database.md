# VERITY - Database Schema Design

The VERITY database schema uses normalized relational tables supporting PostgreSQL 16 in production and SQLite in local development.

## 1. Tables Overview

### `users`
- `id` (UUID PK): Unique user account identifier.
- `email` (VARCHAR(255) UNIQUE INDEX): Lowercase email.
- `password_hash` (VARCHAR(255)): Argon2id / bcrypt salted password hash.
- `display_name` (VARCHAR(100)): User display name.
- `role` (VARCHAR(50)): `user`, `admin`, `researcher`.
- `account_status` (VARCHAR(50)): `active`, `suspended`.
- `created_at`, `updated_at`: Timestamps.

### `assets`
- `id` (UUID PK): Internal asset identifier.
- `owner_id` (UUID FK -> users.id): Asset owner.
- `asset_uuid` (VARCHAR(64) UNIQUE INDEX): Public identifier (`VERITY-ASSET-XXXX`).
- `filename` (VARCHAR(255)): Clean original filename.
- `mime_type` (VARCHAR(100)): Validated MIME type.
- `file_size` (BIGINT): File size in bytes.
- `original_sha256` (VARCHAR(64) INDEX): Content hash.
- `storage_key` (VARCHAR(500)): Path in private storage.
- `registration_status` (VARCHAR(50)): `registered`, `modified`, `verified`.
- `created_at`, `updated_at`: Timestamps.

### `asset_versions`
- `id` (UUID PK): Unique version record.
- `asset_id` (UUID FK -> assets.id): Parent asset.
- `version_number` (INT): Monotonically increasing revision number (1, 2, ...).
- `sha256` (VARCHAR(64) INDEX): Unique content hash of revision.
- `parent_version_id` (UUID FK -> asset_versions.id, nullable): Lineage link.
- `storage_key` (VARCHAR(500)): Version storage key.
- `change_summary` (TEXT): Description of modifications.
- `created_at`: Timestamp.

### `authorship_claims`
- `id` (UUID PK): Claim record.
- `asset_id` (UUID FK -> assets.id): Linked asset.
- `user_id` (UUID FK -> users.id): Claiming registrant.
- `claim_type` (VARCHAR(50)): `original_creator`, `co_author`, `authorized_distributor`.
- `claim_statement` (TEXT): Submitter's assertion.
- `signature` (TEXT): Base64 Ed25519 digital signature.
- `public_key` (VARCHAR(255)): Base64 Ed25519 public verification key.
- `claim_timestamp`: Timestamp.
- `status`: `active`, `superseded`, `revoked`.

### `watermarks`
- `id` (UUID PK): Watermark record.
- `asset_version_id` (UUID FK -> asset_versions.id): Embedded version.
- `watermark_id` (VARCHAR(64) UNIQUE INDEX): `VERITY-WM-XXXX`.
- `algorithm` (VARCHAR(50)): `dct_frequency`, `visible_overlay`, `lsb_steganography`.
- `payload_hash`: SHA-256 of protected copy.
- `payload_data`: JSON embedding metadata.
- `storage_key`: Storage location of watermarked derivative.

### `analysis_jobs`
- `id` (UUID PK): Analysis job.
- `user_id` (UUID FK -> users.id, nullable).
- `job_type`: `ai_image_forensics`, `video_forensics`.
- `status`: `pending`, `processing`, `completed`, `failed`.
- `result`: JSON formatted analysis metrics.
- `model_version`: Forensics pipeline version.

### `file_fingerprints`
- `id` (UUID PK): Fingerprint record.
- `asset_version_id` (UUID FK -> asset_versions.id).
- `fingerprint_type`: `phash`, `dhash`, `ahash`, `text_ngram`.
- `fingerprint_value`: Computed hex hash or shingle sample.

### `match_events`
- `id` (UUID PK): Match detection log.
- `asset_id` (UUID FK -> assets.id).
- `match_type`: `exact_sha256`, `perceptual_hash`, `document_overlap`.
- `similarity_score` (FLOAT): 0.0 to 1.0.
- `evidence`: JSON comparison details.

### `blockchain_records`
- `id` (UUID PK): On-chain record.
- `asset_version_id` (UUID FK -> asset_versions.id).
- `network`: EVM network identifier.
- `contract_address`: Smart contract address.
- `transaction_hash`: Transaction digest (0x...).
- `commitment`: 32-byte cryptographic digest.
- `block_number`: Block height.
- `confirmation_status`: `anchored`.

### `discovery_events` & `monitoring_sources`
- Tracks URL scanning, robots status, and reuse discovery alerts.

### `audit_logs` & `notifications`
- Complete tamper-evident audit logging for asset actions and user notifications.

