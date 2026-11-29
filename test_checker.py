
from checker.output_checker import check_output


# Test 1: Зөв хариу
result1 = check_output(
    "30\n",
    "30"
)

print("TEST 1:", result1)


# Test 2: Илүүдэл зайтай зөв хариу
result2 = check_output(
    "  30   \n",
    "30"
)

print("TEST 2:", result2)


# Test 3: Буруу хариу
result3 = check_output(
    "40",
    "30"
)

print("TEST 3:", result3)


# Test 4: Олон тооны хариу
result4 = check_output(
    "1 2 3\n4 5",
    "1 2 3 4 5"
)

print("TEST 4:", result4)
