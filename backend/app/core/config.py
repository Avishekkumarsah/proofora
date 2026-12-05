import os
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", ".env")
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(_ROOT_ENV_PATH, ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "VERITY"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "verity_super_secret_signing_key_change_in_production_32chars"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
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
    ]

    # Database
    DATABASE_URL: str = Field(
        default="sqlite:///./verity.db",
        description="PostgreSQL connection string for prod, SQLite for local testing",
    )

    # Storage (local or s3 / minio)
    STORAGE_BACKEND: str = "local"
    STORAGE_LOCAL_DIR: str = "./storage"
    S3_ENDPOINT_URL: str = ""
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_BUCKET_NAME: str = "verity-assets"

    # Cryptographic Authorship & Perceptual Matching
    ED25519_KEY_PATH: str = "./keys/ed25519_signing_key.pem"
    PERCEPTUAL_HASH_HAMMING_THRESHOLD: int = 12
    TEXT_SIMILARITY_THRESHOLD: float = 0.45

    # Blockchain Provenance (EVM / Hardhat / Foundry / Local Ledger)
    BLOCKCHAIN_ENABLED: bool = True
    BLOCKCHAIN_RPC_URL: str = "http://127.0.0.1:8545"
    CONTRACT_ADDRESS: str = "0x5FbDB2315678afecb367f032d93F642f64180aa3"
    BLOCKCHAIN_PRIVATE_KEY: str = ""
    CHAIN_ID: int = 31337
    REDIS_URL: str = "redis://localhost:6379/0"

    # Uploads limits
    MAX_UPLOAD_SIZE_BYTES: int = 200 * 1024 * 1024  # 200 MB
    ALLOWED_IMAGE_EXTENSIONS: List[str] = [".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".tiff"]
    ALLOWED_VIDEO_EXTENSIONS: List[str] = [".mp4", ".mov", ".webm", ".avi", ".mkv"]
    ALLOWED_DOCUMENT_EXTENSIONS: List[str] = [".pdf", ".docx", ".txt"]

    # AI Detection Models (Offline Fallback Ensemble)
    ENABLE_ML_MODELS: bool = True
    AI_IMAGE_MODEL_ID: str = "Smogy/SMOGY-Ai-images-detector"
    AI_IMAGE_SECONDARY_MODEL_ID: str = "Organika/sdxl-detector"
    AI_IMAGE_TERTIARY_MODEL_ID: str = "umm-maybe/AI-image-detector"
    AI_TEXT_MODEL_ID: str = "Hello-SimpleAI/chatgpt-detector-roberta"
    AI_TEXT_SECONDARY_MODEL_ID: str = "fakespot-ai/roberta-base-ai-text-detection-v1"
    AI_TEXT_CAUSAL_MODEL_ID: str = "distilgpt2"

    # Optional Cloud API Upgrade: Sightengine (`genai` model)
    SIGHTENGINE_API_USER: str = ""
    SIGHTENGINE_API_SECRET: str = ""


settings = Settings()
