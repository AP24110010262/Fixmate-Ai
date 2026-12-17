from app.diagnostics.base import AllowlistedCommand, run_safe_subprocess, validate_safe_arg

WSL_ALLOWLIST: dict[str, AllowlistedCommand] = {
    "wsl_version_info": AllowlistedCommand(
        action_id="wsl_version_info",
        environment="wsl_ubuntu",
        description="Read Ubuntu /etc/os-release and kernel version inside WSL",
        is_read_only=True,
    ),
    "wsl_disk_memory": AllowlistedCommand(
        action_id="wsl_disk_memory",
        environment="wsl_ubuntu",
        description="Inspect WSL disk space (df -h) and RAM usage (free -m)",
        is_read_only=True,
    ),
    "wsl_top_processes": AllowlistedCommand(
        action_id="wsl_top_processes",
        environment="wsl_ubuntu",
        description="List top 10 processes inside Ubuntu/WSL",
        is_read_only=True,
    ),
    "wsl_apt_health": AllowlistedCommand(
        action_id="wsl_apt_health",
        environment="wsl_ubuntu",
        description="Check dpkg/apt package dependency status (read-only)",
        is_read_only=True,
    ),
}


def detect_wsl_distros() -> dict:
    """Detect installed WSL distributions safely using wsl.exe --list --quiet."""
    res = run_safe_subprocess(["wsl.exe", "--list", "--quiet"], timeout_sec=8)
    if not res["success"]:
        return {"available": False, "distros": [], "detail": res["stderr"] or "WSL unavailable"}
    distros = [line.strip().lstrip("\ufeff") for line in res["stdout"].splitlines() if line.strip()]
    return {"available": len(distros) > 0, "distros": distros, "detail": f"Detected {len(distros)} WSL distro(s)."}


def run_wsl_diagnostic(action_id: str, distro: str = "Ubuntu", target_arg: str | None = None) -> dict:
    if action_id not in WSL_ALLOWLIST:
        return {
            "success": False,
            "action_id": action_id,
            "environment": "wsl_ubuntu",
            "summary": f"Action '{action_id}' is not in the WSL read-only allowlist.",
            "data": None,
        }

    try:
        safe_distro = validate_safe_arg(distro) or "Ubuntu"
        _ = validate_safe_arg(target_arg)
    except ValueError as exc:
        return {
            "success": False,
            "action_id": action_id,
            "environment": "wsl_ubuntu",
            "summary": str(exc),
            "data": None,
        }

    if action_id == "wsl_version_info":
        cmd = ["wsl.exe", "-d", safe_distro, "--", "sh", "-c", "cat /etc/os-release && uname -a"]
    elif action_id == "wsl_disk_memory":
        cmd = ["wsl.exe", "-d", safe_distro, "--", "sh", "-c", "df -h / && free -m"]
    elif action_id == "wsl_top_processes":
        cmd = ["wsl.exe", "-d", safe_distro, "--", "ps", "-eo", "pid,comm,%cpu,%mem", "--sort=-%mem"]
    elif action_id == "wsl_apt_health":
        cmd = ["wsl.exe", "-d", safe_distro, "--", "dpkg", "--audit"]
    else:
        return {"success": False, "action_id": action_id, "environment": "wsl_ubuntu", "summary": "Unknown action.", "data": None}

    res = run_safe_subprocess(cmd, timeout_sec=12)
    lines = res["stdout"].splitlines()[:15]
    summary = "\n".join(lines) if lines else (res["stderr"] or "Completed with empty output.")
    return {
        "success": res["success"],
        "action_id": action_id,
        "environment": "wsl_ubuntu",
        "summary": summary[:800],
        "data": res,
    }
