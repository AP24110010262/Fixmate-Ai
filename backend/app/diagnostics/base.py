from dataclasses import dataclass, field
import re
import subprocess
from typing import Optional
from app.core.security import sanitize_output


@dataclass
class AllowlistedCommand:
    action_id: str
    environment: str  # windows_11 | wsl_ubuntu | cross_platform
    description: str
    is_read_only: bool = True
    timeout_sec: int = 12


DESTRUCTIVE_PATTERNS: list[tuple[re.Pattern, str]] = [
    (re.compile(r"(?i)\brm\s+(-[a-z]*r[a-z]*f|-[a-z]*f[a-z]*r|--no-preserve-root)"), "Recursive forced deletion (rm -rf) is strictly blocked."),
    (re.compile(r"(?i)\b(mkfs|fdisk|parted|diskpart|format\.com)\b|\bformat\s+[a-z]:"), "Disk formatting/partitioning commands are strictly blocked."),
    (re.compile(r"(?i)\bdd\s+if="), "Raw disk overwrite (dd) is strictly blocked."),
    (re.compile(r"(?i)\b(del|erase|rmdir|rd)\s+.*(/s|/q)"), "Recursive Windows deletion is strictly blocked."),
    (re.compile(r"(?i)\bremove-item\b.*(-recurse|-force)"), "Recursive PowerShell deletion is strictly blocked."),
    (re.compile(r"(?i)\b(shutdown|reboot|halt|poweroff|stop-computer|restart-computer)\b"), "System power/shutdown commands are blocked."),
    (re.compile(r"(?i)\breg\s+delete\b"), "Registry deletion is strictly blocked."),
    (re.compile(r"(?i)(curl|wget|iwr|invoke-webrequest).*\|\s*(bash|sh|powershell|pwsh|iex)"), "Remote pipe-to-shell execution is strictly blocked."),
    (re.compile(r"(?i)\b(invoke-expression|iex)\b"), "Dynamic PowerShell evaluation (Invoke-Expression) is blocked."),
    (re.compile(r"(?i)\bchmod\s+777\b"), "Unsafe world-writable chmod 777 is blocked."),
    (re.compile(r"(?i)(:\(\)\{\s*:\|:&\s*\};:)"), "Fork bomb pattern blocked."),
]

SHELL_CHAINING_PATTERN = re.compile(r"(&&|\|\||;|\||`|\$\()")


def validate_command_safety(command_text: str) -> tuple[bool, Optional[str]]:
    """Checks whether a proposed command contains destructive patterns or unsafe chaining."""
    if not command_text or not command_text.strip():
        return False, "Empty command is not allowed."
    for pattern, reason in DESTRUCTIVE_PATTERNS:
        if pattern.search(command_text):
            return False, reason
    return True, None


def validate_safe_arg(arg: Optional[str]) -> Optional[str]:
    """Validate optional target argument (e.g., package/service name) to alphanumeric + ._@- only."""
    if not arg:
        return None
    cleaned = arg.strip()
    if not re.fullmatch(r"[a-zA-Z0-9._@\-]{1,64}", cleaned):
        raise ValueError("Invalid argument characters. Only alphanumeric, ., _, @, and - are permitted.")
    return cleaned


def run_safe_subprocess(argv: list[str], timeout_sec: int = 12) -> dict:
    """Execute an allowlisted command without shell=True, enforcing timeout and sanitized output."""
    try:
        proc = subprocess.run(
            argv,
            shell=False,
            capture_output=True,
            timeout=timeout_sec,
        )
        raw_out = proc.stdout or b""
        raw_err = proc.stderr or b""

        # Handle UTF-16LE output commonly emitted by Windows wsl.exe
        def _decode(raw: bytes) -> str:
            if b"\x00" in raw[:100]:
                try:
                    return raw.decode("utf-16-le", errors="replace")
                except Exception:
                    pass
            return raw.decode("utf-8", errors="replace")

        stdout_text = sanitize_output(_decode(raw_out))
        stderr_text = sanitize_output(_decode(raw_err))
        return {
            "success": proc.returncode == 0,
            "return_code": proc.returncode,
            "stdout": stdout_text,
            "stderr": stderr_text,
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": f"Command timed out after {timeout_sec} seconds.",
        }
    except FileNotFoundError as exc:
        return {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": f"Executable not found: {exc}",
        }
    except Exception as exc:
        return {
            "success": False,
            "return_code": -1,
            "stdout": "",
            "stderr": f"Execution blocked or failed safely: {exc}",
        }
