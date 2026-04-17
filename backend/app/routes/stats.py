"""Dashboard stats and activity routes."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
from pydantic import BaseModel, Field
from datetime import datetime, timezone
import uuid

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.file import UploadedFile
from app.models.chat import ChatSession, ChatMessage, ActivityLog

router = APIRouter(prefix="/stats", tags=["stats"])


class FilesByType(BaseModel):
    pdf: int
    mp3: int
    mp4: int


class DashboardStatsResponse(BaseModel):
    totalFiles: int
    filesReady: int
    filesProcessing: int
    totalChats: int
    totalMessages: int
    filesByType: FilesByType


class ActivityItemResponse(BaseModel):
    id: str
    type: str
    description: str
    fileId: str | None = None
    fileName: str | None = None
    createdAt: str


@router.get("/dashboard", response_model=DashboardStatsResponse)
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    total_files = db.query(UploadedFile).filter(UploadedFile.user_id == current_user.id).count()
    files_ready = db.query(UploadedFile).filter(
        UploadedFile.user_id == current_user.id,
        UploadedFile.status == "ready",
    ).count()
    files_processing = db.query(UploadedFile).filter(
        UploadedFile.user_id == current_user.id,
        UploadedFile.status.in_(["pending", "processing"]),
    ).count()

    pdf_count = db.query(UploadedFile).filter(
        UploadedFile.user_id == current_user.id,
        UploadedFile.file_type == "pdf",
    ).count()
    mp3_count = db.query(UploadedFile).filter(
        UploadedFile.user_id == current_user.id,
        UploadedFile.file_type == "mp3",
    ).count()
    mp4_count = db.query(UploadedFile).filter(
        UploadedFile.user_id == current_user.id,
        UploadedFile.file_type == "mp4",
    ).count()

    sessions = db.query(ChatSession).filter(ChatSession.user_id == current_user.id).all()
    session_ids = [s.id for s in sessions]

    total_messages = 0
    if session_ids:
        total_messages = db.query(ChatMessage).filter(
            ChatMessage.session_id.in_(session_ids)
        ).count()

    return DashboardStatsResponse(
        totalFiles=total_files,
        filesReady=files_ready,
        filesProcessing=files_processing,
        totalChats=len(sessions),
        totalMessages=total_messages,
        filesByType=FilesByType(pdf=pdf_count, mp3=mp3_count, mp4=mp4_count),
    )


@router.get("/recent-activity", response_model=List[ActivityItemResponse])
def get_recent_activity(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    activities = db.query(ActivityLog).filter(
        ActivityLog.user_id == current_user.id
    ).order_by(ActivityLog.created_at.desc()).limit(20).all()

    return [
        ActivityItemResponse(
            id=a.id,
            type=a.type,
            description=a.description,
            fileId=a.file_id,
            fileName=a.file_name,
            createdAt=a.created_at.isoformat(),
        )
        for a in activities
    ]
