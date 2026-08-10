from pathlib import Path

from ..core.config import settings


class LocalStorage:

    def __init__(self):
        self.upload_dir = Path(settings.upload_dir)
        self.upload_dir.mkdir(parents=True, exist_ok=True)

    def get_file_path(self, filename: str) -> Path:
        return self.upload_dir / filename

    def get_dataset_path(self, dataset_id: str) -> Path | None:
        matches = list(self.upload_dir.glob(f"{dataset_id}.*"))

        if not matches:
            return None

        return matches[0]


storage = LocalStorage()