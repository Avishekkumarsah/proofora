import os
import base64
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
import jwt
from passlib.context import CryptContext
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives import serialization
from app.core.config import settings

# Password hashing context (bcrypt with argon2 compatibility)
pwd_context = CryptContext(schemes=["bcrypt", "argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    """Hash raw password securely."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify raw password against hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str, role: str = "user", expires_delta: Optional[timedelta] = None) -> str:
    """Generate signed JWT access token."""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode: Dict[str, Any] = {
        "sub": str(subject),
        "role": role,
        "exp": expire,
        "iat": datetime.now(timezone.utc)
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decode and validate JWT access token."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except (jwt.PyJWTError, Exception):
        return None


# --- Ed25519 Cryptographic Signatures for Provenance & Receipts ---

def get_or_create_server_ed25519_keypair() -> Tuple[ed25519.Ed25519PrivateKey, str]:
    """
    Retrieve or automatically generate the server's Ed25519 private key.
    Returns (private_key_obj, base64_public_key).
    """
    key_path = settings.ED25519_KEY_PATH
    os.makedirs(os.path.dirname(key_path), exist_ok=True)
    
    if os.path.exists(key_path):
        with open(key_path, "rb") as f:
            private_key = serialization.load_pem_private_key(f.read(), password=None)
    else:
        private_key = ed25519.Ed25519PrivateKey.generate()
        pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        with open(key_path, "wb") as f:
            f.write(pem)
            
    public_key = private_key.public_key()
    pub_bytes = public_key.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw
    )
    b64_pub = base64.b64encode(pub_bytes).decode("utf-8")
    return private_key, b64_pub


def sign_provenance_statement(statement_bytes: bytes, private_key: Optional[ed25519.Ed25519PrivateKey] = None) -> Tuple[str, str]:
    """
    Sign a raw provenance statement using Ed25519.
    Returns (base64_signature, base64_public_key).
    """
    if private_key is None:
        private_key, b64_pub = get_or_create_server_ed25519_keypair()
    else:
        pub_bytes = private_key.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw
        )
        b64_pub = base64.b64encode(pub_bytes).decode("utf-8")
        
    signature = private_key.sign(statement_bytes)
    b64_sig = base64.b64encode(signature).decode("utf-8")
    return b64_sig, b64_pub


def verify_provenance_signature(statement_bytes: bytes, signature_b64: str, public_key_b64: str) -> bool:
    """
    Verify Ed25519 signature against statement and public key.
    """
    try:
        sig_bytes = base64.b64decode(signature_b64)
        pub_bytes = base64.b64decode(public_key_b64)
        public_key = ed25519.Ed25519PublicKey.from_public_bytes(pub_bytes)
        public_key.verify(sig_bytes, statement_bytes)
        return True
    except Exception:
        return False

