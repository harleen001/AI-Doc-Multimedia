"""Chat session and messaging routes."""
import logging
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.file import UploadedFile
from app.models.chat import ChatSession, ChatMessage, ActivityLog

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


class ChatSessionResponse(BaseModel):
    id: str
    title: str
    fileIds: List[str]
    messageCount: int
    createdAt: str
    updatedAt: str


class ChatMessageResponse(BaseModel):
    id: str
    sessionId: str
    role: str
    content: str
    sourceFileId: Optional[str] = None
    sourceFileName: Optional[str] = None
    timestamp: Optional[float] = None
    timestampEnd: Optional[float] = None
    createdAt: str


class ChatSessionWithMessagesResponse(BaseModel):
    id: str
    title: str
    fileIds: List[str]
    messages: List[ChatMessageResponse]
    createdAt: str
    updatedAt: str


class CreateSessionRequest(BaseModel):
    title: str
    fileIds: List[str]


class SendMessageRequest(BaseModel):
    content: str


def session_to_response(session: ChatSession, db: Session) -> ChatSessionResponse:
    count = db.query(ChatMessage).filter(ChatMessage.session_id == session.id).count()
    return ChatSessionResponse(
        id=session.id,
        title=session.title,
        fileIds=session.file_ids or [],
        messageCount=count,
        createdAt=session.created_at.isoformat(),
        updatedAt=session.updated_at.isoformat(),
    )


def message_to_response(msg: ChatMessage) -> ChatMessageResponse:
    return ChatMessageResponse(
        id=msg.id,
        sessionId=msg.session_id,
        role=msg.role,
        content=msg.content,
        sourceFileId=msg.source_file_id,
        sourceFileName=msg.source_file_name,
        timestamp=msg.timestamp,
        timestampEnd=msg.timestamp_end,
        createdAt=msg.created_at.isoformat(),
    )


@router.get("/sessions", response_model=List[ChatSessionResponse])
def list_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sessions = db.query(ChatSession).filter(
        ChatSession.user_id == current_user.id
    ).order_by(ChatSession.updated_at.desc()).all()
    return [session_to_response(s, db) for s in sessions]


@router.post("/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    request: CreateSessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    for file_id in request.fileIds:
        file = db.query(UploadedFile).filter(
            UploadedFile.id == file_id,
            UploadedFile.user_id == current_user.id,
        ).first()
        if not file:
            raise HTTPException(status_code=404, detail=f"File {file_id} not found")

    session = ChatSession(
        user_id=current_user.id,
        title=request.title,
        file_ids=request.fileIds,
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    activity = ActivityLog(
        user_id=current_user.id,
        type="chat_created",
        description=f"Started chat: {request.title}",
    )
    db.add(activity)
    db.commit()

    return session_to_response(session, db)


@router.get("/sessions/{session_id}", response_model=ChatSessionWithMessagesResponse)
def get_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at.asc()).all()

    return ChatSessionWithMessagesResponse(
        id=session.id,
        title=session.title,
        fileIds=session.file_ids or [],
        messages=[message_to_response(m) for m in messages],
        createdAt=session.created_at.isoformat(),
        updatedAt=session.updated_at.isoformat(),
    )


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    db.query(ChatMessage).filter(ChatMessage.session_id == session_id).delete()
    db.delete(session)
    db.commit()


@router.post("/sessions/{session_id}/messages", response_model=ChatMessageResponse)
def send_message(
    session_id: str,
    request: SendMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not request.content.strip():
        raise HTTPException(status_code=400, detail="Message content cannot be empty")

    session = db.query(ChatSession).filter(
        ChatSession.id == session_id,
        ChatSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Chat session not found")

    user_message = ChatMessage(
        session_id=session_id,
        role="user",
        content=request.content,
    )
    db.add(user_message)
    db.commit()

    history_messages = db.query(ChatMessage).filter(
        ChatMessage.session_id == session_id
    ).order_by(ChatMessage.created_at.asc()).limit(20).all()

    chat_history = [
        {"role": m.role, "content": m.content}
        for m in history_messages[:-1]
    ]

    from app.services.rag_service import answer_question
    result = answer_question(
        question=request.content,
        file_ids=session.file_ids or [],
        chat_history=chat_history,
    )

    ai_message = ChatMessage(
        session_id=session_id,
        role="assistant",
        content=result["answer"],
        source_file_id=result.get("source_file_id"),
        source_file_name=result.get("source_file_name"),
        timestamp=result.get("timestamp"),
        timestamp_end=result.get("timestamp_end"),
    )
    db.add(ai_message)

    session.updated_at = datetime.now(timezone.utc)

    activity = ActivityLog(
        user_id=current_user.id,
        type="message_sent",
        description=f"Asked: {request.content[:50]}...",
    )
    db.add(activity)
    db.commit()
    db.refresh(ai_message)

    return message_to_response(ai_message)
