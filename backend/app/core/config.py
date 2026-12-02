import os
from typing import List, Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "VERITY"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "verity_super_secret_signing_key_change_in_production_32chars"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    ALGORITHM: str = "HS256"

    # Host & Port
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    ALLOWED_HOSTS: List[str] = ["*"]
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:5173",
        "*"
    ]

    # Database
    DATABASE_URL: str = Field(
        default="sqlite:///./verity.db",
        description="PostgreSQL connection string for prod, SQLite for local testing"
    )

    # Redis & Workers
    REDIS_URL: str = "redis://localhost:6379/0"
    USE_BACKGROUND_THREADS_FALLBACK: bool = True

    # Storage
    STORAGE_BACKEND: str = "local"  # "local" or "minio" / "s3"
    STORAGE_LOCAL_DIR: str = os.path.abspath("./storage")
    S3_ENDPOINT_URL: Optional[str] = "http://localhost:9000"
    S3_ACCESS_KEY: Optional[str] = "minioadmin"
    S3_SECRET_KEY: Optional[str] = "minioadmin"
    S3_BUCKET_NAME: str = "verity-assets"
    S3_REGION: str = "us-east-1"

    # Uploads limits
    MAX_UPLOAD_SIZE_BYTES: int = 200 * 1024 * 1024  # 200 MB
    ALLOWED_IMAGE_EXTENSIONS: List[str] = [".png", ".jpg", ".jpeg", ".webp"]
    ALLOWED_VIDEO_EXTENSIONS: List[str] = [".mp4", ".mov", ".webm"]
    ALLOWED_DOCUMENT_EXTENSIONS: List[str] = [".pdf", ".docx", ".txt"]

    # Cryptographic keys
    ED25519_KEY_PATH: str = os.path.abspath("./keys/verity_ed25519_server.key")

    # Blockchain
    BLOCKCHAIN_ENABLED: bool = True
    BLOCKCHAIN_RPC_URL: str = "http://localhost:8545"
    CONTRACT_ADDRESS: str = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
    BLOCKCHAIN_PRIVATE_KEY: Optional[str] = "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
    CHAIN_ID: int = 31337

    # Thresholds
    AI_DETECTION_THRESHOLD: float = 0.65
    PERCEPTUAL_HASH_HAMMING_THRESHOLD: int = 10
    DOCUMENT_SIMILARITY_THRESHOLD: float = 0.75


settings = Settings()

