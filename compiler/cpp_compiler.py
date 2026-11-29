
import os
import shutil
import subprocess
from pathlib import Path


def compile_cpp(source_code, work_dir):

    # 1. Source code хоосон эсэхийг шалгах
    if not source_code or not source_code.strip():
        return {
            "success": False,
            "error": "Empty source code"
        }

    # 2. Ажлын хавтас үүсгэх
    work_dir = Path(work_dir).resolve()
    work_dir.mkdir(parents=True, exist_ok=True)

    source_path = work_dir / "main.cpp"
    executable_path = work_dir / "main.exe"

    # 3. C++ кодыг файлд бичих
    source_path.write_text(
        source_code,
        encoding="utf-8"
    )

    # 4. Compiler олох
    compiler = (
        os.getenv("CXX_COMPILER")
        or shutil.which("g++")
        or r"D:\2018\2018\ucrt64\bin\g++.exe"
    )

    if not Path(compiler).is_file():
        return {
            "success": False,
            "error": "G++ compiler not found"
        }

    # 5. Windows PATH тохируулах
    env = os.environ.copy()

    msys2_paths = [
        r"D:\2018\2018\ucrt64\bin",
        r"D:\2018\2018\usr\bin"
    ]

    env["PATH"] = (
        ";".join(msys2_paths)
        + ";"
        + env.get("PATH", "")
    )

    # 6. Compile command
    command = [
        compiler,
        "-std=c++20",
        "-O2",
        "-Wall",
        "-Wextra",
        str(source_path),
        "-o",
        str(executable_path)
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=20,
            cwd=str(work_dir),
            env=env
        )

        # 7. Compile error
        if result.returncode != 0:
            return {
                "success": False,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "command": command
            }

        # 8. Compile амжилттай
        return {
            "success": True,
            "executable": str(executable_path),
            "stdout": result.stdout,
            "stderr": result.stderr
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "error": "Compiler timeout"
        }

    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }
