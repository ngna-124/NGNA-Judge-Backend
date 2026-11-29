
from compiler.cpp_compiler import compile_cpp

source_code = """
#include <iostream>
using namespace std;

int main() {
    int a, b;
    cin >> a >> b;
    cout << a + b << endl;
    return 0;
}
"""

result = compile_cpp(
    source_code,
    "sandbox/test_compile"
)

print(result)

