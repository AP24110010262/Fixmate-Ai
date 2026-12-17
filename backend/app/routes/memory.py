from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.deps import get_current_user
from app.database import get_db
from app.memory.hindsight_service import hindsight_service
from app.models.models import Device, DiagnosticAttempt, Incident, User
from app.schemas.schemas import MemoryRecallRequest, MemoryReflectRequest, MemoryRetainRequest

router = APIRouter(prefix="/api/memory", tags=["Hindsight Memory"])

STARTER_EXPERIENCES = [
    {
        "title": "Antigravity IDE fails to open / stuck on blank window (Windows 11)",
        "category": "startup_failure",
        "environment": "windows_11",
        "description": "Antigravity desktop app launches into a frozen white/blank screen or exits immediately on Windows 11 after an update.",
        "error_message": "GPU process isn't usable / stale lock or corrupted GPUCache in AppData\\Local\\Programs\\antigravity",
        "root_cause": "Corrupted Electron/Chromium GPUCache and stale user-data lock file after app crash",
        "solution_summary": "Killed lingering antigravity.exe processes, cleared GPUCache under AppData\\Roaming\\Antigravity, and launched with --disable-gpu once.",
        "failed_attempt": "Reinstalling over the existing directory without clearing GPUCache failed because the broken cache remained.",
        "status": "resolved",
        "worked": True,
    },
    {
        "title": "Ubuntu WSL app fails to start due to missing libssl.so.1.1",
        "category": "dependency_config",
        "environment": "wsl_ubuntu",
        "description": "CLI tool/service inside Ubuntu WSL fails immediately on startup with shared library error.",
        "error_message": "error while loading shared libraries: libssl.so.1.1: cannot open shared object file: No such file or directory",
        "root_cause": "Ubuntu 22.04/24.04 ships OpenSSL 3 (libssl.so.3), while legacy binary depends on OpenSSL 1.1.",
        "solution_summary": "Installed OpenSSL 1.1 compatibility package or rebuilt the tool against system libssl3 via apt-get update && apt-get install -y libssl-dev.",
        "failed_attempt": "Running sudo apt-get install libssl1.1 directly on Ubuntu 24.04 failed because libssl1.1 is removed from default jammy/noble repos.",
        "status": "resolved",
        "worked": True,
    },
    {
        "title": "npm install fails with EPERM operation not permitted on Windows 11",
        "category": "installation_failure",
        "environment": "windows_11",
        "description": "Running npm install in VS Code terminal throws EPERM mkdir/unlink error inside node_modules.",
        "error_message": "npm error code EPERM / EPERM: operation not permitted, mkdir 'node_modules\\.vite'",
        "root_cause": "Windows Defender real-time scan or an open Vite/Node dev server locked files inside node_modules.",
        "solution_summary": "Stopped running node/vite processes, ran npm cache clean --force, and retried npm install.",
        "failed_attempt": "Deleting package-lock.json alone did not fix the lock error while Vite was still running.",
        "status": "resolved",
        "worked": True,
    },
    {
        "title": "Laptop heating up quickly and fan spinning loudly during builds",
        "category": "hardware_thermal",
        "environment": "windows_11",
        "description": "Laptop chassis gets hot and CPU throttles while running local AI services and Vite/Python builds.",
        "error_message": "High sustained CPU (>85%) and RAM (>90%) utilization causing thermal throttling.",
        "root_cause": "Background heavy processes plus Windows Balanced/High Performance power plan keeping boost clocks pinned on battery/plugged-in.",
        "solution_summary": "Identified top memory/CPU consumers via psutil diagnostics, closed unused background Electron tabs, and switched power mode to Best Power Efficiency.",
        "failed_attempt": "Restarting once without closing background startup apps only cooled the laptop temporarily.",
        "status": "resolved",
        "worked": True,
    },
]


