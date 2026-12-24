"""Route for uploading and persisting incident log files to data/uploaded_logs/."""

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.config import settings
from app.models.schemas import UploadLogResponse
from app.services.database import db_manager

router = APIRouter(tags=["Uploads"])


@router.post("/upload-log", response_model=UploadLogResponse)
async def upload_log_file(file: UploadFile = File(...)) -> UploadLogResponse:
    """Validate and save an uploaded log file (.log, .txt, .json, .csv) into data/uploaded_logs/."""
    filename = file.filename or "uploaded.log"
    extension = Path(filename).suffix.lower()

    if extension not in settings.ALLOWED_LOG_EXTENSIONS:
        allowed = ", ".join(settings.ALLOWED_LOG_EXTENSIONS)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{extension}'. Allowed types: {allowed}",
        )

    raw_bytes = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(raw_bytes) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {settings.MAX_UPLOAD_SIZE_MB} MB upload limit.",
        )

    if len(raw_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    saved = await db_manager.save_log_file(filename, raw_bytes)
    return UploadLogResponse(**saved)


@router.get("/uploaded-logs")
async def list_uploaded_logs() -> list:
    """List every log file currently stored inside data/uploaded_logs/."""
    return await db_manager.list_log_files()
