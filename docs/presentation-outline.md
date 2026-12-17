# FixMate AI — 12-Slide Presentation Outline

1. **Title Slide:** FixMate AI — Personalized Laptop Troubleshooting Agent (Microsoft Hack With Hyderabad 4.0)
2. **The Problem:** Why stateless AI chatbots fail at real laptop troubleshooting (repeated context, unsafe commands, Windows vs. WSL confusion).
3. **Our Innovation:** Persistent per-user troubleshooting memory powered by **Hindsight** (`Retain`, `Recall`, `Reflect`).
4. **System Architecture:** React/Tailwind Frontend -> FastAPI Backend -> SQLite + Groq LLM + Hindsight Memory Banks + Safe Diagnostics.
5. **Hindsight Integration Deep Dive:** How each user gets an isolated `bank_id`, plus live Retain/Recall/Reflect flows.
6. **Groq AI Diagnosis Engine:** Structured outputs, tool calling, evidence vs. assumptions, confidence calibration.
7. **Windows 11 + Ubuntu/WSL Environment Awareness:** Detecting dual environments and preventing terminal mix-ups.
8. **Security & Safe Execution:** Command allowlisting, destructive pattern blocker, secret redaction, and Command Approval Dialog.
9. **Solution Verification Loop:** Distinguishing unverified vs. user-confirmed vs. independently verified outcomes.
10. **Band AI Desktop Coordination:** 4-agent workflow (`@architect`, `@frontend`, `@backend`, `@tester-security`).
11. **Live Demo Highlights:** First-time failure -> Cross-session recall -> Changed environment & failed-fix avoidance.
12. **Testing Results & Future Roadmap:** Pytest security/isolation verification + future native Linux/macOS diagnostic plugins.
