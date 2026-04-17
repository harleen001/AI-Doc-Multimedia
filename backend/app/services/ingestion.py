"""File ingestion orchestration service."""
import os
import logging
from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models.file import UploadedFile
from app.models.chat import ActivityLog
from app.services.pdf_service import extract_text_from_pdf
from app.services.transcription import transcribe_audio, transcribe_video, get_media_duration
from app.services.vector_store import split_text_into_chunks, split_segments_into_chunks, store_chunks_in_faiss
from app.core.config import settings

logger = logging.getLogger(__name__)


def update_file_status(db: Session, file_id: str, status: str, progress: int = 0, message: str = None):
    """Update file processing status in the database."""
    file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
    if file:
        file.status = status
        file.progress = progress
        file.status_message = message
        if status == "ready":
            file.processed_at = datetime.now(timezone.utc)
        db.commit()


def log_activity(db: Session, user_id: str, activity_type: str, description: str, file_id: str = None, file_name: str = None):
    """Log user activity."""
    activity = ActivityLog(
        user_id=user_id,
        type=activity_type,
        description=description,
        file_id=file_id,
        file_name=file_name,
    )
    db.add(activity)
    db.commit()


def process_pdf(db: Session, file: UploadedFile):
    """Process a PDF file: extract text, chunk it, and store in FAISS."""
    try:
        update_file_status(db, file.id, "processing", 10, "Extracting PDF text")
        result = extract_text_from_pdf(file.file_path)

        update_file_status(db, file.id, "processing", 40, "Updating metadata")
        db_file = db.query(UploadedFile).filter(UploadedFile.id == file.id).first()
        db_file.page_count = result["page_count"]
        db.commit()

        update_file_status(db, file.id, "processing", 60, "Chunking and indexing")
        chunks = []
        for page in result["pages"]:
            page_chunks = split_text_into_chunks(
                page["text"],
                metadata={
                    "file_id": file.id,
                    "file_name": file.original_name,
                    "page_number": page["page_number"],
                    "source": "pdf",
                },
            )
            chunks.extend(page_chunks)

        if chunks:
            store_chunks_in_faiss(file.id, chunks)

        update_file_status(db, file.id, "ready", 100, "Processing complete")
        log_activity(db, file.user_id, "file_processed", f"Processed PDF: {file.original_name}", file.id, file.original_name)

    except Exception as e:
        logger.error(f"PDF processing failed for {file.id}: {e}")
        update_file_status(db, file.id, "failed", 0, str(e))


def process_audio(db: Session, file: UploadedFile):
    """Process an audio file: transcribe with Whisper and store in FAISS."""
    try:
        update_file_status(db, file.id, "processing", 10, "Starting transcription")
        result = transcribe_audio(file.file_path, settings.WHISPER_MODEL)

        update_file_status(db, file.id, "processing", 70, "Indexing transcription")
        db_file = db.query(UploadedFile).filter(UploadedFile.id == file.id).first()
        db_file.duration = result.get("duration")
        db.commit()

        chunks = split_segments_into_chunks(result["segments"], file.id, file.original_name)
        if chunks:
            store_chunks_in_faiss(file.id, chunks)

        update_file_status(db, file.id, "ready", 100, "Processing complete")
        log_activity(db, file.user_id, "file_processed", f"Transcribed audio: {file.original_name}", file.id, file.original_name)

    except Exception as e:
        logger.error(f"Audio processing failed for {file.id}: {e}")
        update_file_status(db, file.id, "failed", 0, str(e))


def process_video(db: Session, file: UploadedFile):
    """Process a video file: extract audio, transcribe, and store in FAISS."""
    try:
        update_file_status(db, file.id, "processing", 5, "Extracting audio from video")
        result = transcribe_video(file.file_path, settings.WHISPER_MODEL)

        update_file_status(db, file.id, "processing", 70, "Indexing transcription")
        db_file = db.query(UploadedFile).filter(UploadedFile.id == file.id).first()
        db_file.duration = result.get("duration")
        db.commit()

        chunks = split_segments_into_chunks(result["segments"], file.id, file.original_name)
        if chunks:
            store_chunks_in_faiss(file.id, chunks)

        update_file_status(db, file.id, "ready", 100, "Processing complete")
        log_activity(db, file.user_id, "file_processed", f"Processed video: {file.original_name}", file.id, file.original_name)

    except Exception as e:
        logger.error(f"Video processing failed for {file.id}: {e}")
        update_file_status(db, file.id, "failed", 0, str(e))


def process_file_async(file_id: str, file_type: str, db_url: str):
    """Entry point for background processing (called in a thread)."""
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(db_url, connect_args={"check_same_thread": False} if "sqlite" in db_url else {})
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()

    try:
        file = db.query(UploadedFile).filter(UploadedFile.id == file_id).first()
        if not file:
            return

        if file_type == "pdf":
            process_pdf(db, file)
        elif file_type == "mp3":
            process_audio(db, file)
        elif file_type == "mp4":
            process_video(db, file)
    finally:
        db.close()