@router.get("/summary")
async def memory_summary(current_user: User = Depends(get_current_user)):
    """Return genuine Hindsight memory bank state for the authenticated user only."""
    bank_id = current_user.hindsight_bank_id
    health = await hindsight_service.health_status()
    listed = await hindsight_service.list_memories(bank_id=bank_id, limit=50)
    reflect_res = await hindsight_service.reflect_memories(
        bank_id=bank_id,
        query=(
            "Summarize this user's recurring laptop problems, frequently occurring errors, "
            "previously successful verified solutions, and previously failed troubleshooting attempts."
        ),
        budget="low",
        include_facts=True,
    )

    return {
        "bank_id": bank_id,
        "hindsight_health": health,
        "memories": listed,
        "reflection": reflect_res,
    }


@router.post("/retain")
async def memory_retain(
    payload: MemoryRetainRequest,
    current_user: User = Depends(get_current_user),
):
    return await hindsight_service.retain_memory(
        bank_id=current_user.hindsight_bank_id,
        content=payload.content,
        context=payload.context or "manual_retain",
        metadata=payload.metadata,
        tags=payload.tags or None,
    )


@router.post("/recall")
async def memory_recall(
    payload: MemoryRecallRequest,
    current_user: User = Depends(get_current_user),
):
    return await hindsight_service.recall_memories(
        bank_id=current_user.hindsight_bank_id,
        query=payload.query,
        budget=payload.budget,
        max_tokens=payload.max_tokens,
        tags=payload.tags,
    )


@router.post("/reflect")
async def memory_reflect(
    payload: MemoryReflectRequest,
    current_user: User = Depends(get_current_user),
):
    return await hindsight_service.reflect_memories(
        bank_id=current_user.hindsight_bank_id,
        query=payload.query,
        budget=payload.budget,
        context=payload.context,
        include_facts=payload.include_facts,
    )


@router.post("/seed-starter")
async def seed_starter_memories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Initialize starter troubleshooting incidents in SQLite and genuinely RETAIN them into Hindsight."""
    device = db.query(Device).filter(Device.user_id == current_user.id).first()
    existing_titles = {
        row[0] for row in db.query(Incident.title).filter(Incident.user_id == current_user.id).all()
    }

    retained_results = []
    created_count = 0

    for item in STARTER_EXPERIENCES:
        if item["title"] not in existing_titles:
            inc = Incident(
                user_id=current_user.id,
                device_id=device.id if device else None,
                title=item["title"],
                description=item["description"],
                category=item["category"],
                error_message=item["error_message"],
                root_cause=item["root_cause"],
                root_cause_confidence=0.9,
                status=item["status"],
                resolved_at=datetime.now(timezone.utc),
            )
            db.add(inc)
            db.flush()
            db.add(
                DiagnosticAttempt(
                    incident_id=inc.id,
                    diagnostic_action=item["failed_attempt"][:250],
                    command_description="Previously failed attempt",
                    output_summary=item["failed_attempt"],
                    attempt_status="failed",
                )
            )
            db.add(
                DiagnosticAttempt(
                    incident_id=inc.id,
                    diagnostic_action=item["solution_summary"][:250],
                    command_description="Verified working solution",
                    output_summary=item["solution_summary"],
                    attempt_status="user_confirmed_success",
                )
            )
            created_count += 1

        memory_text = (
            f"VERIFIED TROUBLESHOOTING EXPERIENCE [{item['environment']}]: {item['title']}\n"
            f"Category: {item['category']}\n"
            f"Symptom: {item['description']}\n"
            f"Error: {item['error_message']}\n"
            f"Root Cause: {item['root_cause']}\n"
            f"FAILED SOLUTION (DO NOT REPEAT): {item['failed_attempt']}\n"
            f"VERIFIED WORKING SOLUTION: {item['solution_summary']}"
        )
        ret = await hindsight_service.retain_memory(
            bank_id=current_user.hindsight_bank_id,
            content=memory_text,
            context=f"starter_seed_{item['category']}",
            metadata={
                "environment": item["environment"],
                "category": item["category"],
                "outcome": "success",
                "seeded": "true",
            },
            tags=[f"env:{item['environment']}", f"cat:{item['category']}", "outcome:success", "starter"],
            document_id=f"starter-{item['category']}-{current_user.id}",
        )
        retained_results.append({"title": item["title"], "retain": ret})

    db.commit()
    return {
        "status": "ok",
        "bank_id": current_user.hindsight_bank_id,
        "incidents_created": created_count,
        "hindsight_retained": retained_results,
    }
