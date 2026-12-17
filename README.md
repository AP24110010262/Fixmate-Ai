# FixMate AI — Personalized Laptop Troubleshooting Agent

Built for **Microsoft Hack With Hyderabad 4.0**, **FixMate AI** is a full-stack, AI-powered laptop troubleshooting agent for **Windows 11** and **Ubuntu on WSL** that diagnoses hardware/software issues, runs safe allowlisted diagnostics, enforces explicit command approval, verifies outcomes, and persists user-isolated troubleshooting intelligence in **Hindsight**.

---

## Mandatory Technology Stack (Priority Order)

1. **Hindsight (`hindsight-client==1.3.2` / `hindsight-embed==1.3.2`)** — Genuine persistent AI memory (`Retain`, `Recall`, `Reflect`) with strict per-user isolated memory banks (`fixmate-user-<id>`).
2. **Band AI Desktop (`v0.6.3`)** — Multi-agent development coordination (`@architect`, `@frontend`, `@backend`, `@tester-security`).
3. **Groq API (`groq==1.7.0`)** — Fast structured LLM diagnosis (`llama-3.3-70b-versatile` / configurable via `GROQ_MODEL`) with tool calling and evidence-vs-assumption separation.

---

## Architecture Diagram

```mermaid
flowchart LR
  UI["React + Vite + Tailwind UI (:5173)"] -->|Bearer JWT / JSON| API["FastAPI Backend (:8000)"]
  API --> AUTH["JWT + bcrypt Auth"]
  API --> DB["SQLite + SQLAlchemy (Operational Tables)"]
  API --> DIAG["Safe Diagnostics Engine (Windows 11 / WSL Ubuntu / psutil)"]
  API --> GROQ["Groq LLM Engine (Structured Outputs + Tool Calling)"]
  API --> HS["Hindsight SDK (Per-User Isolated Bank: Retain / Recall / Reflect)"]
```

---

## Quick Start (Windows PowerShell)

1. **Configure Backend Environment (`D:\FixMate-AI\backend\.env`):**
   ```powershell
   Copy-Item "D:\FixMate-AI\backend\.env.example" "D:\FixMate-AI\backend\.env"
   notepad "D:\FixMate-AI\backend\.env"
   ```
   Set `GROQ_API_KEY` (and either run local `hindsight-embed` on `http://localhost:8888` or configure Hindsight Cloud `HINDSIGHT_BASE_URL=https://api.hindsight.vectorize.io` + `HINDSIGHT_API_KEY`).

2. **Start Backend:**
   ```powershell
   cd D:\FixMate-AI\backend
   .\.venv\Scripts\uvicorn.exe app.main:app --reload --port 8000
   ```

3. **Start Frontend (in a second terminal):**
   ```powershell
   cd D:\FixMate-AI\frontend
   npm run dev
   ```

4. **Run Automated Tests:**
   ```powershell
   cd D:\FixMate-AI\backend
   .\.venv\Scripts\pytest.exe -v
   ```

---

## Documentation Index
- [System Architecture](docs/architecture.md)
- [API Documentation](docs/api-documentation.md)
- [Setup Guide](docs/setup-guide.md)
- [Hackathon Demo Script (Demos 1, 2 & 3)](docs/demo-script.md)
- [Band AI Desktop Coordination](docs/band-coordination.md)
- [Project Report & Impact](docs/project-report.md)
- [12-Slide Presentation Outline](docs/presentation-outline.md)
