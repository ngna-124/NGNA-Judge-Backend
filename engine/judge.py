import tempfile
import time
from pathlib import Path

from compiler.cpp_compiler import compile_cpp
from executor.process_runner import run_program
from checker.output_checker import check_output


def judge_submission(
    source_code,
    subtasks,
    time_limit=2.0,
    memory_limit_mb=None
):
    """
    Subtask-based Judge Engine:
    subtasks format: [
        {
            "subtask_id": 1,
            "points": 30,
            "testcases": [
                {"input": "...", "output": "..."},
                ...
            ]
        },
        ...
    ]
    """

    # 1. Validate source code
    if not isinstance(source_code, str) or not source_code.strip():
        return {
            "status": "CE",
            "message": "Source code is empty",
            "total_score": 0,
            "subtask_results": []
        }

    # 2. Validate limits & structure
    if time_limit <= 0 or (memory_limit_mb is not None and memory_limit_mb <= 0):
        return {
            "status": "ERROR",
            "message": "Invalid time or memory limits",
            "total_score": 0,
            "subtask_results": []
        }

    if not isinstance(subtasks, (list, tuple)) or not subtasks:
        return {
            "status": "ERROR",
            "message": "No subtasks available",
            "total_score": 0,
            "subtask_results": []
        }

    sandbox_dir = Path("sandbox").resolve()
    sandbox_dir.mkdir(parents=True, exist_ok=True)

    # 3. Create isolated working directory
    with tempfile.TemporaryDirectory(
        prefix="submission_",
        dir=sandbox_dir
    ) as temp_dir:

        work_dir = Path(temp_dir)

        # 4. Compile source code
        try:
            compile_result = compile_cpp(source_code, work_dir)
        except Exception as error:
            return {
                "status": "CE",
                "message": "Compilation failed",
                "compile_error": str(error),
                "total_score": 0,
                "subtask_results": []
            }

        if not compile_result.get("success"):
            return {
                "status": "CE",
                "message": "Compilation Error",
                "compile_error": compile_result.get("stderr", ""),
                "total_score": 0,
                "subtask_results": []
            }

        executable = compile_result.get("executable")
        if not executable or not Path(executable).is_file():
            return {
                "status": "CE",
                "message": "Compiled executable not found",
                "total_score": 0,
                "subtask_results": []
            }

        total_score = 0
        max_execution_time = 0.0
        max_memory_used = 0.0
        subtask_results = []
        overall_status = "AC"

        # 5. Process each Subtask
        for st_index, subtask in enumerate(subtasks, start=1):
            st_id = subtask.get("subtask_id", st_index)
            st_points = subtask.get("points", 0)
            testcases = subtask.get("testcases", [])

            st_passed = True
            st_status = "AC"
            st_details = []

            for tc_index, testcase in enumerate(testcases, start=1):
                try:
                    execution = run_program(
                        executable=executable,
                        input_data=testcase["input"],
                        time_limit=time_limit,
                        memory_limit_mb=memory_limit_mb,
                        work_dir=work_dir
                    )
                except Exception as error:
                    st_passed = False
                    st_status = "RE"
                    st_details.append({
                        "testcase": tc_index,
                        "status": "RE",
                        "message": str(error)
                    })
                    break

                ex_time = execution.get("time", 0.0)
                mem_used = execution.get("memory_used", 0.0)

                max_execution_time = max(max_execution_time, ex_time)
                max_memory_used = max(max_memory_used, mem_used)

                ex_status = execution.get("status")

                # Handle execution errors (TLE, MLE, RE)
                if ex_status in ("TLE", "MLE", "RE"):
                    st_passed = False
                    st_status = ex_status
                    st_details.append({
                        "testcase": tc_index,
                        "status": ex_status,
                        "time": round(ex_time, 6),
                        "memory_used": round(mem_used, 3)
                    })
                    break

                # Compare output (WA check)
                check_result = check_output(
                    execution.get("stdout", ""),
                    testcase["output"]
                )

                if not check_result["accepted"]:
                    st_passed = False
                    st_status = "WA"
                    st_details.append({
                        "testcase": tc_index,
                        "status": "WA",
                        "time": round(ex_time, 6),
                        "memory_used": round(mem_used, 3),
                        "expected": check_result.get("expected"),
                        "actual": check_result.get("actual")
                    })
                    break

                st_details.append({
                    "testcase": tc_index,
                    "status": "AC",
                    "time": round(ex_time, 6),
                    "memory_used": round(mem_used, 3)
                })

            # Calculate subtask points
            earned_points = st_points if st_passed else 0
            total_score += earned_points

            if not st_passed and overall_status == "AC":
                overall_status = st_status

            subtask_results.append({
                "subtask_id": st_id,
                "passed": st_passed,
                "status": st_status,
                "earned_points": earned_points,
                "max_points": st_points,
                "testcase_results": st_details
            })

        return {
            "status": overall_status,
            "message": "Graded successfully",
            "total_score": total_score,
            "max_score": sum(st.get("points", 0) for st in subtasks),
            "total_execution_time": round(max_execution_time, 6),
            "memory_used": round(max_memory_used, 3),
            "subtask_results": subtask_results
        }
