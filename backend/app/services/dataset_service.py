import uuid
from pathlib import Path

from fastapi import UploadFile

from ..storage.local_storage import storage


ALLOWED_EXTENSIONS = {".csv", ".xlsx"}


class DatasetService:

    async def save_dataset(self, file: UploadFile) -> dict:

        extension = Path(file.filename).suffix.lower()

        if extension not in ALLOWED_EXTENSIONS:
            raise ValueError(
                "Only CSV and XLSX files are supported."
            )

        dataset_id = str(uuid.uuid4())

        filename = f"{dataset_id}{extension}"

        file_path = storage.get_file_path(filename)

        contents = await file.read()

        file_path.write_bytes(contents)

        return {
            "dataset_id": dataset_id,
            "filename": file.filename,
            "path": str(file_path),
        }


dataset_service = DatasetService()