# FixMate AI — Project Report & Innovation Summary

## 1. Problem Statement
Users troubleshooting laptop errors on **Windows 11** and **Ubuntu/WSL** constantly repeat their setup history, paste the same error logs across stateless chatbots, get unsafe or OS-mismatched commands, and lose track of which fixes previously failed or succeeded.

## 2. Solution: FixMate AI
FixMate AI is a personalized troubleshooting agent built on three core pillars:
1. **Hindsight Persistent Memory (`hindsight-client`):** Dedicated per-user isolated memory banks (`fixmate-user-<id>`) executing real `RETAIN`, `RECALL`, and `REFLECT` operations.
2. **Groq LLM Diagnosis Engine (`groq`):** Fast structured diagnosis that separates observed evidence from assumptions, calls safe read-only tools, and adapts when OS/environment conditions change.
3. **Allowlisted Safe Diagnostics & Verification:** Real `psutil` hardware telemetry + Windows/WSL diagnostics, destructive command blocking, secret redaction, explicit user command approval, and multi-level outcome verification.

## 3. Real-World Impact
- **Zero Repeated Explanations:** FixMate remembers past failures and working solutions across sessions.
- **Safer Troubleshooting for Beginners:** Blocks `rm -rf`, `format`, `diskpart`, `del /s /q`, and pipe-to-shell attacks while explaining risks in plain English.
- **Strict Privacy Isolation:** Each user's SQLite data and Hindsight bank are isolated and user-deletable.
