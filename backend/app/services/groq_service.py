import json
import logging
from typing import Any, Callable, Optional
from groq import APIConnectionError, APIStatusError, AsyncGroq, RateLimitError
from pydantic import BaseModel, Field
from app.core.config import get_settings
from app.core.security import redact_secrets

logger = logging.getLogger("fixmate.groq")


class StructuredProposedCommand(BaseModel):
    action_id: Optional[str] = None
    command: str
    environment: str = "windows_11"
    what_it_does: str
    why_recommended: str
    possible_risks: str
    requires_approval: bool = True
    is_read_only: bool = False


class DiagnosisStructuredOutput(BaseModel):
    title: str = Field(..., description="Short descriptive title of the problem")
    category: str = Field(..., description="One of: startup_failure, installation_failure, hardware_thermal, network, performance, dependency_config, storage_disk, permissions, general")
    assistant_reply: str = Field(..., description="Clear, plain-English explanation and guidance for the user")
    evidence_observed: list[str] = Field(default_factory=list, description="Facts directly observed from user error logs or diagnostics")
    assumptions_made: list[str] = Field(default_factory=list, description="Hypotheses not yet verified by direct diagnostic evidence")
    follow_up_questions: list[str] = Field(default_factory=list, description="Targeted questions to gather missing diagnostic context")
    possible_root_cause: Optional[str] = None
    confidence: float = Field(default=0.35, ge=0.0, le=1.0)
    memory_influence_note: Optional[str] = Field(default=None, description="How recalled Hindsight memories affected this diagnosis")
    environment_change_detected: bool = False
    recommended_readonly_actions: list[str] = Field(default_factory=list, description="Allowlisted diagnostic action IDs to inspect next")
    proposed_commands: list[StructuredProposedCommand] = Field(default_factory=list)
    awaiting_verification: bool = False


DIAGNOSIS_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "recall_user_history",
            "description": "Search the authenticated user's isolated Hindsight memory bank for similar past laptop incidents, failed fixes, and verified solutions.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query describing the symptom, app name, or error code"}
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "inspect_readonly_diagnostics",
            "description": "Request one safe allowlisted read-only system diagnostic check (such as system_overview, wsl_status, disk_usage, top_processes, or thermal_battery).",
            "parameters": {
                "type": "object",
                "properties": {
                    "action_id": {
                        "type": "string",
                        "enum": [
                            "win_system_info",
                            "win_cpu_ram",
                            "win_disk_usage",
                            "win_top_processes",
                            "win_battery_thermal",
                            "win_recent_errors",
                            "wsl_version_info",
                            "wsl_disk_memory",
                            "wsl_top_processes",
                            "wsl_apt_health",
                        ],
                    }
                },
                "required": ["action_id"],
            },
        },
    },
]


SYSTEM_PROMPT = """You are FixMate AI, a personalized laptop troubleshooting engineer supporting Windows 11 and Ubuntu on WSL.

Strict Rules:
1. Distinguish EVIDENCE (from pasted logs, system telemetry, or diagnostics) from ASSUMPTIONS. Never claim a root cause is confirmed without evidence (keep confidence <= 0.6 until verified).
2. Never assume Windows PowerShell and Ubuntu/WSL terminals are interchangeable. Always check the active environment (`windows_11` vs `wsl_ubuntu`).
3. Use Hindsight memories carefully:
   - If a past verified solution exists AND system conditions match, explain why it may apply and ask before retrying.
   - If a previous solution FAILED, explicitly acknowledge that failure and NEVER suggest the same failed fix again.
   - If OS/environment/versions changed, flag `environment_change_detected: true` and request fresh diagnostics before reusing old fixes.
4. Keep explanations simple, beginner-friendly, and clear.
5. Never ask the user to run destructive commands (`rm -rf`, `format`, `diskpart`, `del /s /q`, etc.). Any command that modifies system files, packages, services, or settings must set `requires_approval: true` and `is_read_only: false`, with clear `what_it_does`, `why_recommended`, and `possible_risks`.
6. You MUST respond ONLY with a valid JSON object matching this exact schema:
{
  "title": "string",
  "category": "startup_failure|installation_failure|hardware_thermal|network|performance|dependency_config|storage_disk|permissions|general",
  "assistant_reply": "string",
  "evidence_observed": ["string"],
  "assumptions_made": ["string"],
  "follow_up_questions": ["string"],
  "possible_root_cause": "string or null",
  "confidence": 0.0 to 1.0,
  "memory_influence_note": "string or null",
  "environment_change_detected": false,
  "recommended_readonly_actions": ["action_id"],
  "proposed_commands": [
    {
      "action_id": "string or null",
      "command": "string",
      "environment": "windows_11 or wsl_ubuntu",
      "what_it_does": "string",
      "why_recommended": "string",
      "possible_risks": "string",
      "requires_approval": true,
      "is_read_only": false
    }
  ],
  "awaiting_verification": false
}"""


