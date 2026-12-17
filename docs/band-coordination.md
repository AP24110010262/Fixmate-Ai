# Band AI Desktop — Development Coordination Guide & Honest Status

## Installation Status
- **Band AI Desktop (`v0.6.3`)** was downloaded from `https://downloads.band.ai/desktop/latest/windows/Band-windows-x64-setup.exe` and installed cleanly (`ExitCode=0`).
- Installed location: `C:\Users\gsaiv\AppData\Local\Band\band-desktop.exe` (along with `band.exe`, `jam.exe`, `jamd.exe`).
- **Important Honesty Note:** Signing in to `app.band.ai` and connecting live local coding agent sessions inside a Band Room requires interactive user authentication in the desktop app, so no Band Room chat transcripts were fabricated.

## 4-Agent Room Coordination Plan (`@mention` Routing)
Once signed in to Band Desktop, create a room named `fixmate-ai-hackathon` and assign the four roles:

1. **`@architect`** — Owns `docs/architecture.md`, `docs/api-documentation.md`, SQLite schema, and API contracts.
2. **`@frontend`** — Owns `frontend/src/` (12 React + Tailwind pages, Sidebar, Command Approval Modal, Verification Modal).
3. **`@backend`** — Owns `backend/app/` (FastAPI routes, SQLAlchemy models, `hindsight_service.py`, `groq_service.py`, `diagnostics/`).
4. **`@tester-security`** — Owns `backend/tests/test_fixmate_backend.py` (16 scenario checks, allowlist validation, destructive command blocking, secret redaction, cross-user memory isolation).

## Capturing Hackathon Evidence
1. Launch Band Desktop: `Start-Process "$env:LOCALAPPDATA\Band\band-desktop.exe"`
2. Sign in to your Band account and connect your workspace `D:\FixMate-AI`.
3. Create the room, assign `@architect`, `@frontend`, `@backend`, and `@tester-security`, and capture screenshots of task handoffs and reviews for your submission.
