
from engine.judge import judge_submission


NORMAL_CODE = """
#include <iostream>
using namespace std;

int main() {
    int a, b;
    cin >> a >> b;
    cout << a + b << endl;
    return 0;
}
"""


def run_test(name, source, testcases, expected_status, **kwargs):
    print(f"\n{'=' * 45}")
    print(f"TEST: {name}")
    print("=" * 45)

    result = judge_submission(
        source_code=source,
        testcases=testcases,
        **kwargs
    )

    print("STATUS:", result.get("status"))
    print("MESSAGE:", result.get("message"))
    print("RESULT:", result)

    passed = result.get("status") == expected_status

    print("TEST RESULT:", "PASSED" if passed else "FAILED")

    return passed


def main():

    tests = []

    # TEST 1: Accepted
    tests.append(run_test(
        "AC",
        NORMAL_CODE,
        [
            {"input": "10 20\n", "output": "30\n"},
            {"input": "100 200\n", "output": "300\n"}
        ],
        "AC"
    ))

    # TEST 2: Wrong Answer
    tests.append(run_test(
        "WA",
        NORMAL_CODE,
        [
            {"input": "10 20\n", "output": "40\n"}
        ],
        "WA"
    ))

    # TEST 3: Time Limit Exceeded
    tle_code = """
#include <iostream>
using namespace std;

int main() {
    while (true) {}
    return 0;
}
"""

    tests.append(run_test(
        "TLE",
        tle_code,
        [
            {"input": "", "output": ""}
        ],
        "TLE",
        time_limit=1.0
    ))

    # TEST 4: Memory Limit Exceeded
    # This test checks the runner's memory polling.
    mle_code = """
#include <iostream>
#include <vector>
using namespace std;

int main() {
    vector<int> a(100000000, 1);
    cout << a.size() << endl;
    return 0;
}
"""

    tests.append(run_test(
        "MLE",
        mle_code,
        [
            {"input": "", "output": "100000000\n"}
        ],
        "MLE",
        time_limit=5.0,
        memory_limit_mb=32
    ))

    # TEST 5: Runtime Error
    re_code = """
int main() {
    return 1;
}
"""

    tests.append(run_test(
        "RE",
        re_code,
        [
            {"input": "", "output": ""}
        ],
        "RE"
    ))

    # TEST 6: Compilation Error
    ce_code = """
#include <iostream>
int main() {
    this_is_invalid_cpp;
}
"""

    tests.append(run_test(
        "CE",
        ce_code,
        [
            {"input": "", "output": ""}
        ],
        "CE"
    ))

    print("\n" + "=" * 45)
    print("FINAL TEST SUMMARY")
    print("=" * 45)

    passed = sum(tests)
    total = len(tests)

    print(f"PASSED: {passed}/{total}")
    print(f"FAILED: {total - passed}/{total}")

    if passed == total:
        print("ALL TESTS PASSED!")
    else:
        print("SOME TESTS FAILED!")


if __name__ == "__main__":
    main()
