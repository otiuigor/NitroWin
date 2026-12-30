"""Varredura de hardware e métricas em tempo real: Windows 10/11, CPU, RAM e GPU."""

import ctypes
import os
import platform
import subprocess


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _run_ps(cmd, timeout=8):
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command", cmd],
            capture_output=True, text=True, timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:
        pass
    return ""


def is_admin():
    """Retorna True se o processo estiver rodando como Administrador."""
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def scan_os():
    """Detecta versão do Windows (10 ou 11) e build."""
    try:
        ver = platform.version()
        parts = ver.split(".")
        build = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else 0
        win_ver = "Windows 11" if build >= 22000 else "Windows 10"
        return {"name": win_ver, "build": build, "full": f"{win_ver} (Build {build})"}
    except Exception:
        return {"name": "Windows", "build": 0, "full": "Windows 10/11"}


def scan_cpu():
    """Retorna (nome, nucleos_fisicos, threads)."""
    threads = os.cpu_count() or 4
    cores = max(1, threads // 2)
    name = "Processador"
    raw = _run_ps(
        "$c = Get-CimInstance Win32_Processor | Select-Object -First 1; "
        "\"$($c.Name)|$($c.NumberOfCores)|$($c.NumberOfLogicalProcessors)\""
    )
    if raw and "|" in raw:
        parts = raw.split("|")
        if len(parts) >= 3:
            name = parts[0].strip() or name
            if parts[1].strip().isdigit():
                cores = int(parts[1].strip())
            if parts[2].strip().isdigit():
                threads = int(parts[2].strip())
    return name, cores, threads


def get_ram_stats():
    """Retorna dict com total_gb, free_gb, used_gb, percent."""
    try:
        ms = _MEMORYSTATUSEX()
        ms.dwLength = ctypes.sizeof(ms)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
        total_gb = round(ms.ullTotalPhys / (1024 ** 3), 1)
        free_gb = round(ms.ullAvailPhys / (1024 ** 3), 1)
        used_gb = round(max(0.0, total_gb - free_gb), 1)
        return {
            "total_gb": total_gb,
            "free_gb": free_gb,
            "used_gb": used_gb,
            "percent": int(ms.dwMemoryLoad),
        }
    except Exception:
        return {"total_gb": 0.0, "free_gb": 0.0, "used_gb": 0.0, "percent": 0}


def scan_ram():
    """Compatibilidade: retorna (total_gb, livre_gb)."""
    s = get_ram_stats()
    return s["total_gb"], s["free_gb"]


def _nvidia_smi():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if out.returncode == 0:
            return [l.strip() for l in out.stdout.splitlines() if l.strip()]
    except Exception:
        pass
    return []


def get_gpu_live_stats():
    """Retorna telemetria em tempo real da GPU NVIDIA (uso %, VRAM usada/total MB, temp °C)."""
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=4,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if out.returncode == 0 and out.stdout.strip():
            parts = [p.strip() for p in out.stdout.splitlines()[0].split(",")]
            if len(parts) >= 4:
                return {
                    "gpu_util": int(parts[0]),
                    "vram_used_mb": int(parts[1]),
                    "vram_total_mb": int(parts[2]),
                    "gpu_temp_c": int(parts[3]),
                }
    except Exception:
        pass
    return None


def scan_gpus():
    """Retorna lista de GPUs detectadas."""
    gpus = _nvidia_smi()
    if not gpus:
        raw = _run_ps("(Get-CimInstance Win32_VideoController).Name")
        if raw:
            gpus = [l.strip() for l in raw.splitlines() if l.strip()]
    return gpus


def scan():
    """Varredura completa. Retorna dict com hardware e sistema."""
    cpu_name, cores, threads = scan_cpu()
    ram = get_ram_stats()
    os_info = scan_os()
    return {
        "os_name": os_info["name"],
        "os_build": os_info["build"],
        "os_full": os_info["full"],
        "is_admin": is_admin(),
        "cpu_name": cpu_name,
        "cpu_cores": cores,
        "cpu_threads": threads,
        "ram_total_gb": ram["total_gb"],
        "ram_free_gb": ram["free_gb"],
        "ram_used_gb": ram["used_gb"],
        "ram_percent": ram["percent"],
        "gpus": scan_gpus(),
    }
