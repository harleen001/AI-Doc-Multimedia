"""File upload and management routes."""
import os
import uuid
import threading
import logging
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.config import settings
from app.models.user import User
from app.models.file import UploadedFile
from app.models.chat import ActivityLog
from app.services.vector_store import delete_file_index

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/files", tags=["files"])

ALLOWED_EXTENSIONS = {".pdf", ".mp3", ".mp4"}
EXTENSION_TO_TYPE = {".pdf": "pdf", ".mp3": "mp3", ".mp4": "mp4"}


class FileResponse(BaseModel):
    id: str
    filename: str
    originalName: str
    fileType: str
    fileSize: int
    status: str
    summary: Optional[str] = None
    duration: Optional[float] = None
    pageCount: Optional[int] = None
    uploadedAt: str
    processedAt: Optional[str] = None


class FileStatusResponse(BaseModel):
    id: str
    status: str
    progress: int
    message: Optional[str] = None


class SummaryResponse(BaseModel):
    fileId: str
    summary: str
    generatedAt: str


def file_to_response(file: UploadedFile) -> FileResponse:
    return FileResponse(
        id=file.id,
        filename=file.filename,
        originalName=file.original_name,
        fileType=file.file_type,
        fileSize=file.file_size,
        status=file.status,
        summary=file.summary,
        duration=file.duration,
        pageCount=file.page_count,
        uploadedAt=file.uploaded_at.isoformat(),
        processedAt=file.processed_at.isoformat() if file.processed_at else None,
    )


@router.get("", response_model=List[FileResponse])
def list_files(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    files = db.query(UploadedFile).filter(
        UploadedFile.user_id == current_user.id
    ).order_by(UploadedFile.uploaded_at.desc()).all()
    return [file_to_response(f) for f in files]


@router.post("/upload", response_model=FileResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
        )

    file_type = EXTENSION_TO_TYPE[ext]
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    unique_filename = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)

    content = await file.read()
    file_size = len(content)

    if file_size > settings.MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="File too large")

    with open(file_path, "wb") as f:
        f.write(content)

    db_file = UploadedFile(
        user_id=current_user.id,
        filename=unique_filename,
        original_name=file.filename,
        file_type=file_type,
        file_size=file_size,
        file_path=file_path,
        status="pending",
        progress=0,
    )
    db.add(db_file)
    db.commit()
    db.refresh(db_file)

    activity = ActivityLog(
        user_id=current_user.id,
        type="file_uploaded",
        description=f"Uploaded {file.filename}",
        file_id=db_file.id,
        file_name=file.filename,
    )
    db.add(activity)
    db.commit()

    from app.services.ingestion import process_file_async

    thread = threading.Thread(
        target=process_file_async,
        args=(db_file.id, file_type, settings.DATABASE_URL),
        daemon=True,
    )
    thread.start()

    return file_to_response(db_file)


@router.get("/{file_id}", response_model=FileResponse)
def get_file(
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file = db.query(UploadedFile).filter(
        UploadedFile.id == file_id,
        UploadedFile.user_id == current_user.id,
    ).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")
    return file_to_response(file)


@router.delete("/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_file(
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file = db.query(UploadedFile).filter(
        UploadedFile.id == file_id,
        UploadedFile.user_id == current_user.id,
    ).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    if os.path.exists(file.file_path):
        os.unlink(file.file_path)

    delete_file_index(file_id)
    db.delete(file)
    db.commit()


@router.post("/{file_id}/summarize", response_model=SummaryResponse)
def summarize_file(
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file = db.query(UploadedFile).filter(
        UploadedFile.id == file_id,
        UploadedFile.user_id == current_user.id,
    ).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    if file.status != "ready":
        raise HTTPException(
            status_code=422,
            detail=f"File is not ready yet (status: {file.status}). Please wait for processing."
        )

    from app.services.rag_service import summarize_file as gen_summary
    summary = gen_summary([file_id], file.original_name)

    file.summary = summary
    db.commit()

    return SummaryResponse(
        fileId=file_id,
        summary=summary,
        generatedAt=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/{file_id}/status", response_model=FileStatusResponse)
def get_file_status(
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    file = db.query(UploadedFile).filter(
        UploadedFile.id == file_id,
        UploadedFile.user_id == current_user.id,
    ).first()
    if not file:
        raise HTTPException(status_code=404, detail="File not found")

    return FileStatusResponse(
        id=file.id,
        status=file.status,
        progress=file.progress or 0,
        message=file.status_message,
    )
