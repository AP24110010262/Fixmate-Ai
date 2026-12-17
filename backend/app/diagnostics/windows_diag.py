import platform
from app.diagnostics.base import AllowlistedCommand, run_safe_subprocess
from app.diagnostics.hardware import collect_hardware_telemetry, collect_top_processes

WINDOWS_ALLOWLIST: dict[str, AllowlistedCommand] = {
    "win_system_info": AllowlistedCommand(
        action_id="win_system_info",
        environment="windows_11",
        description="Read Windows version, build number, and hardware summary",
        is_read_only=True,
    ),
    "win_cpu_ram": AllowlistedCommand(
        action_id="win_cpu_ram",
        environment="windows_11",
        description="Inspect current CPU and RAM utilization via psutil",
        is_read_only=True,
    ),
    "win_disk_usage": AllowlistedCommand(
        action_id="win_disk_usage",
        environment="windows_11",
        description="Inspect disk partitions and free space",
        is_read_only=True,
    ),
    "win_top_processes": AllowlistedCommand(
        action_id="win_top_processes",
        environment="windows_11",
        description="List top 10 running processes by memory/CPU",
        is_read_only=True,
    ),
    "win_battery_thermal": AllowlistedCommand(
        action_id="win_battery_thermal",
        environment="windows_11",
        description="Check battery status and thermal/fan sensors where exposed",
        is_read_only=True,
    ),
    "win_recent_errors": AllowlistedCommand(
        action_id="win_recent_errors",
        environment="windows_11",
        description="Read latest 5 filtered System error events (non-privileged)",
        is_read_only=True,
    ),
}


def run_windows_diagnostic(action_id: str) -> dict:
    if action_id not in WINDOWS_ALLOWLIST:
        return {
            "success": False,
            "action_id": action_id,
            "environment": "windows_11",
            "summary": f"Action '{action_id}' is not in the Windows read-only allowlist.",
            "data": None,
        }

    telemetry = collect_hardware_telemetry()

    if action_id == "win_system_info":
        return {
            "success": True,
            "action_id": action_id,
            "environment": "windows_11",
            "summary": f"{platform.system()} {platform.release()} (Build {platform.version()}), CPU {telemetry['cpu']['usage_percent']}%, RAM {telemetry['memory']['percent_used']}%",
            "data": {
                "os": platform.system(),
                "release": platform.release(),
                "version": platform.version(),
                "architecture": platform.machine(),
                "hostname": telemetry["hostname"],
            },
        }

    if action_id == "win_cpu_ram":
        return {
            "success": True,
            "action_id": action_id,
            "environment": "windows_11",
            "summary": f"CPU: {telemetry['cpu']['usage_percent']}% | RAM: {telemetry['memory']['used_gb']}/{telemetry['memory']['total_gb']} GB ({telemetry['memory']['percent_used']}%)",
            "data": {"cpu": telemetry["cpu"], "memory": telemetry["memory"]},
        }

    if action_id == "win_disk_usage":
        return {
            "success": True,
            "action_id": action_id,
            "environment": "windows_11",
            "summary": f"Found {len(telemetry['disks'])} disk volume(s).",
            "data": {"disks": telemetry["disks"]},
        }

    if action_id == "win_top_processes":
        procs = collect_top_processes(10)
        top_names = ", ".join(f"{p['name']} ({p['memory_percent']}%)" for p in procs[:5])
        return {
            "success": True,
            "action_id": action_id,
            "environment": "windows_11",
            "summary": f"Top processes: {top_names}",
            "data": {"processes": procs},
        }

    if action_id == "win_battery_thermal":
        return {
            "success": True,
            "action_id": action_id,
            "environment": "windows_11",
            "summary": f"Battery: {telemetry['battery']} | Temps: {telemetry['temperatures']}",
            "data": {
                "battery": telemetry["battery"],
                "temperatures": telemetry["temperatures"],
                "fans": telemetry["fans"],
            },
        }

    if action_id == "win_recent_errors":
        cmd_res = run_safe_subprocess(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-Command",
                "Get-WinEvent -FilterHashtable @{LogName='System'; Level=2} -MaxEvents 5 -ErrorAction SilentlyContinue | Select-Object TimeCreated, Id, ProviderName, Message | Format-List | Out-String",
            ],
            timeout_sec=12,
        )
        return {
            "success": cmd_res["success"],
            "action_id": action_id,
            "environment": "windows_11",
            "summary": cmd_res["stdout"][:600] if cmd_res["stdout"] else (cmd_res["stderr"] or "No recent critical System errors found."),
            "data": cmd_res,
        }

    return {"success": False, "action_id": action_id, "environment": "windows_11", "summary": "Unhandled action.", "data": None}
