from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.deps import get_current_user
from app.core.security import sanitize_output
from app.database import get_db
from app.diagnostics.engine import check_proposed_command, run_allowlisted_diagnostic
from app.memory.hindsight_service import hindsight_service
from app.models.models import DiagnosticAttempt, Incident, User
from app.schemas.schemas import (
    DiagnosticAttemptOut,
    SolutionApproveRequest,
    SolutionRejectRequest,
    SolutionVerifyRequest,
)

router = APIRouter(prefix="/api/solutions", tags=["Solutions"])


@router.post("/approve")
async def approve_solution(
    payload: SolutionApproveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(
        Incident.id == payload.incident_id,
        Incident.user_id == current_user.id,
    ).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    safety = check_proposed_command(payload.command)
    if safety["blocked"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Blocked destructive command: {safety['reason']}",
        )

    attempt = None
    if payload.attempt_id is not None:
        attempt = db.query(DiagnosticAttempt).filter(
            DiagnosticAttempt.id == payload.attempt_id,
            DiagnosticAttempt.incident_id == incident.id,
        ).first()

    if attempt is None:
        attempt = DiagnosticAttempt(
            incident_id=incident.id,
            diagnostic_action=payload.command[:255],
            command_description=payload.command_description,
            attempt_status="approved",
        )
        db.add(attempt)
    else:
        attempt.attempt_status = "approved"

    execution_result = None
    if payload.execute_if_allowlisted:
        diag = run_allowlisted_diagnostic(payload.command, environment=payload.environment)
        if diag.get("success"):
            attempt.attempt_status = "attempted"
            attempt.output_summary = sanitize_output(diag.get("summary", ""), max_chars=2500)
            execution_result = diag
        else:
            execution_result = {
                "executed": False,
                "reason": "System-changing commands are never executed automatically without allowlist match. Copy and run safely in your terminal, then verify below.",
            }
    else:
        execution_result = {
            "executed": False,
            "reason": "Approved for manual user execution. Run the command in your terminal and report whether it worked.",
        }

    incident.status = "awaiting_verification"
    db.commit()
    db.refresh(attempt)

    return {
        "status": "approved",
        "attempt": DiagnosticAttemptOut.model_validate(attempt).model_dump(),
        "execution": execution_result,
    }


@router.post("/reject")
async def reject_solution(
    payload: SolutionRejectRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(
        Incident.id == payload.incident_id,
        Incident.user_id == current_user.id,
    ).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    attempt = None
    if payload.attempt_id is not None:
        attempt = db.query(DiagnosticAttempt).filter(
            DiagnosticAttempt.id == payload.attempt_id,
            DiagnosticAttempt.incident_id == incident.id,
        ).first()

    if attempt is None:
        attempt = DiagnosticAttempt(
            incident_id=incident.id,
            diagnostic_action=payload.command[:255],
            command_description="User rejected proposed command",
            output_summary=sanitize_output(payload.reason or "Rejected by user.", max_chars=1000),
            attempt_status="rejected",
        )
        db.add(attempt)
    else:
        attempt.attempt_status = "rejected"
        attempt.output_summary = sanitize_output(payload.reason or "Rejected by user.", max_chars=1000)

    db.commit()
    db.refresh(attempt)

    retain_res = await hindsight_service.retain_memory(
        bank_id=current_user.hindsight_bank_id,
        content=(
            f"USER REJECTED SOLUTION for Incident #{incident.id} ({incident.title}): "
            f"Command '{payload.command}' was rejected. Reason: {payload.reason}"
        ),
        context=f"incident_{incident.id}_rejected",
        metadata={"incident_id": str(incident.id), "outcome": "rejected"},
        tags=[f"incident:{incident.id}", "outcome:rejected"],
    )

    return {
        "status": "rejected",
        "attempt": DiagnosticAttemptOut.model_validate(attempt).model_dump(),
        "hindsight_retain": retain_res,
    }


@router.post("/verify")
async def verify_solution(
    payload: SolutionVerifyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.query(Incident).filter(
        Incident.id == payload.incident_id,
        Incident.user_id == current_user.id,
    ).first()
    if not incident:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Incident not found.")

    if payload.worked:
        final_attempt_status = (
            payload.verification_level
            if payload.verification_level in ("user_confirmed_success", "independently_verified", "unverified_success")
            else "user_confirmed_success"
        )
    else:
        final_attempt_status = "failed"

    attempt = None
    if payload.attempt_id is not None:
        attempt = db.query(DiagnosticAttempt).filter(
            DiagnosticAttempt.id == payload.attempt_id,
            DiagnosticAttempt.incident_id == incident.id,
        ).first()

    evidence_text = sanitize_output(
        f"Summary: {payload.solution_summary}\n"
        f"App opens now: {payload.app_opens_now} | Original error still appearing: {payload.original_error_still_appearing} | "
        f"System normal: {payload.system_behaving_normally}\n"
        f"Evidence: {payload.verification_evidence or 'User confirmation provided.'}",
        max_chars=2500,
    )

    if attempt is None:
        attempt = DiagnosticAttempt(
            incident_id=incident.id,
            diagnostic_action=payload.solution_summary[:250],
            command_description="Solution verification record",
            output_summary=evidence_text,
            attempt_status=final_attempt_status,
        )
        db.add(attempt)
    else:
        attempt.attempt_status = final_attempt_status
        attempt.output_summary = evidence_text

    # Only mark resolved when verified by user confirmation or independent evidence
    if payload.worked and final_attempt_status in ("user_confirmed_success", "independently_verified"):
        incident.status = "resolved"
        incident.resolved_at = datetime.now(timezone.utc)
        if not incident.root_cause:
            incident.root_cause = payload.solution_summary[:500]
        incident.root_cause_confidence = max(incident.root_cause_confidence or 0.75, 0.85)
    elif payload.worked and final_attempt_status == "unverified_success":
        incident.status = "awaiting_verification"
    else:
        incident.status = "diagnosing"
        incident.resolved_at = None

    db.commit()
    db.refresh(incident)
    db.refresh(attempt)

    outcome_label = "VERIFIED SUCCESSFUL SOLUTION" if payload.worked else "FAILED SOLUTION (DO NOT REPEAT WITHOUT NEW EVIDENCE)"
    device_env = incident.device.environment if incident.device else "unknown"
    device_os = f"{incident.device.operating_system} {incident.device.os_version}" if incident.device else "unknown"

    memory_text = (
        f"{outcome_label} for Incident #{incident.id}: {incident.title}\n"
        f"Category: {incident.category} | Device: {device_os} [{device_env}]\n"
        f"Original problem: {incident.description}\n"
        f"Error: {incident.error_message or 'N/A'}\n"
        f"Attempted solution: {payload.solution_summary}\n"
        f"Verification status: {final_attempt_status}\n"
        f"Evidence: {evidence_text}"
    )

    retain_res = await hindsight_service.retain_memory(
        bank_id=current_user.hindsight_bank_id,
        content=memory_text,
        context=f"incident_{incident.id}_verification_{final_attempt_status}",
        metadata={
            "incident_id": str(incident.id),
            "outcome": "success" if payload.worked else "failed",
            "verification_level": final_attempt_status,
            "environment": device_env,
            "category": incident.category,
        },
        tags=[
            f"incident:{incident.id}",
            "outcome:success" if payload.worked else "outcome:failed",
            f"env:{device_env}",
            f"cat:{incident.category}",
        ],
        document_id=f"incident-{incident.id}-outcome-{attempt.id}",
    )

    return {
        "incident_status": incident.status,
        "verification_level": final_attempt_status,
        "attempt": DiagnosticAttemptOut.model_validate(attempt).model_dump(),
        "hindsight_retain": retain_res,
    }
