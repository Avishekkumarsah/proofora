# VERITY - Security Architecture & Threat Model

## 1. Untrusted Upload Handling
- **Magic Byte Verification**: Never trusts filename extensions. Files are validated using binary headers (PNG `\x89PNG\r\n\x1a\n`, JPEG `\xff\xd8\xff`, PDF `%PDF-`, DOCX `PK\x03\x04`, MP4 `ftyp`, etc.).
- **Size Bounds**: Strictly enforced upload limits (`MAX_UPLOAD_SIZE_BYTES = 200MB`).
- **Path Traversal Protection**: Storage service sanitizes all relative keys, rejecting directory traversal attempts (`..`, absolute paths outside storage root).
- **Execution Prevention**: Uploaded assets are treated strictly as binary blobs; no uploaded file is executed in the server runtime.

## 2. Server-Side Request Forgery (SSRF) Protection
Target URL monitoring enforces strict network validation in `is_ssrf_safe_url`:
- DNS resolution checks: domain names are resolved to IPv4 addresses.
- Private IP ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`) are blocked.
- Loopback addresses (`127.0.0.0/8`, `::1`), link-local (`169.254.0.0/16`), and multicast addresses are rejected.
- Protocol restrictions: Only standard `http` and `https` protocols are permitted; `file://`, `gopher://`, `ftp://` are rejected immediately.

## 3. Cryptographic Signatures & Secrets Management
- **Ed25519 Signatures**: Provenance statements are signed using asymmetric Ed25519 cryptography. Private keys are never exposed over the API or embedded in client code.
- **Password Security**: Passwords are saved using Argon2id and bcrypt salted hashing.
- **JWT Authentication**: Tokens are signed using HS256 with 24-hour expiration.
- **Role-Based Access Control**: Cross-user asset modifications and administrative endpoints are strictly protected by ownership and role dependencies.

