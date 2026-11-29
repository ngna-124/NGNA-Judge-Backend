from executor.process_runner import run_program

executable = "sandbox/test_compile/main.exe"

# Test 1: Normal execution
result = run_program(
    executable=executable,
    input_data="10 20\n",
    time_limit=2
)

print("TEST 1: NORMAL")
print(result)

# Test 2: Wrong input format
result = run_program(
    executable=executable,
    input_data="100 200\n",
    time_limit=2
)

print("\nTEST 2: SECOND INPUT")
print(result)