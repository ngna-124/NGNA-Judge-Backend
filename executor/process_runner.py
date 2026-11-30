import os
import sys
import subprocess
import time
import threading
from pathlib import Path

MSYS2_PATHS = [
    r"D:\2018\2018\ucrt64\bin",
    r"D:\2018\2018\usr\bin"
]

MB = 1024 * 1024

# Platform-specific memory monitoring setup
if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    PROCESS_QUERY_INFORMATION = 0x0400
    PROCESS_VM_READ = 0x0010

    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [
            ("cb", wintypes.DWORD),
            ("PageFaultCount", wintypes.DWORD),
            ("PeakWorkingSetSize", ctypes.c_size_t),
            ("WorkingSetSize", ctypes.c_size_t),
            ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPagedPoolUsage", ctypes.c_size_t),
            ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
            ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
            ("PagefileUsage", ctypes.c_size_t),
            ("PeakPagefileUsage", ctypes.c_size_t),
        ]

    try:
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        psapi = ctypes.WinDLL("psapi", use_last_error=True)
        
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESS_MEMORY_COUNTERS), wintypes.DWORD]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    except Exception:
        kernel32 = None
        psapi = None
else:
    import psutil
    kernel32 = None
    psapi = None


def get_memory_bytes(process, process_handle):
    if sys.platform == "win32":
        if not psapi or not process_handle:
            return 0
        counters = PROCESS_MEMORY_COUNTERS()
        counters.cb = ctypes.sizeof(counters)
        success = psapi.GetProcessMemoryInfo(
            process_handle,
            ctypes.byref(counters),
            counters.cb
        )
        if not success:
            return None
        return counters.PeakWorkingSetSize
    else:
        try:
            p = psutil.Process(process.pid)
            mem_info = p.memory_info()
            return mem_info.rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return None


def run_program(
    executable,
    input_data="",
    time_limit=2.0,
    memory_limit_mb=None,
    work_dir=None
):
    start_time = time.perf_counter()

    executable = Path(executable).resolve()

    if not executable.is_file():
        return {
            "status": "RE",
            "message": "Executable not found",
            "stdout": "",
            "stderr": "",
            "time": 0,
            "memory_used": 0,
            "returncode": None
        }

    if time_limit <= 0:
        return {
            "status": "RE",
            "message": "Invalid time limit",
            "stdout": "",
            "stderr": "",
            "time": 0,
            "memory_used": 0,
            "returncode": None
        }

    if memory_limit_mb is not None and memory_limit_mb <= 0:
        return {
            "status": "RE",
            "message": "Invalid memory limit",
            "stdout": "",
            "stderr": "",
            "time": 0,
            "memory_used": 0,
            "returncode": None
        }

    env = os.environ.copy()

    env["PATH"] = (
        os.pathsep.join(MSYS2_PATHS)
        + os.pathsep
        + env.get("PATH", "")
    )

    process = None
    process_handle = None

    stop_monitor = threading.Event()
    memory_exceeded = threading.Event()

    peak_memory = [0]

    stdout = ""
    stderr = ""
    timed_out = False

    try:
        process = subprocess.Popen(
            [str(executable)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=work_dir or executable.parent,
            env=env,
            shell=False,
            encoding="utf-8",
            errors="replace"
        )

        if sys.platform == "win32" and kernel32:
            process_handle = kernel32.OpenProcess(
                PROCESS_QUERY_INFORMATION | PROCESS_VM_READ,
                False,
                process.pid
            )

        def monitor_memory():
            while not stop_monitor.is_set():
                if process.poll() is not None:
                    break

                memory_bytes = get_memory_bytes(process, process_handle)

                if memory_bytes is not None:
                    peak_memory[0] = max(
                        peak_memory[0],
                        memory_bytes
                    )

                    if (
                        memory_limit_mb is not None
                        and peak_memory[0] > memory_limit_mb * MB
                    ):
                        memory_exceeded.set()

                        try:
                            process.kill()
                        except OSError:
                            pass

                        break

                stop_monitor.wait(0.005)

        monitor_thread = threading.Thread(
            target=monitor_memory,
            daemon=True
        )

        monitor_thread.start()

        try:
            stdout, stderr = process.communicate(
                input=input_data,
                timeout=time_limit
            )

        except subprocess.TimeoutExpired:
            timed_out = True

            try:
                process.kill()
            except OSError:
                pass

            stdout, stderr = process.communicate()

        finally:
            stop_monitor.set()
            monitor_thread.join()

        elapsed = time.perf_counter() - start_time

        memory_used = round(
            peak_memory[0] / MB,
            3
        )

        if memory_exceeded.is_set():
            status = "MLE"

        elif timed_out:
            status = "TLE"

        elif process.returncode != 0:
            status = "RE"

        else:
            status = "OK"

        return {
            "status": status,
            "stdout": stdout or "",
            "stderr": stderr or "",
            "time": round(elapsed, 6),
            "memory_used": memory_used,
            "returncode": process.returncode
        }

    except Exception as error:
        if process is not None and process.poll() is None:
            try:
                process.kill()
                process.communicate()
            except OSError:
                pass

        return {
            "status": "RE",
            "message": str(error),
            "stdout": stdout or "",
            "stderr": stderr or "",
            "time": round(
                time.perf_counter() - start_time,
                6
            ),
            "memory_used": round(
                peak_memory[0] / MB,
                3
            ),
            "returncode": (
                process.returncode
                if process is not None
                else None
            )
        }

    finally:
        stop_monitor.set()

        if process_handle and sys.platform == "win32" and kernel32:
            try:
                kernel32.CloseHandle(process_handle)
            except Exception:
                pass
