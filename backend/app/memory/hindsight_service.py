from datetime import datetime, timezone
import logging
from typing import Any, Optional
from hindsight_client import Hindsight
from app.core.config import get_settings
from app.core.security import redact_secrets

logger = logging.getLogger("fixmate.hindsight")


def build_bank_id(user_id: int) -> str:
    """Deterministic, strictly isolated Hindsight memory bank ID per user."""
    return f"fixmate-user-{user_id}"


class HindsightMemoryService:
    """Genuine integration with the official hindsight-client SDK.

    Never simulates memory in SQLite or returns fabricated results.
    If Hindsight is unconfigured or unreachable, returns explicit status metadata.
    """

    def _get_client(self) -> tuple[Optional[Hindsight], Optional[str], Optional[str]]:
        settings = get_settings()
        base_url = (settings.HINDSIGHT_BASE_URL or "").strip()
        api_key = (settings.HINDSIGHT_API_KEY or "").strip() or None
        mode = (settings.HINDSIGHT_MODE or "embed").strip().lower()

        if not base_url:
            return None, "unconfigured", "HINDSIGHT_BASE_URL is not configured."
        if ("vectorize.io" in base_url or mode == "cloud") and not api_key:
            return None, "unconfigured", "HINDSIGHT_API_KEY is required for Hindsight Cloud."

        client = Hindsight(base_url=base_url, api_key=api_key, timeout=20.0, max_attempts=2)
        return client, None, None

    async def health_status(self) -> dict[str, Any]:
        client, err_status, err_msg = self._get_client()
        if client is None:
            return {"status": err_status, "detail": err_msg, "base_url": get_settings().HINDSIGHT_BASE_URL}
        try:
            # Short timeout so UI status checks never block
            client._timeout = 4.0
            ver = await client.aget_version()
            return {
                "status": "connected",
                "base_url": get_settings().HINDSIGHT_BASE_URL,
                "version": getattr(ver, "version", str(ver)),
            }
        except Exception as exc:
            logger.warning("Hindsight health check failed: %s", exc)
            return {
                "status": "unavailable",
                "base_url": get_settings().HINDSIGHT_BASE_URL,
                "detail": f"Hindsight service unreachable: {exc}",
            }
        finally:
            try:
                await client.aclose()
            except Exception:
                pass

    async def ensure_user_bank(self, bank_id: str, username: str) -> dict[str, Any]:
        client, err_status, err_msg = self._get_client()
        if client is None:
            return {"operation": "create_bank", "status": err_status, "bank_id": bank_id, "detail": err_msg}
        try:
            profile = await client.acreate_bank(
                bank_id=bank_id,
                name=f"FixMate AI — {username}",
                mission=(
                    "Isolated laptop troubleshooting memory bank for a single FixMate AI user. "
                    "Track OS/WSL versions, hardware symptoms, diagnostic outputs, failed fixes, and verified solutions."
                ),
                retain_mission=(
                    "Extract reported laptop problems, OS/environment details (Windows 11 vs Ubuntu/WSL), "
                    "error messages, diagnostic findings, attempted commands, failed solutions, and user-confirmed outcomes."
                ),
                reflect_mission=(
                    "Synthesize recurring technical issues, frequent errors, failed vs successful troubleshooting patterns, "
                    "and environment or dependency changes for this user."
                ),
            )
            return {
                "operation": "create_bank",
                "status": "ok",
                "bank_id": bank_id,
                "detail": f"Memory bank ready ({getattr(profile, 'name', bank_id)}).",
            }
        except Exception as exc:
            logger.warning("Hindsight create_bank failed for %s: %s", bank_id, exc)
            return {
                "operation": "create_bank",
                "status": "unavailable",
                "bank_id": bank_id,
                "detail": f"Could not initialize remote Hindsight bank right now: {exc}",
            }
        finally:
            try:
                await client.aclose()
            except Exception:
                pass

    async def retain_memory(
        self,
        bank_id: str,
        content: str,
        context: str = "fixmate_troubleshooting",
        timestamp: datetime | str | None = None,
        metadata: dict[str, str] | None = None,
        tags: list[str] | None = None,
        document_id: str | None = None,
    ) -> dict[str, Any]:
        clean_content = redact_secrets(content)
        clean_meta = {str(k): redact_secrets(str(v))[:500] for k, v in (metadata or {}).items()}
        ts = timestamp or datetime.now(timezone.utc)

        client, err_status, err_msg = self._get_client()
        if client is None:
            return {"operation": "retain", "status": err_status, "bank_id": bank_id, "detail": err_msg, "data": None}
        try:
            res = await client.aretain(
                bank_id=bank_id,
                content=clean_content,
                timestamp=ts,
                context=context,
                document_id=document_id,
                metadata=clean_meta or None,
                tags=tags or None,
            )
            return {
                "operation": "retain",
                "status": "ok",
                "bank_id": bank_id,
                "detail": f"Retained {getattr(res, 'items_count', 1)} item(s) in Hindsight.",
                "data": {
                    "success": getattr(res, "success", True),
                    "bank_id": getattr(res, "bank_id", bank_id),
                    "items_count": getattr(res, "items_count", 1),
                    "operation_id": getattr(res, "operation_id", None),
                },
            }
        except Exception as exc:
            logger.warning("Hindsight retain failed for %s: %s", bank_id, exc)
            return {
                "operation": "retain",
                "status": "unavailable",
                "bank_id": bank_id,
                "detail": f"Hindsight retain unavailable: {exc}",
                "data": None,
            }
        finally:
            try:
                await client.aclose()
            except Exception:
                pass

    async def recall_memories(
        self,
        bank_id: str,
        query: str,
        budget: str = "mid",
        max_tokens: int = 2048,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        client, err_status, err_msg = self._get_client()
        if client is None:
            return {"operation": "recall", "status": err_status, "bank_id": bank_id, "detail": err_msg, "data": {"results": []}}
        try:
            res = await client.arecall(
                bank_id=bank_id,
                query=redact_secrets(query),
                budget=budget,
                max_tokens=max_tokens,
                tags=tags,
                include_entities=True,
            )
            results = []
            for item in getattr(res, "results", []) or []:
                results.append(
                    {
                        "id": getattr(item, "id", None),
                        "type": getattr(item, "type", "experience"),
                        "text": getattr(item, "text", ""),
                        "context": getattr(item, "context", None),
                        "occurred_start": str(getattr(item, "occurred_start", "")) if getattr(item, "occurred_start", None) else None,
                        "mentioned_at": str(getattr(item, "mentioned_at", "")) if getattr(item, "mentioned_at", None) else None,
                        "tags": getattr(item, "tags", None) or [],
                        "metadata": getattr(item, "metadata", None) or {},
                    }
                )
            return {
                "operation": "recall",
                "status": "ok",
                "bank_id": bank_id,
                "detail": f"Recalled {len(results)} memory match(es) from Hindsight.",
                "data": {"results": results, "count": len(results)},
            }
        except Exception as exc:
            logger.warning("Hindsight recall failed for %s: %s", bank_id, exc)
            return {
                "operation": "recall",
                "status": "unavailable",
                "bank_id": bank_id,
                "detail": f"Hindsight recall unavailable: {exc}",
                "data": {"results": [], "count": 0},
            }
        finally:
            try:
                await client.aclose()
            except Exception:
                pass

    async def reflect_memories(
        self,
        bank_id: str,
        query: str,
        budget: str = "low",
        context: str | None = None,
        include_facts: bool = True,
    ) -> dict[str, Any]:
        client, err_status, err_msg = self._get_client()
        if client is None:
            return {"operation": "reflect", "status": err_status, "bank_id": bank_id, "detail": err_msg, "data": None}
        try:
            res = await client.areflect(
                bank_id=bank_id,
                query=redact_secrets(query),
                budget=budget,
                context=context,
                include_facts=include_facts,
            )
            based_on = []
            raw_based = getattr(res, "based_on", None)
            if isinstance(raw_based, dict):
                for fact_group, items in raw_based.items():
                    if isinstance(items, list):
                        for entry in items:
                            based_on.append({"group": fact_group, "text": getattr(entry, "text", str(entry))})
            elif isinstance(raw_based, list):
                for entry in raw_based:
                    based_on.append({"group": "fact", "text": getattr(entry, "text", str(entry))})

            return {
                "operation": "reflect",
                "status": "ok",
                "bank_id": bank_id,
                "detail": "Synthesized insights from Hindsight memory bank.",
                "data": {
                    "text": getattr(res, "text", ""),
                    "based_on": based_on,
                },
            }
        except Exception as exc:
            logger.warning("Hindsight reflect failed for %s: %s", bank_id, exc)
            return {
                "operation": "reflect",
                "status": "unavailable",
                "bank_id": bank_id,
                "detail": f"Hindsight reflect unavailable: {exc}",
                "data": None,
            }
        finally:
            try:
                await client.aclose()
            except Exception:
                pass

    async def list_memories(self, bank_id: str, limit: int = 50) -> dict[str, Any]:
        client, err_status, err_msg = self._get_client()
        if client is None:
            return {"operation": "list_memories", "status": err_status, "bank_id": bank_id, "detail": err_msg, "data": {"items": [], "total": 0}}
        try:
            res = await client.alist_memories(bank_id=bank_id, limit=limit)
            items = []
            for m in getattr(res, "items", []) or []:
                items.append(
                    {
                        "id": getattr(m, "id", None),
                        "text": getattr(m, "text", ""),
                        "fact_type": getattr(m, "fact_type", None) or getattr(m, "type", "experience"),
                        "context": getattr(m, "context", None),
                        "tags": getattr(m, "tags", None) or [],
                        "created_at": str(getattr(m, "created_at", "")) if getattr(m, "created_at", None) else None,
                    }
                )
            return {
                "operation": "list_memories",
                "status": "ok",
                "bank_id": bank_id,
                "detail": f"Listed {len(items)} memory unit(s).",
                "data": {"items": items, "total": getattr(res, "total", len(items))},
            }
        except Exception as exc:
            logger.warning("Hindsight list_memories failed for %s: %s", bank_id, exc)
            return {
                "operation": "list_memories",
                "status": "unavailable",
                "bank_id": bank_id,
                "detail": f"Hindsight list_memories unavailable: {exc}",
                "data": {"items": [], "total": 0},
            }
        finally:
            try:
                await client.aclose()
            except Exception:
                pass

    async def delete_user_bank(self, bank_id: str) -> dict[str, Any]:
        client, err_status, err_msg = self._get_client()
        if client is None:
            return {"operation": "delete_bank", "status": err_status, "bank_id": bank_id, "detail": err_msg}
        try:
            await client.adelete_bank(bank_id=bank_id)
            return {
                "operation": "delete_bank",
                "status": "ok",
                "bank_id": bank_id,
                "detail": f"Deleted Hindsight memory bank {bank_id}.",
            }
        except Exception as exc:
            logger.warning("Hindsight delete_bank failed for %s: %s", bank_id, exc)
            return {
                "operation": "delete_bank",
                "status": "unavailable",
                "bank_id": bank_id,
                "detail": f"Hindsight delete_bank unavailable: {exc}",
            }
        finally:
            try:
                await client.aclose()
            except Exception:
                pass


hindsight_service = HindsightMemoryService()
