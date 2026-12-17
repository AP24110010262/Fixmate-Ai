from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user
from app.database import get_db
from app.models.models import Conversation, DiagnosticAttempt, Incident, Message, User
from app.schemas.schemas import (
    DiagnosticAttemptOut,
    DiagnosisFollowUpRequest,
    DiagnosisStartRequest,
    IncidentOut,
    MessageOut,
)
from app.services.diagnosis_engine import orchestrate_diagnosis_turn

router = APIRouter(prefix="/api/diagnosis", tags=["Diagnosis"])


def _serialize_turn(result: dict) -> dict:
    return {
        "incident": IncidentOut.model_validate(result["incident"]).model_dump(),
        "session_id": result["session_id"],
        "ai_status": result["ai_status"],
        "ai_model": result["ai_model"],
        "ai_detail": result["ai_detail"],
        "structured_diagnosis": result["structured_diagnosis"],
        "proposed_commands": result["proposed_commands"],
        "diagnostic_evidence": result["diagnostic_evidence"],
        "hindsight_activity": result["hindsight_activity"],
        "attempts": [DiagnosticAttemptOut.model_validate(a).model_dump() for a in result["attempts"]],
        "messages": [MessageOut.model_validate(m).model_dump() for m in result["messages"]],
    }


@router.post("/start")
async def start_diagnosis(
    payload: DiagnosisStartRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = await orchestrate_diagnosis_turn(
        db=db,
        user=current_user,
        user_message=payload.problem_description,
        incident=None,
        title=payload.title,
        error_message=payload.error_message,
        terminal_output=payload.terminal_output,
        preferred_env=payload.environment,
        run_auto_readonly=payload.run_auto_readonly_diagnostics,
    )
    return _serialize_turn(result)


@router.post("/follow-up")
async def follow_up_diagnosis(
    payload: DiagnosisFollowUpRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(
        Incident.id == payload.incident_id,
        Incident.user_id == current_user.id,
    ).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    result = await orchestrate_diagnosis_turn(
        db=db,
        user=current_user,
        user_message=payload.message,
        incident=incident,
        error_message=payload.error_message,
        terminal_output=payload.terminal_output,
        preferred_env=payload.environment,
        run_auto_readonly=False,
    )
    return _serialize_turn(result)


@router.get("/{incident_id}")
def get_diagnosis(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(
        Incident.id == incident_id,
        Incident.user_id == current_user.id,
    ).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diagnosis incident not found.")

    attempts = db.query(DiagnosticAttempt).filter(DiagnosticAttempt.incident_id == incident.id).order_by(DiagnosticAttempt.created_at.asc()).all()
    conv = db.query(Conversation).filter(Conversation.incident_id == incident.id, Conversation.user_id == current_user.id).first()
    messages = db.query(Message).filter(Message.conversation_id == conv.id).order_by(Message.created_at.asc()).all() if conv else []

    return {
        "incident": IncidentOut.model_validate(incident).model_dump(),
        "session_id": conv.session_id if conv else None,
        "attempts": [DiagnosticAttemptOut.model_validate(a).model_dump() for a in attempts],
        "messages": [MessageOut.model_validate(m).model_dump() for m in messages],
    }
