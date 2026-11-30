def check_output(actual_output, expected_output):
    """
    Compares the program's output with the expected testcase output.
    Trims trailing whitespaces and normalizes line endings.
    """
    if not isinstance(actual_output, str):
        actual_output = ""
    if not isinstance(expected_output, str):
        expected_output = ""

    # Normalize line endings (CRLF -> LF) and strip trailing spaces per line
    actual_lines = [line.rstrip() for line in actual_output.replace("\r\n", "\n").strip().split("\n")]
    expected_lines = [line.rstrip() for line in expected_output.replace("\r\n", "\n").strip().split("\n")]

    # Remove trailing empty lines if any
    while actual_lines and actual_lines[-1] == "":
        actual_lines.pop()
    while expected_lines and expected_lines[-1] == "":
        expected_lines.pop()

    is_accepted = (actual_lines == expected_lines)

    if is_accepted:
        return {
            "accepted": True,
            "status": "AC"
        }
    else:
        return {
            "accepted": False,
            "status": "WA",
            "expected": expected_output.strip(),
            "actual": actual_output.strip()
        }
