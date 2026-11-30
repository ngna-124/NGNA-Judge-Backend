import os
import sys
import subprocess
from pathlib import Path

MSYS2_PATHS = [
    r"D:\2018\2018\ucrt64\bin",
    r"D:\2018\2018\usr\bin"
]

def compile_cpp(source_code, work_dir):
    """
    Compiles C++ source code inside the given working directory.
    Returns a dict with success status, executable path, or stderr.
    """
    work_dir = Path(work_dir)
    source_file = work_dir / "solution.cpp"
    
    # Determine executable extension based on OS
    exe_ext = ".exe" if sys.platform == "win32" else ""
    executable_file = work_dir / f"solution{exe_ext}"

    # Write source code to file
    try:
        source_file.write_text(source_code, encoding="utf-8")
    except Exception as e:
        return {
            "success": False,
            "stderr": f"Failed to write source file: {str(e)}"
        }

    env = os.environ.copy()
    if sys.platform == "win32":
        env["PATH"] = os.pathsep.join(MSYS2_PATHS) + os.pathsep + env.get("PATH", "")

    # Compile command
    cmd = [
        "g++",
        str(source_file),
        "-o",
        str(executable_file),
        "-O2",
        "-std=c++17"
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10
        )

        if result.returncode != 0:
            return {
                "success": False,
                "stderr": result.stderr
            }

        if not executable_file.is_file():
            return {
                "success": False,
                "stderr": "Compilation completed but executable was not generated."
            }

        return {
            "success": True,
            "executable": str(executable_file)
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "stderr": "Compilation timed out."
        }
    except Exception as e:
        return {
            "success": False,
            "stderr": f"Compilation error: {str(e)}"
        }