class GroqLLMService:
    """Genuine Groq API service with structured output parsing, tool calling, and resilient error handling."""

    def is_configured(self) -> bool:
        key = (get_settings().GROQ_API_KEY or "").strip()
        return bool(key and key != "your_groq_api_key_here")

    async def generate_diagnosis(
        self,
        user_prompt: str,
        conversation_history: list[dict[str, str]],
        recalled_memories: list[dict[str, Any]],
        device_context: dict[str, Any],
        diagnostic_evidence: list[dict[str, Any]],
        tool_executor: Optional[Callable[[str, dict[str, Any]], Any]] = None,
    ) -> dict[str, Any]:
        settings = get_settings()
        if not self.is_configured():
            return {
                "status": "unconfigured",
                "model": settings.GROQ_MODEL,
                "detail": "GROQ_API_KEY is not configured in backend/.env. Add a valid Groq API key to enable live AI diagnosis.",
                "diagnosis": None,
            }

        client = AsyncGroq(api_key=settings.GROQ_API_KEY, timeout=30.0, max_retries=2)
        context_blob = {
            "device": device_context,
            "recalled_hindsight_memories": recalled_memories[:8],
            "diagnostic_evidence": diagnostic_evidence[:6],
        }

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "system", "content": f"Verified Runtime Context:\n{json.dumps(context_blob, default=str)}"},
        ]
        for msg in conversation_history[-10:]:
            role = "assistant" if msg["sender"] == "assistant" else "user"
            messages.append({"role": role, "content": redact_secrets(msg["content"])})
        messages.append({"role": "user", "content": redact_secrets(user_prompt)})

        try:
            # Step 1: Optional tool-calling turn if tool_executor is provided
            if tool_executor is not None:
                try:
                    tool_resp = await client.chat.completions.create(
                        model=settings.GROQ_MODEL,
                        messages=messages,
                        tools=DIAGNOSIS_TOOLS,
                        tool_choice="auto",
                        temperature=0.2,
                        max_tokens=1400,
                    )
                    choice_msg = tool_resp.choices[0].message
                    if getattr(choice_msg, "tool_calls", None):
                        messages.append(choice_msg.model_dump(exclude_none=True))
                        for tc in choice_msg.tool_calls[:3]:
                            fn_name = tc.function.name
                            try:
                                fn_args = json.loads(tc.function.arguments or "{}")
                            except json.JSONDecodeError:
                                fn_args = {}
                            tool_out = await tool_executor(fn_name, fn_args)
                            messages.append(
                                {
                                    "role": "tool",
                                    "tool_call_id": tc.id,
                                    "name": fn_name,
                                    "content": json.dumps(tool_out, default=str)[:4000],
                                }
                            )
                except Exception as tool_exc:
                    logger.info("Tool calling skipped or fell back to direct structured call: %s", tool_exc)

            # Step 2: Structured JSON Output completion
            response = await client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.2,
                max_tokens=1800,
            )
            raw_content = response.choices[0].message.content or "{}"
            parsed_json = json.loads(raw_content)
            structured = DiagnosisStructuredOutput.model_validate(parsed_json)
            return {
                "status": "ok",
                "model": settings.GROQ_MODEL,
                "detail": "Groq structured diagnosis generated.",
                "diagnosis": structured.model_dump(),
            }
        except RateLimitError as exc:
            logger.warning("Groq rate limit hit: %s", exc)
            return {
                "status": "rate_limited",
                "model": settings.GROQ_MODEL,
                "detail": "Groq API rate limit reached. Please wait a few seconds and retry.",
                "diagnosis": None,
            }
        except APIConnectionError as exc:
            logger.warning("Groq connection error: %s", exc)
            return {
                "status": "unavailable",
                "model": settings.GROQ_MODEL,
                "detail": f"Unable to connect to Groq API: {exc}",
                "diagnosis": None,
            }
        except APIStatusError as exc:
            logger.warning("Groq API status error (%s): %s", exc.status_code, exc.message)
            return {
                "status": "error",
                "model": settings.GROQ_MODEL,
                "detail": f"Groq API error ({exc.status_code}): {exc.message}",
                "diagnosis": None,
            }
        except (json.JSONDecodeError, ValueError) as exc:
            logger.warning("Groq returned invalid structured JSON: %s", exc)
            return {
                "status": "invalid_response",
                "model": settings.GROQ_MODEL,
                "detail": f"LLM returned malformed JSON output: {exc}",
                "diagnosis": None,
            }
        except Exception as exc:
            logger.exception("Unexpected Groq error: %s", exc)
            return {
                "status": "error",
                "model": settings.GROQ_MODEL,
                "detail": f"Unexpected Groq error: {exc}",
                "diagnosis": None,
            }


groq_service = GroqLLMService()
