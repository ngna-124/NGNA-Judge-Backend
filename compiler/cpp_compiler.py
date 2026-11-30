import os
import sys
import subprocess
from pathlib import Path

# Windows дээр локал тест хийхэд зориулсан MSYS2 зам (Render/Linux дээр автоматаар алгасагдана)
MSYS2_PATHS = [
    r"D:\2018\2018\ucrt64\bin",
    r"D:\2018\2018\usr\bin"
]

def compile_cpp(source_code, work_dir):
    """
    C++ эх кодыг өгөгдсөн ажлын хавтсанд (work_dir) файл болгон бичиж хөрвүүлнэ.
    Амжилттай бол гүйцэтгэгч файлын замийг, амжилтгүй бол алдааны мессежийг (stderr) буцаана.
    """
    work_dir = Path(work_dir)
    source_file = work_dir / "solution.cpp"
    
    # Үйлдлийн системээс хамаарч файлын өргөтгөлийг тодорхойлох
    exe_ext = ".exe" if sys.platform == "win32" else ""
    executable_file = work_dir / f"solution{exe_ext}"

    # Кодыг файлд бичих
    try:
        source_file.write_text(source_code, encoding="utf-8")
    except Exception as e:
        return {
            "success": False,
            "stderr": f"Failed to write source file: {str(e)}"
        }

    # Орчны хувьсагчийг бэлтгэх (Windows дээр g++ олох зорилгоор)
    env = os.environ.copy()
    if sys.platform == "win32":
        existing_path = env.get("PATH", "")
        env["PATH"] = os.pathsep.join(MSYS2_PATHS) + os.pathsep + existing_path

    # Хөрвүүлэх команд (-std=c++20 стандартыг дэмжихээр тохируулав)
    cmd = [
        "g++",
        str(source_file),
        "-o",
        str(executable_file),
        "-O2",
        "-std=c++20"
    ]

    try:
        result = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            env=env
        )

        # Хөрвүүлэлтийн явцад алдаа гарсан эсэхийг шалгах
        if result.returncode != 0:
            error_output = result.stderr.strip()
            return {
                "success": False,
                "stderr": error_output if error_output else "Unknown compilation error occurred."
            }

        # Файл үүссэн эсэхийг баталгаажуулах
        if not executable_file.is_file():
            return {
                "success": False,
                "stderr": "Compilation completed but executable file was not generated."
            }

        return {
            "success": True,
            "executable": str(executable_file)
        }

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "stderr": "Compilation timed out (exceeded 15 seconds)."
        }
    except Exception as e:
        return {
            "success": False,
            "stderr": f"Compilation execution error: {str(e)}"
        }
