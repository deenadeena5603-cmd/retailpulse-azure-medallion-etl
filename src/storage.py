from __future__ import annotations

import io
from pathlib import Path
import pandas as pd

from src.config import Settings


class LakehouseStorage:
    """Unified storage layer for local filesystem or Azure Blob/ADLS Gen2."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.backend = settings.storage_backend.lower()
        self._blob_service = None

        if self.backend == "azure":
            from azure.storage.blob import BlobServiceClient

            if settings.azure_storage_connection_string:
                self._blob_service = BlobServiceClient.from_connection_string(
                    settings.azure_storage_connection_string
                )
            elif settings.azure_storage_account_url:
                from azure.identity import DefaultAzureCredential

                self._blob_service = BlobServiceClient(
                    account_url=settings.azure_storage_account_url,
                    credential=DefaultAzureCredential(),
                )
            else:
                raise ValueError("Azure storage credentials are not configured.")

    def _local_path(self, layer: str, relative_path: str) -> Path:
        path = self.settings.local_data_dir / layer / relative_path
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def write_csv(self, df: pd.DataFrame, layer: str, relative_path: str) -> str:
        if self.backend == "local":
            path = self._local_path(layer, relative_path)
            df.to_csv(path, index=False)
            return str(path)

        csv_bytes = df.to_csv(index=False).encode("utf-8")
        self._upload_bytes(layer, relative_path, csv_bytes)
        return f"az://{layer}/{relative_path}"

    def write_parquet(self, df: pd.DataFrame, layer: str, relative_path: str) -> str:
        if self.backend == "local":
            path = self._local_path(layer, relative_path)
            df.to_parquet(path, index=False)
            return str(path)

        buf = io.BytesIO()
        df.to_parquet(buf, index=False)
        self._upload_bytes(layer, relative_path, buf.getvalue())
        return f"az://{layer}/{relative_path}"

    def read_csv(self, layer: str, relative_path: str) -> pd.DataFrame:
        if self.backend == "local":
            return pd.read_csv(self._local_path(layer, relative_path))
        data = self._download_bytes(layer, relative_path)
        return pd.read_csv(io.BytesIO(data))

    def read_parquet(self, layer: str, relative_path: str) -> pd.DataFrame:
        if self.backend == "local":
            return pd.read_parquet(self._local_path(layer, relative_path))
        data = self._download_bytes(layer, relative_path)
        return pd.read_parquet(io.BytesIO(data))

    def _upload_bytes(self, container: str, blob_name: str, data: bytes) -> None:
        container_client = self._blob_service.get_container_client(container)
        if not container_client.exists():
            container_client.create_container()
        container_client.upload_blob(name=blob_name, data=data, overwrite=True)

    def _download_bytes(self, container: str, blob_name: str) -> bytes:
        blob_client = self._blob_service.get_blob_client(container=container, blob=blob_name)
        return blob_client.download_blob().readall()
