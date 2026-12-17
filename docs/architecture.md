# FixMate AI — System Architecture

## 1. Overview
**FixMate AI** is a personalized laptop troubleshooting agent for **Windows 11** and **Ubuntu on WSL** that diagnoses hardware/software issues, runs safe allowlisted diagnostics, asks user approval before system-changing operations, verifies outcomes, and persists troubleshooting experiences in per-user isolated **Hindsight** memory banks.

## 2. Core Components

1. **Frontend (`D:\FixMate-AI\frontend`)**
   - React 18 + Vite + Tailwind CSS v4 + Axios + React Router v7.
   - Dark navy/charcoal SaaS aesthetic with cyan/blue accents.
   - Communicates exclusively with the FastAPI backend (`/api/*`) using Bearer JWT authentication.
   - Never holds Groq or Hindsight API keys.

2. **Backend (`D:\FixMate-AI\backend`)**
   - Python 3.13 + FastAPI + Uvicorn + Pydantic v2 + SQLAlchemy 2.
   - Modules:
     - `core/`: configuration (`.env`), password hashing (`bcrypt`), JWT auth, security utilities.
     - `models/` & `schemas/`: SQLite ORM models & Pydantic request/response contracts.
     - `memory/`: Genuine Hindsight SDK (`hindsight-client==1.3.2`) async service (`acreate_bank`, `aretain`, `arecall`, `areflect`, `alist_memories`, `adelete_bank`).
     - `services/`: Groq LLM diagnosis orchestration (`groq==1.7.0`) with structured outputs, tool calling, and rate-limit/error resilience.
     - `diagnostics/`: OS detection (Windows 11 vs. Ubuntu/WSL), hardware telemetry (`psutil`), and allowlisted read-only subprocess execution with strict sanitization and timeouts.
     - `routes/`: REST endpoints for auth, device, chat, diagnosis, diagnostics, solutions, incidents, and memory.

3. **Persistent Memory (`Hindsight`)**
   - Isolated memory bank per registered user (`fixmate-user-<id>`), stored in `users.hindsight_bank_id`.
   - Separate from SQLite application data.
   - Supports Hindsight Cloud (`https://api.hindsight.vectorize.io`) or local embedded Hindsight (`hindsight-embed` on `http://localhost:8888`).

4. **Database (`SQLite`)**
   - Stores operational records only: `users`, `devices`, `incidents`, `diagnostic_attempts`, `conversations`, `messages`.

## 3. Band AI Desktop Development Coordination
Four agent roles coordinated in a Band Room using `@mention` routing:
- **@architect**: System architecture, folder layout, DB schema, API contracts.
- **@frontend**: React UI, Dashboard, Chat, History, Memory Insights, Device Profile, Settings.
- **@backend**: FastAPI routes, SQLite/SQLAlchemy, Groq LLM engine, Hindsight memory service, Windows/WSL diagnostics.
- **@tester-security**: Unit/integration tests, allowlist validation, command blocking, cross-user memory isolation tests.
