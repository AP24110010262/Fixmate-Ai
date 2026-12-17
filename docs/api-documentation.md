# FixMate AI — REST API Documentation

Base URL: `http://127.0.0.1:8000` (Interactive OpenAPI docs available at `/docs`).
All protected endpoints require `Authorization: Bearer <JWT>`.

## Authentication
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Register user, hash password (`bcrypt`), assign `hindsight_bank_id`, initialize Hindsight bank. |
| `POST` | `/api/auth/login` | Verify credentials, issue JWT with `jti`. |
| `POST` | `/api/auth/logout` | Revoke JWT `jti` in `revoked_tokens`. |
| `GET` | `/api/auth/me` | Return authenticated user profile. |
| `DELETE` | `/api/auth/delete-data` | Delete user's Hindsight bank & SQLite records (`?delete_account=true/false`). |

## Device & Environment
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/device/profile` | Retrieve or auto-detect device profile. |
| `POST` | `/api/device/detect` | Detect Windows 11 vs. Ubuntu (WSL) and flag ambiguity when both exist. |

## Diagnosis & Chat
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/diagnosis/start` | Start new incident: Recall Hindsight -> Run safe read-only check -> Groq diagnosis -> Retain. |
| `GET` | `/api/diagnosis/{id}` | Retrieve incident details, diagnostic attempts, and messages. |
| `POST` | `/api/diagnosis/follow-up` | Continue diagnosing an existing incident with user answers/logs. |
| `POST` | `/api/chat/message` | Conversational diagnosis turn (creates or continues session). |
| `GET` | `/api/chat/history` | List user's chat sessions and messages. |
| `POST` | `/api/chat/upload` | Validate & sanitize uploaded logs (`.txt`, `.log`, `.json`, `.md`) or screenshots (<=1 MB). |

## Safe Diagnostics & Solutions
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/diagnostics/system-info` | Return live `psutil` hardware telemetry, environment info, and allowlist. |
| `POST` | `/api/diagnostics/run` | Execute one allowlisted read-only diagnostic (`400` if not allowlisted). |
| `POST` | `/api/solutions/approve` | Block destructive commands (`400`); approve safe/manual command for execution. |
| `POST` | `/api/solutions/reject` | Record rejected command and retain rejection in Hindsight. |
| `POST` | `/api/solutions/verify` | Record outcome (`user_confirmed_success`, `independently_verified`, `unverified_success`, `failed`) and retain in Hindsight. |

## Incidents & Hindsight Memory
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/incidents` | Return real SQLite incident statistics and incident list. |
| `GET` | `/api/incidents/{id}` | Return single incident details (owner-only; `404` otherwise). |
| `GET` | `/api/memory/summary` | Live Hindsight bank health, `alist_memories`, and `areflect` summary. |
| `POST` | `/api/memory/retain` | Retain sanitized note in authenticated user's Hindsight bank. |
| `POST` | `/api/memory/recall` | Multi-strategy Hindsight recall query on authenticated user's bank. |
| `POST` | `/api/memory/reflect` | Synthesize patterns across authenticated user's Hindsight bank. |
