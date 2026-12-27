_reader := Cpp_processor;

// 1. Test Pointers (& address-of and * dereference)
int val = 10;
int* ptr = &val;
*ptr = 25;

# say("Pointer test (expected 25):");
# say(val);

// 2. Test 1D Arrays and indexing
int arr[3];
arr[0] = 5;
arr[1] = 15;
arr[2] = 30;

int i = 0;
int total = 0;
while (i < 3) {
    total = total + arr[i];
    i = i + 1;
}

# say("Array sum test (expected 50):");
# say(total);

// 3. Test Pointer Arithmetic via Memory Address
int first_addr = &arr[0];
# say("Base address of arr:");
# say(first_addr);

// 4. Test C++ for-loop with break and continue (1 + 3 + 5 + 7 = 16)
int odd_sum = 0;
for (int n = 1; n <= 10; n = n + 1) {
    if (n == 9) {
        break;
    }
    if (n % 2 == 0) {
        continue;
    }
    odd_sum = odd_sum + n;
}

# say("Odd sum with break/continue (expected 16):");
# say(odd_sum);

// 5. Test Inline Assembly (_asm) modifying a C++ variable in memory
int counter = 41;
_asm {
    mov EAX, counter
    inc dword ptr [EAX]
}

# say("Inline _asm increment result (expected 42):");
# say(counter);

// 6. Test if / else branching on C++ memory values
int flag = 0;
if (counter > 40) {
    flag = 1;
} else {
    flag = 2;
}

# say("If/else branch result (expected 1):");
# say(flag);

_reader := Cpp_processor;

// 7. Test C++ Function Definition, Call & Shorthand Operators
# say("example 7");
int multiply_and_add(int a, int b) {
    int res = a * b;
    res += 10;
    return res;
}

int acc = 0;
for (int idx = 1; idx <= 3; idx++) {
    acc += idx;
}

int fn_out = multiply_and_add(acc, 5);

# say("C++ function + shorthand operators (expected 40):");
# say(fn_out);
