from fastapi import APIRouter, File, UploadFile

from ...services.dataset_service import dataset_service
from ...services.profiling_service import profiling_service


router = APIRouter(
    prefix="/datasets",
    tags=["Datasets"],
)


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
):
    result = await dataset_service.save_dataset(file)

    return result

@router.get("/{dataset_id}/profile")
async def get_dataset_profile(
    dataset_id: str,
):
    return profiling_service.profile_dataset(
        dataset_id
    )