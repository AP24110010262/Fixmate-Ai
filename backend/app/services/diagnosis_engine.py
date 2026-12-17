from datetime import datetime, timezone
import json
from typing import Any, Optional
import uuid
from sqlalchemy.orm import Session
from app.core.security import sanitize_output
from app.diagnostics.engine import (
    check_proposed_command,
    detect_environment,
    run_allowlisted_diagnostic,
)
from app.memory.hindsight_service import hindsight_service
from app.models.models import (
    Conversation,
    Device,
    DiagnosticAttempt,
    Incident,
    Message,
    User,
)
from app.services.groq_service import groq_service


def _get_or_detect_device(db: Session, user: User, preferred_env: Optional[str] = None) -> Device:
    device = db.query(Device).filter(Device.user_id == user.id).order_by(Device.last_detected.desc()).first()
    if device and (not preferred_env or device.environment == preferred_env):
        return device

    detected = detect_environment(preferred_environment=preferred_env)
    if device:
        device.device_name = detected["device_name"]
        device.operating_system = detected["operating_system"]
        device.os_version = detected["os_version"]
        device.environment = detected["environment"]
        device.last_detected = datetime.now(timezone.utc)
    else:
        device = Device(
            user_id=user.id,
            device_name=detected["device_name"],
            operating_system=detected["operating_system"],
            os_version=detected["os_version"],
            environment=detected["environment"],
        )
        db.add(device)
    db.commit()
    db.refresh(device)
    return device


