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

_reader := Cpp_processor;

// 8. Test C++ Structs & Member Access
# say("example 8");
struct Point {
    int x;
    int y;
};

Point p1;
p1.x = 12;
p1.y = 18;
p1.y += 5;

Point p2 = { 10, 20 };
int dist_sum = p1.x + p1.y + p2.x + p2.y;

# say("C++ struct member sum (expected 65):");
# say(dist_sum);

_reader := Cpp_processor;

// 9. Test C++ & Python-Style String Operations
# say("example 9");
string greeting = "Hello";
string target = "World";
string full_msg = greeting + ", " + target + "!";
full_msg[0] = 'J';

int msg_len = len(full_msg);
string sub_word = substr(full_msg, 7, 5);

# say("Modified greeting (expected Jello, World!):");
# say(full_msg);
# say("String length (expected 13):");
# say(msg_len);
# say("Substring (expected World):");
# say(sub_word);

_reader := Cpp_processor;

// 10. Test OOP Class, Constructor, Inheritance & Methods (`this`)
# say("example 10");
class Counter {
public:
    int count;
    Counter(int start) { count = start; }
    void add(int step) { count += step; }
    int value() { return count; }
};

class DoubleCounter : Counter {
public:
    DoubleCounter(int start) { count = start; }
    void add_twice(int step) {
        count += step;
        count += step;
    }
};

DoubleCounter dc(10);
dc.add(5);
dc.add_twice(3);
int dc_val = dc.value();

# say("OOP class + inheritance result (expected 21):");
# say(dc_val);

// 11. Test Recursion, Default Arguments & Reference Parameters (`int&`)
# say("example 11");
int fib(int n) {
    if (n <= 1) { return n; }
    return fib(n - 1) + fib(n - 2);
}

void scale_and_offset(int& target, int factor, int offset = 5) {
    target = target * factor + offset;
}

int f7 = fib(7);
scale_and_offset(f7, 2);

# say("Recursion fib(7)=13 -> *2 + 5 (expected 31):");
# say(f7);

_reader := Cpp_processor;

// 12. Test Dynamic Heap Allocation (`new`, `new[]`, `->`, `delete`, `delete[]`)
# say("example 12");
int n_size = 4;
int* dyn_arr = new int[n_size];
for (int j = 0; j < n_size; j++) {
    dyn_arr[j] = (j + 1) * 10;
}
int dyn_sum = dyn_arr[0] + dyn_arr[1] + dyn_arr[2] + dyn_arr[3];
delete[] dyn_arr;

Counter* heap_c = new Counter(15);
heap_c->add(25);
int heap_c_val = heap_c->value();
delete heap_c;

# say("Dynamic new[] sum (expected 100):");
# say(dyn_sum);
# say("Dynamic new object method result (expected 40):");
# say(heap_c_val);
