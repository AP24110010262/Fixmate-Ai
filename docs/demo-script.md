# FixMate AI — Live Hackathon Demo Script

Pre-demo check: Ensure `backend\.env` has valid `GROQ_API_KEY` and Hindsight (`localhost:8888` or Hindsight Cloud) is connected, verified on `/memory` and sidebar status.

---

## DEMO 1: First-Time Problem (Ubuntu/WSL Startup Failure)
1. Register a fresh user (e.g., `demo_judge`) -> show automatic creation of isolated Hindsight bank (`fixmate-user-<id>`).
2. Navigate to **New Diagnosis (`/chat`)**, select environment **Ubuntu (WSL)**.
3. Submit: *"My Node/Python service fails to start in Ubuntu WSL with `error while loading shared libraries: libssl.so.1.1: cannot open shared object file`."*
4. Point out:
   - **Hindsight RECALL** ran automatically (0 prior matches -> first-time problem).
   - **Groq** separates **Observed Evidence** from **Assumptions** and asks targeted follow-ups.
   - Safe allowlisted diagnostic (`wsl_version_info`) runs without mixing Windows commands.
5. Open **Command Approval Dialog**, inspect what the proposed fix does & risks, click **Approve**.
6. Click **Report Solution Outcome**, confirm **Yes, it worked**, and submit.
7. Open **Memory Insights (`/memory`)** to show the incident genuinely **RETAINED** in Hindsight.

---

## DEMO 2: Recurring Problem (Cross-Session Recall)
1. Open **New Diagnosis (`/chat`)** in a brand-new session.
2. Report the same startup issue again: *"Getting `libssl.so.1.1: cannot open shared object file` again when launching my tool."*
3. Point out the **Live Hindsight Memory Activity** banner:
   - **RECALL** retrieves the exact previous incident and verified solution from Demo 1.
   - **Groq** explains *why* the previous verified solution applies and asks confirmation before retrying.
4. Show **Memory Insights -> REFLECT** synthesizing the recurring dependency pattern.

---

## DEMO 3: Changed Conditions / Old Fix Fails
1. In the new session (or after switching OS/WSL version on **Device Information**), click **Report Solution Outcome -> No, it failed** (or state: *"I upgraded to Ubuntu 24.04 and the old libssl fix failed."*).
2. Show:
   - Hindsight **RETAINS** `FAILED SOLUTION (DO NOT REPEAT WITHOUT NEW EVIDENCE)`.
   - Next diagnosis turn flags **`Environment change detected`**, avoids blindly repeating the failed fix, requests fresh diagnostics, and recommends an updated alternative.
3. Verify **Cross-User Isolation** by logging into a second user (`user_b`) and showing `user_b`'s Hindsight bank is completely separate (`fixmate-user-2`).
