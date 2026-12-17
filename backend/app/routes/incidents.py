from collections import Counter
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user
from app.database import get_db
from app.models.models import Conversation, DiagnosticAttempt, Incident, Message, User
from app.schemas.schemas import DiagnosticAttemptOut, IncidentDetailOut, IncidentOut, MessageOut

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])


@router.get("")
def list_incidents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incidents = (
        db.query(Incident)
        .filter(Incident.user_id == current_user.id)
        .order_by(Incident.created_at.desc())
        .all()
    )

    total = len(incidents)
    resolved = sum(1 for i in incidents if i.status == "resolved")
    pending = total - resolved
    categories = Counter(i.category or "general" for i in incidents)

    return {
        "stats": {
            "total_incidents": total,
            "resolved_incidents": resolved,
            "pending_incidents": pending,
            "frequent_categories": [
                {"category": cat, "count": count} for cat, count in categories.most_common(6)
            ],
        },
        "incidents": [IncidentOut.model_validate(i).model_dump() for i in incidents],
    }


@router.get("/{incident_id}", response_model=IncidentDetailOut)
def get_incident_detail(
    incident_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = (
        db.query(Incident)
        .filter(Incident.id == incident_id, Incident.user_id == current_user.id)
        .first()
    )
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    attempts = (
        db.query(DiagnosticAttempt)
        .filter(DiagnosticAttempt.incident_id == incident.id)
        .order_by(DiagnosticAttempt.created_at.asc())
        .all()
    )
    conv = (
        db.query(Conversation)
        .filter(Conversation.incident_id == incident.id, Conversation.user_id == current_user.id)
        .first()
    )
    messages = (
        db.query(Message)
        .filter(Message.conversation_id == conv.id)
        .order_by(Message.created_at.asc())
        .all()
        if conv
        else []
    )

    return IncidentDetailOut(
        incident=IncidentOut.model_validate(incident),
        attempts=[DiagnosticAttemptOut.model_validate(a) for a in attempts],
        messages=[MessageOut.model_validate(m) for m in messages],
        session_id=conv.session_id if conv else None,
    )
