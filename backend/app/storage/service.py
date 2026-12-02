import os
import hashlib
import uuid
import shutil
from typing import Tuple, Optional
from app.core.config import settings


class StorageService:
    def __init__(self):
        self.backend = settings.STORAGE_BACKEND
        self.local_root = os.path.abspath(settings.STORAGE_LOCAL_DIR)
        os.makedirs(os.path.join(self.local_root, "uploads"), exist_ok=True)
        os.makedirs(os.path.join(self.local_root, "watermarked"), exist_ok=True)
        os.makedirs(os.path.join(self.local_root, "reports"), exist_ok=True)
        os.makedirs(os.path.join(self.local_root, "temp"), exist_ok=True)

        self._s3_client = None
        if self.backend in ["minio", "s3"]:
            try:
                import boto3
                self._s3_client = boto3.client(
                    "s3",
                    endpoint_url=settings.S3_ENDPOINT_URL,
                    aws_access_key_id=settings.S3_ACCESS_KEY,
                    aws_secret_access_key=settings.S3_SECRET_KEY,
                    region_name=settings.S3_REGION
                )
                # Ensure bucket exists
                try:
                    self._s3_client.create_bucket(Bucket=settings.S3_BUCKET_NAME)
                except Exception:
                    pass
            except Exception as e:
                # Fallback to local storage if S3 fails
                self.backend = "local"

    def _safe_local_path(self, storage_key: str) -> str:
        """Resolve storage key to a secure local file path preventing path traversal."""
        clean_key = os.path.normpath(storage_key).lstrip("\\/").replace("..", "")
        full_path = os.path.abspath(os.path.join(self.local_root, clean_key))
        if not full_path.startswith(self.local_root):
            raise ValueError("Potential path traversal detected in storage key.")
        return full_path

    def save_bytes(self, file_bytes: bytes, filename: str, subfolder: str = "uploads") -> Tuple[str, str, int]:
        """
        Save raw bytes to storage.
        Returns (storage_key, sha256_hash, file_size).
        """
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
            self._s3_client.put_object(
                Bucket=settings.S3_BUCKET_NAME,
                Key=storage_key,
                Body=file_bytes
            )

        return storage_key, sha256, file_size

    def get_bytes(self, storage_key: str) -> bytes:
        """Read bytes from storage."""
        if self.backend == "local" or self._s3_client is None:
            local_path = self._safe_local_path(storage_key)
            if not os.path.exists(local_path):
                raise FileNotFoundError(f"Storage key {storage_key} not found.")
            with open(local_path, "rb") as f:
                return f.read()
        else:
            response = self._s3_client.get_object(
                Bucket=settings.S3_BUCKET_NAME,
                Key=storage_key
            )
            return response["Body"].read()

    def get_local_path_for_reading(self, storage_key: str) -> str:
        """
        Return an accessible local filesystem path for libraries (e.g. OpenCV / FFmpeg).
        If stored in S3, downloads to a local cache.
        """
        local_path = self._safe_local_path(storage_key)
        if os.path.exists(local_path):
            return local_path

        if self._s3_client is not None:
            os.makedirs(os.path.dirname(local_path), exist_ok=True)
            self._s3_client.download_file(settings.S3_BUCKET_NAME, storage_key, local_path)
            return local_path

        raise FileNotFoundError(f"File {storage_key} could not be located.")

    def delete(self, storage_key: str) -> bool:
        """Delete file from storage."""
        try:
            if self.backend == "local" or self._s3_client is None:
                local_path = self._safe_local_path(storage_key)
                if os.path.exists(local_path):
                    os.remove(local_path)
                    return True
            else:
                self._s3_client.delete_object(
                    Bucket=settings.S3_BUCKET_NAME,
                    Key=storage_key
                )
                return True
        except Exception:
            return False
        return False


storage_service = StorageService()

