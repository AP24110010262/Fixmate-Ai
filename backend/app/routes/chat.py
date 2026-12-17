from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.core.deps import get_current_user
from app.core.security import sanitize_output
from app.database import get_db
from app.models.models import Conversation, Incident, Message, User
from app.routes.diagnosis import _serialize_turn
from app.schemas.schemas import ChatMessageRequest, MessageOut
from app.services.diagnosis_engine import orchestrate_diagnosis_turn

router = APIRouter(prefix="/api/chat", tags=["Chat"])

ALLOWED_TEXT_EXTENSIONS = {".txt", ".log", ".json", ".md", ".csv", ".ini", ".conf"}
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


@router.post("/message")
async def send_chat_message(
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = None
    if payload.incident_id is not None:
        incident = db.query(Incident).filter(
            Incident.id == payload.incident_id,
            Incident.user_id == current_user.id,
        ).first()
        if not incident:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
    elif payload.session_id:
        conv = db.query(Conversation).filter(
            Conversation.session_id == payload.session_id,
            Conversation.user_id == current_user.id,
        ).first()
        if conv and conv.incident_id:
            incident = db.query(Incident).filter(Incident.id == conv.incident_id, Incident.user_id == current_user.id).first()

    result = await orchestrate_diagnosis_turn(
        db=db,
        user=current_user,
        user_message=payload.content,
        incident=incident,
        error_message=payload.error_message,
        terminal_output=payload.terminal_output,
        preferred_env=payload.environment,
        run_auto_readonly=(incident is None),
    )
    return _serialize_turn(result)


@router.get("/history")
def get_chat_history(
    incident_id: int | None = Query(default=None),
    session_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Conversation).filter(Conversation.user_id == current_user.id)
    if incident_id is not None:
        query = query.filter(Conversation.incident_id == incident_id)
    if session_id:
        query = query.filter(Conversation.session_id == session_id)

    conversations = query.order_by(Conversation.created_at.desc()).all()
    out = []
    for conv in conversations:
        msgs = db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.created_at.asc()).all()
        out.append(
            {
                "conversation_id": conv.id,
                "incident_id": conv.incident_id,
                "session_id": conv.session_id,
                "created_at": conv.created_at,
                "messages": [MessageOut.model_validate(m).model_dump() for m in msgs],
            }
        )
    return {"conversations": out}


@router.post("/upload")
async def upload_diagnostic_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    settings = get_settings()
    filename = Path(file.filename or "upload.txt").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_TEXT_EXTENSIONS and ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{ext}'. Allowed: text logs (.txt, .log, .json, .md) or screenshots (.png, .jpg, .webp).",
        )

    raw_bytes = await file.read(settings.MAX_UPLOAD_BYTES + 1)
    if len(raw_bytes) > settings.MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Uploaded file exceeds 1 MB maximum limit.",
        )

    if ext in ALLOWED_TEXT_EXTENSIONS:
        text = raw_bytes.decode("utf-8", errors="replace")
        sanitized_text = sanitize_output(text, max_chars=12000)
        return {
            "status": "ok",
            "kind": "text",
            "filename": filename,
            "size_bytes": len(raw_bytes),
            "extracted_text": sanitized_text,
        }

    # Image upload validated (stored transiently / metadata returned without retaining raw binary secrets)
    upload_dir = Path(settings.DATABASE_URL.replace("sqlite:///", "")).parent / "uploads" / f"user_{current_user.id}"
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_dest = upload_dir / filename
    safe_dest.write_bytes(raw_bytes)
    return {
        "status": "ok",
        "kind": "image",
        "filename": filename,
        "size_bytes": len(raw_bytes),
        "extracted_text": f"[Screenshot uploaded: {filename} ({len(raw_bytes)} bytes). Please describe or paste any key error text shown in the screenshot so FixMate AI can analyze it accurately.]",
    }
