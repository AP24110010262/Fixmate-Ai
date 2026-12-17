import platform
import psutil


def collect_hardware_telemetry() -> dict:
    """Collect real hardware telemetry via psutil. Unavailable sensors are explicitly marked unavailable."""
    cpu_percent = psutil.cpu_percent(interval=0.2)
    cpu_freq = None
    try:
        freq = psutil.cpu_freq()
        cpu_freq = round(freq.current, 1) if freq else None
    except Exception:
        cpu_freq = None

    mem = psutil.virtual_memory()
    disks = []
    for part in psutil.disk_partitions(all=False):
        try:
            usage = psutil.disk_usage(part.mountpoint)
            disks.append(
                {
                    "device": part.device,
                    "mountpoint": part.mountpoint,
                    "fstype": part.fstype,
                    "total_gb": round(usage.total / (1024 ** 3), 2),
                    "used_gb": round(usage.used / (1024 ** 3), 2),
                    "free_gb": round(usage.free / (1024 ** 3), 2),
                    "percent_used": usage.percent,
                }
            )
        except Exception:
            continue

    battery_info: dict | str
    try:
        batt = psutil.sensors_battery()
        if batt is None:
            battery_info = "unavailable (no battery detected or sensor unsupported)"
        else:
            battery_info = {
                "percent": round(batt.percent, 1),
                "power_plugged": bool(batt.power_plugged),
                "secs_left": batt.secsleft if batt.secsleft not in (-1, -2) else None,
            }
    except Exception:
        battery_info = "unavailable"

    temperatures: dict | str = "unavailable (not exposed by OS/firmware)"
    if hasattr(psutil, "sensors_temperatures"):
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                temperatures = {
                    name: [
                        {"label": entry.label or "sensor", "current_c": entry.current, "high_c": entry.high, "critical_c": entry.critical}
                        for entry in entries
                    ]
                    for name, entries in temps.items()
                }
        except Exception:
            pass

    fans: dict | str = "unavailable (not exposed by OS/firmware)"
    if hasattr(psutil, "sensors_fans"):
        try:
            fan_data = psutil.sensors_fans()
            if fan_data:
                fans = {
                    name: [{"label": f.label or "fan", "rpm": f.current} for f in entries]
                    for name, entries in fan_data.items()
                }
        except Exception:
            pass

    return {
        "hostname": platform.node(),
        "architecture": platform.machine(),
        "cpu": {
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
            "usage_percent": cpu_percent,
            "current_freq_mhz": cpu_freq if cpu_freq is not None else "unavailable",
        },
        "memory": {
            "total_gb": round(mem.total / (1024 ** 3), 2),
            "available_gb": round(mem.available / (1024 ** 3), 2),
            "used_gb": round(mem.used / (1024 ** 3), 2),
            "percent_used": mem.percent,
        },
        "disks": disks,
        "battery": battery_info,
        "temperatures": temperatures,
        "fans": fans,
    }


def collect_top_processes(limit: int = 10) -> list[dict]:
    """Return top running processes sorted by memory/CPU usage."""
    procs = []
    for proc in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
        try:
            info = proc.info
            procs.append(
                {
                    "pid": info.get("pid"),
                    "name": info.get("name") or "unknown",
                    "cpu_percent": round(info.get("cpu_percent") or 0.0, 1),
                    "memory_percent": round(info.get("memory_percent") or 0.0, 2),
                }
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    procs.sort(key=lambda p: (p["memory_percent"], p["cpu_percent"]), reverse=True)
    return procs[:limit]
