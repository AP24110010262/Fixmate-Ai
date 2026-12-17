from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user
from app.core.security import sanitize_output
from app.database import get_db
from app.diagnostics.engine import get_full_system_info, run_allowlisted_diagnostic
from app.models.models import DiagnosticAttempt, Incident, User
from app.schemas.schemas import DiagnosticRunRequest

router = APIRouter(prefix="/api/diagnostics", tags=["Diagnostics"])


@router.get("/system-info")
def system_info(current_user: User = Depends(get_current_user)):
    info = get_full_system_info()
    return {"user_id": current_user.id, **info}


@router.post("/run")
def run_diagnostic(
    payload: DiagnosticRunRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = run_allowlisted_diagnostic(
        action_id=payload.action_id,
        environment=payload.environment,
        target_arg=payload.target_arg,
    )
    if not result["success"] and "not an allowlisted" in result["summary"] or "not in the" in result["summary"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=result["summary"],
        )

    if payload.incident_id is not None:
        incident = db.query(Incident).filter(
            Incident.id == payload.incident_id,
            Incident.user_id == current_user.id,
        ).first()
        if not incident:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")
        attempt = DiagnosticAttempt(
            incident_id=incident.id,
            diagnostic_action=payload.action_id,
            command_description=f"Manual allowlisted diagnostic ({result['environment']})",
            output_summary=sanitize_output(result.get("summary", ""), max_chars=2500),
            attempt_status="attempted" if result["success"] else "failed",
        )
        db.add(attempt)
        db.commit()

    return result
