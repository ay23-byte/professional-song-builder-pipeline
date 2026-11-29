"""Best-effort, dependency-free host capability inspection."""
from __future__ import annotations

import os
import platform
import shutil
import sys
from importlib.util import find_spec


def _total_memory_bytes() -> int | None:
    if sys.platform == "win32":
        try:
            import ctypes
            class MemoryStatusEx(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            status = MemoryStatusEx()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.ullTotalPhys)
        except (AttributeError, OSError, TypeError):
            return None
        return None
    try:
        return int(os.sysconf("SC_PAGE_SIZE")) * int(os.sysconf("SC_PHYS_PAGES"))
    except (AttributeError, OSError, TypeError, ValueError):
        return None


def _accelerator_status() -> dict:
    torch_installed = find_spec("torch") is not None
    directml_installed = find_spec("torch_directml") is not None
    cuda_available = None
    cuda_device_names: list[str] = []
    if torch_installed:
        try:
            import torch
            cuda_available = bool(torch.cuda.is_available())
            if cuda_available:
                cuda_device_names = [
                    torch.cuda.get_device_name(index)
                    for index in range(torch.cuda.device_count())
                ]
        except (ImportError, OSError, RuntimeError):
            cuda_available = None
    return {
        "torch_installed": torch_installed,
        "cuda_available": cuda_available,
        "cuda_device_names": cuda_device_names,
        "torch_directml_installed": directml_installed,
        "nvidia_smi_available": shutil.which("nvidia-smi") is not None,
        "intel_iris_xe_detected": None,
        "note": (
            "DirectML package presence does not prove a supported GPU is available. "
            "Intel Iris Xe is not reliably identified by this lightweight cross-platform check."
        ),
    }


def detect_host_profile() -> dict:
    """Collect safe local facts without downloading models or changing the system."""
    memory_bytes = _total_memory_bytes()
    return {
        "detection": "best-effort",
        "operating_system": platform.system() or "unknown",
        "os_release": platform.release() or "unknown",
        "machine": platform.machine() or "unknown",
        "processor": platform.processor() or "unknown",
        "logical_cpu_count": os.cpu_count(),
        "total_ram_gb": round(memory_bytes / (1024 ** 3), 2) if memory_bytes else None,
        "python_version": platform.python_version(),
        "accelerators": _accelerator_status(),
    }
