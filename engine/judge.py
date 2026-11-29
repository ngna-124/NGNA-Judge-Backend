
import tempfile
import time
from pathlib import Path

from compiler.cpp_compiler import compile_cpp
from executor.process_runner import run_program
from checker.output_checker import check_output


def judge_submission(
    source_code,
    testcases,
    time_limit=2.0,
    memory_limit_mb=None
):
    """
    Compile -> Execute -> Check

    Testcase format:
    [
        {
            "input": "10 20\n",
            "output": "30\n"
        }
    ]
    """

    # 1. Validate source code
    if not isinstance(source_code, str) or not source_code.strip():
        return {
            "status": "CE",
            "message": "Source code is empty"
        }

    # 2. Validate limits
    if time_limit <= 0:
        return {
            "status": "ERROR",
            "message": "Invalid time limit"
        }

    if memory_limit_mb is not None and memory_limit_mb <= 0:
        return {
            "status": "ERROR",
            "message": "Invalid memory limit"
        }

    # 3. Validate testcases
    if not isinstance(testcases, (list, tuple)) or not testcases:
        return {
            "status": "ERROR",
            "message": "No testcases available"
        }

    for index, testcase in enumerate(testcases, start=1):

        if not isinstance(testcase, dict):
            return {
                "status": "ERROR",
                "message": f"Invalid testcase format at testcase {index}"
            }

        if not isinstance(testcase.get("input"), str):
            return {
                "status": "ERROR",
                "message": f"Invalid input at testcase {index}"
            }

        if not isinstance(testcase.get("output"), str):
            return {
                "status": "ERROR",
                "message": f"Invalid output at testcase {index}"
            }

    results = []

    total_execution_time = 0.0
    max_memory_used = 0.0

    sandbox_dir = Path("sandbox").resolve()
    sandbox_dir.mkdir(parents=True, exist_ok=True)

    # 4. Create isolated working directory
    with tempfile.TemporaryDirectory(
        prefix="submission_",
        dir=sandbox_dir
    ) as temp_dir:

        work_dir = Path(temp_dir)

        # 5. Compile source code
        try:
            compile_result = compile_cpp(
                source_code,
                work_dir
            )

        except Exception as error:
            return {
                "status": "CE",
                "message": "Compilation failed",
                "compile_error": str(error)
            }

        if not compile_result.get("success"):
            return {
                "status": "CE",
                "message": "Compilation Error",
                "compile_error": compile_result.get("stderr", "")
            }

        executable = compile_result.get("executable")

        if not executable or not Path(executable).is_file():
            return {
                "status": "CE",
                "message": "Compiled executable not found"
            }

        # 6. Execute each testcase
        for index, testcase in enumerate(testcases, start=1):

            try:
                execution = run_program(
                    executable=executable,
                    input_data=testcase["input"],
                    time_limit=time_limit,
                    memory_limit_mb=memory_limit_mb,
                    work_dir=work_dir
                )

            except Exception as error:
                return {
                    "status": "RE",
                    "message": "Execution failed",
                    "testcase": index,
                    "error": str(error),
                    "results": results
                }

            execution_time = execution.get("time", 0)
            memory_used = execution.get("memory_used", 0)

            total_execution_time += execution_time
            max_memory_used = max(max_memory_used, memory_used)

            execution_status = execution.get("status")

            # 7. Store execution result
            testcase_result = {
                "testcase": index,
                "status": execution_status,
                "time": execution_time,
                "memory_used": memory_used
            }

            results.append(testcase_result)

            # 8. Handle execution errors
            if execution_status in ("TLE", "MLE", "RE"):

                messages = {
                    "TLE": "Time Limit Exceeded",
                    "MLE": "Memory Limit Exceeded",
                    "RE": "Runtime Error"
                }

                return {
                    "status": execution_status,
                    "message": messages[execution_status],
                    "testcase": index,
                    "stderr": execution.get("stderr", ""),
                    "results": results,
                    "total_execution_time": round(
                        total_execution_time, 6
                    ),
                    "memory_used": max_memory_used
                }

            if execution_status != "OK":
                return {
                    "status": "RE",
                    "message": "Unknown execution status",
                    "testcase": index,
                    "results": results
                }

            # 9. Compare output
            check_result = check_output(
                execution.get("stdout", ""),
                testcase["output"]
            )

            testcase_result["status"] = check_result["status"]

            if not check_result["accepted"]:
                return {
                    "status": "WA",
                    "message": "Wrong Answer",
                    "testcase": index,
                    "expected": check_result.get("expected"),
                    "actual": check_result.get("actual"),
                    "results": results,
                    "total_execution_time": round(
                        total_execution_time, 6
                    ),
                    "memory_used": max_memory_used
                }

        # 10. All testcases passed
        return {
            "status": "AC",
            "message": "Accepted",
            "total_testcases": len(testcases),
            "passed_testcases": len(testcases),
            "results": results,
            "total_execution_time": round(
                total_execution_time, 6
            ),
            "memory_used": round(max_memory_used, 3)
        }
