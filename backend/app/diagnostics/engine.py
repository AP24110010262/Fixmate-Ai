import platform
from typing import Optional
from app.diagnostics.base import validate_command_safety
from app.diagnostics.hardware import collect_hardware_telemetry, collect_top_processes
from app.diagnostics.windows_diag import WINDOWS_ALLOWLIST, run_windows_diagnostic
from app.diagnostics.wsl_diag import WSL_ALLOWLIST, detect_wsl_distros, run_wsl_diagnostic


def detect_environment(preferred_environment: Optional[str] = None) -> dict:
    """Detect Windows 11 vs Ubuntu/WSL environment. Marks ambiguous when both exist and user has not chosen."""
    host_os = platform.system()
    host_release = platform.release()
    host_version = platform.version()
    hostname = platform.node()

    wsl_info = detect_wsl_distros() if host_os == "Windows" else {"available": False, "distros": []}
    wsl_available = wsl_info["available"]
    distros = wsl_info["distros"]

    if preferred_environment in ("windows_11", "wsl_ubuntu", "linux", "macos"):
        chosen = preferred_environment
        ambiguous = False
    elif host_os == "Windows" and wsl_available:
        # Both Windows 11 and WSL Ubuntu exist on this laptop -> ask user or surface ambiguity cleanly
        chosen = "windows_11"
        ambiguous = True
    elif host_os == "Windows":
        chosen = "windows_11"
        ambiguous = False
    elif host_os == "Linux":
        chosen = "linux"
        ambiguous = False
    elif host_os == "Darwin":
        chosen = "macos"
        ambiguous = False
    else:
        chosen = "ambiguous"
        ambiguous = True

    os_label = "Ubuntu (WSL 2)" if chosen == "wsl_ubuntu" else f"{host_os} {host_release}".strip()
    return {
        "device_name": hostname or "Local Laptop",
        "operating_system": os_label,
        "os_version": host_version,
        "environment": chosen,
        "ambiguous": ambiguous,
        "wsl_available": wsl_available,
        "wsl_distros": distros,
    }


def list_allowlisted_actions() -> list[dict]:
    items = []
    for spec in list(WINDOWS_ALLOWLIST.values()) + list(WSL_ALLOWLIST.values()):
        items.append(
            {
                "action_id": spec.action_id,
                "environment": spec.environment,
                "description": spec.description,
                "is_read_only": spec.is_read_only,
            }
        )
    return items


def get_full_system_info() -> dict:
    env = detect_environment()
    hardware = collect_hardware_telemetry()
    processes = collect_top_processes(10)
    return {
        "environment": env,
        "hardware": hardware,
        "top_processes": processes,
        "allowlisted_actions": list_allowlisted_actions(),
    }


def run_allowlisted_diagnostic(
    action_id: str,
    environment: Optional[str] = None,
    target_arg: Optional[str] = None,
) -> dict:
    if action_id in WINDOWS_ALLOWLIST:
        return run_windows_diagnostic(action_id)
    if action_id in WSL_ALLOWLIST:
        wsl_info = detect_wsl_distros()
        distro = wsl_info["distros"][0] if wsl_info["distros"] else "Ubuntu"
        return run_wsl_diagnostic(action_id, distro=distro, target_arg=target_arg)

    return {
        "success": False,
        "action_id": action_id,
        "environment": environment or "unknown",
        "summary": f"Rejected: '{action_id}' is not an allowlisted read-only diagnostic command.",
        "data": None,
    }


def check_proposed_command(command: str) -> dict:
    """Validate whether a proposed command is destructive or allowed with explicit user approval."""
    safe, reason = validate_command_safety(command)
    return {
        "safe_to_propose": safe,
        "blocked": not safe,
        "reason": reason,
    }
