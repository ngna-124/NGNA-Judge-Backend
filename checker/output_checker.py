
def normalize_output(output):
    """
    Output-ийн илүүдэл whitespace-ийг цэгцлэх.
    Мөр хоорондын болон төгсгөлийн зайг үл тооцно.
    """
    if output is None:
        return ""

    return " ".join(output.split())


def check_output(actual_output, expected_output):
    """
    Оролцогчийн output-ийг expected output-той харьцуулна.
    Whitespace-ийг үл тооцож, бусад тэмдэгтийг яг харьцуулна.
    """

    if actual_output is None:
        actual_output = ""

    if expected_output is None:
        expected_output = ""

    actual = normalize_output(actual_output)
    expected = normalize_output(expected_output)

    if actual == expected:
        return {
            "accepted": True,
            "status": "AC",
            "message": "Correct answer"
        }

    return {
        "accepted": False,
        "status": "WA",
        "message": "Wrong answer",
        "expected": expected[:1000],
        "actual": actual[:1000]
    }
