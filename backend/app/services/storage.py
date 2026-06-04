"""MinIO storage service — upload, download, presigned URLs."""

from io import BytesIO
from typing import Optional

from minio import Minio
from minio.error import S3Error

from app.config import settings


class StorageService:
    """Wraps MinIO client for document and result file operations."""

    def __init__(self):
        self.client = Minio(
            endpoint=settings.MINIO_ENDPOINT,
            access_key=settings.MINIO_ACCESS_KEY,
            secret_key=settings.MINIO_SECRET_KEY,
            secure=settings.MINIO_SECURE,
        )
        self._ensure_buckets()

    def _ensure_buckets(self):
        """Create buckets if they don't exist."""
        for bucket in [settings.MINIO_BUCKET_DOCUMENTS, settings.MINIO_BUCKET_RESULTS]:
            if not self.client.bucket_exists(bucket):
                self.client.make_bucket(bucket)

    def upload_bytes(
        self,
        bucket: str,
        object_key: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Upload raw bytes to a bucket. Returns the object key."""
        self.client.put_object(
            bucket_name=bucket,
            object_name=object_key,
            data=BytesIO(data),
            length=len(data),
            content_type=content_type,
        )
        return object_key

    def download_bytes(self, bucket: str, object_key: str) -> bytes:
        """Download an object as raw bytes."""
        response = self.client.get_object(bucket, object_key)
        try:
            return response.read()
        finally:
            response.close()
            response.release_conn()

    def get_presigned_url(self, bucket: str, object_key: str, expires_seconds: int = 3600) -> str:
        """Generate a presigned GET URL for temporary public access."""
        return self.client.presigned_get_object(
            bucket_name=bucket,
            object_name=object_key,
            expires=expires_seconds,
        )

    def object_exists(self, bucket: str, object_key: str) -> bool:
        """Check if an object exists."""
        try:
            self.client.stat_object(bucket, object_key)
            return True
        except S3Error:
            return False

    def delete_object(self, bucket: str, object_key: str) -> None:
        """Delete an object."""
        self.client.remove_object(bucket, object_key)


# Singleton instance
_storage: Optional[StorageService] = None


def get_storage() -> StorageService:
    """Get or create the singleton StorageService."""
    global _storage
    if _storage is None:
        _storage = StorageService()
    return _storage
