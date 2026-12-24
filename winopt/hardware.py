"""Varredura de hardware: CPU, RAM e GPU."""

import ctypes
import os
import subprocess


def scan_cpu():
    """Retorna (nucleos_fisicos, threads)."""
    try:
        threads = os.cpu_count() or 1
        return max(1, threads // 2), threads
    except Exception:
        return 4, 8


def _ram_total_bytes():
    class MEMORYSTATUSEX(ctypes.Structure):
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

    try:
        ms = MEMORYSTATUSEX()
        ms.dwLength = ctypes.sizeof(ms)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
        return ms.ullTotalPhys
    except Exception:
        return 0


def _ram_free_bytes():
    class MEMORYSTATUSEX(ctypes.Structure):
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

    try:
        ms = MEMORYSTATUSEX()
        ms.dwLength = ctypes.sizeof(ms)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
        return ms.ullAvailPhys
    except Exception:
        return 0


def scan_ram():
    """Retorna (total_gb, livre_gb)."""
    total = _ram_total_bytes()
    free = _ram_free_bytes()
    return round(total / (1024 ** 3), 1), round(free / (1024 ** 3), 1)


def _nvidia_smi():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
        )
        if out.returncode == 0:
            return [l.strip() for l in out.stdout.splitlines() if l.strip()]
    except Exception:
        pass
    return []


def scan_gpus():
    """Retorna lista de GPUs detectadas."""
    gpus = _nvidia_smi()
    if not gpus:
        try:
            out = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-CimInstance Win32_VideoController).Name"],
                capture_output=True, text=True, timeout=10,
            )
            if out.returncode == 0:
                gpus = [l.strip() for l in out.stdout.splitlines() if l.strip()]
        except Exception:
            pass
    return gpus


def scan():
    """Varredura completa. Retorna dict com hardware."""
    cores, threads = scan_cpu()
    ram_total, ram_free = scan_ram()
    return {
        "cpu_cores": cores,
        "cpu_threads": threads,
        "ram_total_gb": ram_total,
        "ram_free_gb": ram_free,
        "gpus": scan_gpus(),
    }
