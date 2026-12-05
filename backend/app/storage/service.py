import hashlib
import os
import uuid
from typing import Optional, Tuple
from app.core.config import settings


class StorageService:
    """Private file storage adapter supporting local disk and S3/MinIO."""

    def __init__(self):
        self.backend = settings.STORAGE_BACKEND
        self.local_root = os.path.abspath(settings.STORAGE_LOCAL_DIR)
        for sub in ("uploads", "reports", "temp"):
            os.makedirs(os.path.join(self.local_root, sub), exist_ok=True)

        self._s3_client: Optional[object] = None
        if self.backend in ("minio", "s3") and settings.S3_ENDPOINT_URL:
            try:
                import boto3
                from botocore.client import Config

                self._s3_client = boto3.client(
                    "s3",
                    endpoint_url=settings.S3_ENDPOINT_URL,
                    aws_access_key_id=settings.S3_ACCESS_KEY,
                    aws_secret_access_key=settings.S3_SECRET_KEY,
                    config=Config(signature_version="s3v4"),
                    region_name="us-east-1",
                )
            except Exception:
                self.backend = "local"
                self._s3_client = None

    def _safe_local_path(self, storage_key: str) -> str:
        clean_key = os.path.normpath(storage_key).lstrip("\\/").replace("..", "")
        full_path = os.path.abspath(os.path.join(self.local_root, clean_key))
        if not full_path.startswith(self.local_root):
            raise ValueError("Invalid storage key path.")
        return full_path

    def save_bytes(self, file_bytes: bytes, filename: str, subfolder: str = "uploads") -> Tuple[str, str, int]:
        """Persist bytes to local storage or S3/MinIO and return (storage_key, sha256, size)."""
        sha256 = hashlib.sha256(file_bytes).hexdigest()
        file_size = len(file_bytes)
        ext = os.path.splitext(filename)[1].lower()
        unique_name = f"{uuid.uuid4().hex[:16]}_{sha256[:12]}{ext}"
        storage_key = f"{subfolder}/{unique_name}"

        if self.backend == "local" or self._s3_client is None:
            local_path = self._safe_local_path(storage_key)
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            with open(local_path, "wb") as f:
                f.write(file_bytes)
        else:
            self._s3_client.put_object(  # type: ignore[attr-defined]
                Bucket=settings.S3_BUCKET_NAME,
                Key=storage_key,
                Body=file_bytes,
            )

        return storage_key, sha256, file_size

    def get_bytes(self, storage_key: str) -> bytes:
        """Read bytes back from storage."""
        if self.backend == "local" or self._s3_client is None:
            local_path = self._safe_local_path(storage_key)
            if not os.path.exists(local_path):
                raise FileNotFoundError(f"Storage key {storage_key} not found.")
            with open(local_path, "rb") as f:
                return f.read()

        response = self._s3_client.get_object(  # type: ignore[attr-defined]
            Bucket=settings.S3_BUCKET_NAME,
            Key=storage_key,
        )
        return response["Body"].read()

    def delete(self, storage_key: str) -> bool:
        """Delete stored object."""
        try:
            if self.backend == "local" or self._s3_client is None:
                local_path = self._safe_local_path(storage_key)
                if os.path.exists(local_path):
                    os.remove(local_path)
                    return True
            else:
                self._s3_client.delete_object(  # type: ignore[attr-defined]
                    Bucket=settings.S3_BUCKET_NAME,
                    Key=storage_key,
                )
                return True
        except Exception:
            return False
        return False


storage_service = StorageService()
