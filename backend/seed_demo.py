r"""Seed starter laptop troubleshooting experiences into SQLite and genuine Hindsight memory.

Usage:
    .\.venv\Scripts\python.exe seed_demo.py
"""
import asyncio
from app.database import Base, SessionLocal, engine
from app.memory.hindsight_service import hindsight_service
from app.models.models import Device, DiagnosticAttempt, Incident, User
from app.routes.memory import STARTER_EXPERIENCES
from app.diagnostics.engine import detect_environment
from datetime import datetime, timezone


async def seed_all_users():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        users = db.query(User).all()
        if not users:
            print("No users registered yet in fixmate.db. Register a user first.")
            return

        for user in users:
            print(f"Seeding starter experiences for user '{user.username}' (bank={user.hindsight_bank_id})...")
            await hindsight_service.ensure_user_bank(user.hindsight_bank_id, user.username)

            device = db.query(Device).filter(Device.user_id == user.id).first()
            if not device:
                det = detect_environment()
                device = Device(
                    user_id=user.id,
                    device_name=det["device_name"],
                    operating_system=det["operating_system"],
                    os_version=det["os_version"],
                    environment=det["environment"],
                )
                db.add(device)
                db.commit()
                db.refresh(device)

            existing_titles = {
                row[0] for row in db.query(Incident.title).filter(Incident.user_id == user.id).all()
            }

            created = 0
            for item in STARTER_EXPERIENCES:
                if item["title"] not in existing_titles:
                    inc = Incident(
                        user_id=user.id,
                        device_id=device.id,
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
                    created += 1

                memory_text = (
                    f"VERIFIED TROUBLESHOOTING EXPERIENCE [{item['environment']}]: {item['title']}\n"
                    f"Category: {item['category']}\n"
                    f"Symptom: {item['description']}\n"
                    f"Error: {item['error_message']}\n"
                    f"Root Cause: {item['root_cause']}\n"
                    f"FAILED SOLUTION (DO NOT REPEAT): {item['failed_attempt']}\n"
                    f"VERIFIED WORKING SOLUTION: {item['solution_summary']}"
                )
                res = await hindsight_service.retain_memory(
                    bank_id=user.hindsight_bank_id,
                    content=memory_text,
                    context=f"starter_seed_{item['category']}",
                    metadata={
                        "environment": item["environment"],
                        "category": item["category"],
                        "outcome": "success",
                        "seeded": "true",
                    },
                    tags=[f"env:{item['environment']}", f"cat:{item['category']}", "outcome:success", "starter"],
                    document_id=f"starter-{item['category']}-{user.id}",
                )
                if res.get("status") != "ok":
                    await asyncio.sleep(10)
                    res = await hindsight_service.retain_memory(
                        bank_id=user.hindsight_bank_id,
                        content=memory_text,
                        context=f"starter_seed_{item['category']}",
                        metadata={
                            "environment": item["environment"],
                            "category": item["category"],
                            "outcome": "success",
                            "seeded": "true",
                        },
                        tags=[f"env:{item['environment']}", f"cat:{item['category']}", "outcome:success", "starter"],
                        document_id=f"starter-{item['category']}-{user.id}",
                    )
                print(f"  - {item['title']} -> Hindsight retain: {res.get('status')} ({res.get('detail')})")
                await asyncio.sleep(6)

            db.commit()
            print(f"Done for {user.username}: {created} new SQLite incident(s) added.")
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(seed_all_users())
