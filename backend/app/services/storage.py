"""S3-compatible object storage service."""


class StorageService:
    def __init__(
        self, endpoint_url: str, access_key: str, secret_key: str, bucket_name: str
    ):
        self.endpoint_url = endpoint_url
        self.access_key = access_key
        self.secret_key = secret_key
        self.bucket_name = bucket_name

    async def upload_file(
        self, key: str, data: bytes, content_type: str = "application/octet-stream"
    ) -> str:
        """Upload a file to S3. Returns the URL."""
        # Placeholder - in production, use aioboto3 or similar
        return f"{self.endpoint_url}/{self.bucket_name}/{key}"

    async def get_file(self, key: str) -> bytes:
        """Download a file from S3."""
        # Placeholder
        return b""

    async def delete_file(self, key: str) -> None:
        """Delete a file from S3."""
        pass