async def orchestrate_diagnosis_turn(
    db: Session,
    user: User,
    user_message: str,
    incident: Optional[Incident] = None,
    title: Optional[str] = None,
    error_message: Optional[str] = None,
    terminal_output: Optional[str] = None,
    preferred_env: Optional[str] = None,
    run_auto_readonly: bool = True,
) -> dict[str, Any]:
    """Run one complete FixMate AI diagnosis turn:
    1. Detect/load user's Device profile
    2. Recall relevant experiences from the user's isolated Hindsight bank
    3. Optionally execute safe allowlisted read-only system check
    4. Call Groq LLM with structured output & tool calling
    5. Validate proposed commands for destructive patterns
    6. Persist incident, messages, diagnostic attempts in SQLite & retain context in Hindsight
    """
    clean_message = sanitize_output(user_message, max_chars=8000)
    clean_error = sanitize_output(error_message or "", max_chars=8000) or None
    clean_terminal = sanitize_output(terminal_output or "", max_chars=12000) or None

    device = _get_or_detect_device(db, user, preferred_env=preferred_env)
    active_env = preferred_env or device.environment or "windows_11"

    # Create incident + conversation if starting fresh
    if incident is None:
        incident = Incident(
            user_id=user.id,
            device_id=device.id,
            title=(title or clean_message[:90]).strip(),
            description=clean_message,
            category="general",
            error_message=clean_error,
            status="diagnosing",
        )
        db.add(incident)
        db.commit()
        db.refresh(incident)

    conversation = db.query(Conversation).filter(Conversation.incident_id == incident.id, Conversation.user_id == user.id).first()
    if conversation is None:
        conversation = Conversation(
            user_id=user.id,
            incident_id=incident.id,
            session_id=str(uuid.uuid4()),
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

    # Save user message
    combined_user_text = clean_message
    if clean_error:
        combined_user_text += f"\n\n[Error Message]\n{clean_error}"
    if clean_terminal:
        combined_user_text += f"\n\n[Terminal Output]\n{clean_terminal}"

    db.add(Message(conversation_id=conversation.id, sender="user", content=combined_user_text))
    db.commit()

    # Step 1: Hindsight RECALL (strictly isolated to user.hindsight_bank_id)
    recall_query = f"{incident.title} {clean_message} {clean_error or ''}".strip()[:600]
    recall_res = await hindsight_service.recall_memories(
        bank_id=user.hindsight_bank_id,
        query=recall_query,
        budget="mid",
        max_tokens=2048,
    )
    recalled_items = (recall_res.get("data") or {}).get("results", [])

    # Step 2: Safe read-only diagnostic baseline
    diagnostic_evidence: list[dict[str, Any]] = []
    if run_auto_readonly:
        baseline_action = "wsl_version_info" if active_env == "wsl_ubuntu" else "win_system_info"
        diag = run_allowlisted_diagnostic(baseline_action, environment=active_env)
        diagnostic_evidence.append(diag)
        db.add(
            DiagnosticAttempt(
                incident_id=incident.id,
                diagnostic_action=baseline_action,
                command_description=f"Auto read-only check ({active_env})",
                output_summary=sanitize_output(diag.get("summary", ""), max_chars=2000),
                attempt_status="attempted" if diag.get("success") else "failed",
            )
        )
        db.commit()

    if clean_terminal:
        diagnostic_evidence.append({"source": "user_pasted_terminal", "output": clean_terminal[:3000]})

    # Step 3: Tool callback for Groq (safe read-only tools + isolated recall only)
    async def _tool_executor(fn_name: str, fn_args: dict[str, Any]) -> Any:
        if fn_name == "recall_user_history":
            sub_recall = await hindsight_service.recall_memories(
                bank_id=user.hindsight_bank_id,
                query=str(fn_args.get("query", recall_query))[:500],
                budget="mid",
                max_tokens=1500,
            )
            return sub_recall.get("data") or {}
        if fn_name == "inspect_readonly_diagnostics":
            act_id = str(fn_args.get("action_id", ""))
            d_res = run_allowlisted_diagnostic(act_id, environment=active_env)
            diagnostic_evidence.append(d_res)
            db.add(
                DiagnosticAttempt(
                    incident_id=incident.id,
                    diagnostic_action=act_id,
                    command_description=f"AI-requested read-only diagnostic ({act_id})",
                    output_summary=sanitize_output(d_res.get("summary", ""), max_chars=2000),
                    attempt_status="attempted" if d_res.get("success") else "failed",
                )
            )
            db.commit()
            return d_res
        return {"error": f"Unknown tool {fn_name}"}

    history_rows = db.query(Message).filter(Message.conversation_id == conversation.id).order_by(Message.created_at.asc()).all()
    history_payload = [{"sender": m.sender, "content": m.content} for m in history_rows[:-1]]

    device_context = {
        "device_name": device.device_name,
        "operating_system": device.operating_system,
        "os_version": device.os_version,
        "environment": active_env,
    }

    # Step 4: Call Groq LLM
    groq_res = await groq_service.generate_diagnosis(
        user_prompt=combined_user_text,
        conversation_history=history_payload,
        recalled_memories=recalled_items,
        device_context=device_context,
        diagnostic_evidence=diagnostic_evidence,
        tool_executor=_tool_executor,
    )

    proposed_commands: list[dict[str, Any]] = []
    diagnosis_payload = groq_res.get("diagnosis")

    if groq_res["status"] == "ok" and diagnosis_payload:
        incident.category = diagnosis_payload.get("category", incident.category)
        if diagnosis_payload.get("title") and len(incident.title) < 8:
            incident.title = diagnosis_payload["title"][:255]
        incident.root_cause = diagnosis_payload.get("possible_root_cause")
        incident.root_cause_confidence = diagnosis_payload.get("confidence")
        if diagnosis_payload.get("awaiting_verification"):
            incident.status = "awaiting_verification"

        # Validate every proposed command with safety blocker
        for cmd_obj in diagnosis_payload.get("proposed_commands", []):
            safety = check_proposed_command(cmd_obj.get("command", ""))
            cmd_entry = {
                **cmd_obj,
                "is_destructive_blocked": safety["blocked"],
                "safety_reason": safety["reason"],
            }
            proposed_commands.append(cmd_entry)
            if not safety["blocked"]:
                db.add(
                    DiagnosticAttempt(
                        incident_id=incident.id,
                        diagnostic_action=cmd_obj.get("command", "")[:250],
                        command_description=cmd_obj.get("what_it_does", "Proposed troubleshooting step"),
                        output_summary=f"Why: {cmd_obj.get('why_recommended', '')} | Risks: {cmd_obj.get('possible_risks', '')}",
                        attempt_status="suggested",
                    )
                )

        assistant_text = diagnosis_payload.get("assistant_reply", "")
        if diagnosis_payload.get("follow_up_questions"):
            qs = "\n".join(f"- {q}" for q in diagnosis_payload["follow_up_questions"])
            assistant_text += f"\n\n**Follow-up Questions:**\n{qs}"
    else:
        # Honest fallback notice when Groq is unconfigured or unavailable (never fake AI text)
        assistant_text = (
            f"AI diagnosis could not be completed because Groq returned status `{groq_res['status']}`: "
            f"{groq_res.get('detail')}\n\n"
            f"Collected diagnostic evidence and Hindsight recall status are still shown alongside this incident."
        )

    db.add(Message(conversation_id=conversation.id, sender="assistant", content=assistant_text))
    db.commit()
    db.refresh(incident)

    # Step 5: Retain incident snapshot in Hindsight
    retain_summary = (
        f"Incident #{incident.id}: {incident.title}\n"
        f"Environment: {device.operating_system} ({device.os_version}) [{active_env}]\n"
        f"Problem: {clean_message}\n"
        f"Error: {clean_error or 'None'}\n"
        f"Possible root cause: {incident.root_cause or 'Investigating'} (confidence={incident.root_cause_confidence})"
    )
    retain_res = await hindsight_service.retain_memory(
        bank_id=user.hindsight_bank_id,
        content=retain_summary,
        context=f"incident_{incident.id}_diagnosis",
        metadata={
            "incident_id": str(incident.id),
            "environment": active_env,
            "os_version": device.os_version,
            "category": incident.category,
            "status": incident.status,
        },
        tags=[f"incident:{incident.id}", f"env:{active_env}", f"cat:{incident.category}"],
        document_id=f"incident-{incident.id}-latest",
    )

    attempts = db.query(DiagnosticAttempt).filter(DiagnosticAttempt.incident_id == incident.id).order_by(DiagnosticAttempt.created_at.asc()).all()
    messages = db.query(Message).filter(Message.conversation_id == conversation.id).order_by(Message.created_at.asc()).all()

    return {
        "incident": incident,
        "session_id": conversation.session_id,
        "ai_status": groq_res["status"],
        "ai_model": groq_res["model"],
        "ai_detail": groq_res["detail"],
        "structured_diagnosis": diagnosis_payload,
        "proposed_commands": proposed_commands,
        "diagnostic_evidence": diagnostic_evidence,
        "hindsight_activity": {
            "bank_id": user.hindsight_bank_id,
            "recall": recall_res,
            "retain": retain_res,
        },
        "attempts": attempts,
        "messages": messages,
    }
