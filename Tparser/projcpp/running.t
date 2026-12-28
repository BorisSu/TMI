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

_reader := Cpp_processor;

// 13. Test Function Pointers & Higher-Order Callbacks
# say("example 13");
int add_nums(int a, int b) { return a + b; }
int mul_nums(int a, int b) { return a * b; }

int apply_op(int x, int y, int (*cb)(int, int)) {
    return cb(x, y);
}

int (*op)(int, int) = add_nums;
int r1 = op(6, 7);
op = &mul_nums;
int r2 = (*op)(6, 7);
int r3 = apply_op(4, 9, mul_nums);

# say("Function pointer direct call 6+7 (expected 13):");
# say(r1);
# say("Function pointer deref call 6*7 (expected 42):");
# say(r2);
# say("Callback apply_op(4, 9, mul_nums) (expected 36):");
# say(r3);

_reader := Cpp_processor;

// 14. Dynamic Array Bubble Sort with Function Pointer Comparator & Reference Swap
# say("example 14");
void swap_ints(int& x, int& y) {
    int tmp = x;
    x = y;
    y = tmp;
}

int cmp_asc(int a, int b) {
    if (a > b) { return 1; }
    return 0;
}

int cmp_desc(int a, int b) {
    if (a < b) { return 1; }
    return 0;
}

int* nums = new int[4];
nums[0] = 40;
nums[1] = 10;
nums[2] = 30;
nums[3] = 20;

int (*cmp)(int, int) = cmp_asc;
for (int pass = 0; pass < 3; pass++) {
    for (int idx = 0; idx < 3 - pass; idx++) {
        int left_v = nums[idx];
        int right_v = nums[idx + 1];
        if (cmp(left_v, right_v) == 1) {
            nums[idx] = right_v;
            nums[idx + 1] = left_v;
        }
    }
}
int sorted_first = nums[0];
int sorted_last = nums[3];
delete[] nums;

# say("Sorted ascending first (expected 10):");
# say(sorted_first);
# say("Sorted ascending last (expected 40):");
# say(sorted_last);

// 15. Recursive Binary Search + String Report Formatting
# say("example 15");
int binary_search(int* data, int low, int high, int target) {
    if (low > high) { return -1; }
    int mid = (low + high) / 2;
    int val = data[mid];
    if (val == target) { return mid; }
    if (val > target) {
        return binary_search(data, low, mid - 1, target);
    }
    return binary_search(data, mid + 1, high, target);
}

int* sorted_arr = new int[5];
sorted_arr[0] = 5;
sorted_arr[1] = 12;
sorted_arr[2] = 23;
sorted_arr[3] = 38;
sorted_arr[4] = 50;

int found_idx = binary_search(sorted_arr, 0, 4, 38);
delete[] sorted_arr;

string label = "Status: FOUND_OK";
string code = substr(label, 8, 5);
string report = code + " at index";

# say("Recursive binary search index for 38 (expected 3):");
# say(found_idx);
# say("Formatted search report (expected FOUND at index):");
# say(report);

// 16. OOP Class Inheritance + Heap Allocation (`new` / `->` / `delete`)
# say("example 16");
class Account {
public:
    int balance;
    Account(int initial) { balance = initial; }
    void deposit(int amount) { balance += amount; }
    void withdraw(int amount) { balance -= amount; }
    int get_balance() { return balance; }
};

class SavingsAccount : Account {
public:
    int bonus;
    SavingsAccount(int initial, int b) {
        balance = initial;
        bonus = b;
    }
    void apply_bonus() {
        balance += bonus;
    }
};

SavingsAccount* acc_ptr = new SavingsAccount(100, 15);
acc_ptr->deposit(50);
acc_ptr->apply_bonus();
acc_ptr->withdraw(25);
int final_bal = acc_ptr->get_balance();
delete acc_ptr;

# say("Heap SavingsAccount balance (expected 140):");
# say(final_bal);

_reader := Cpp_processor;

// 17. Test Runtime File Scope & `using` Module Execution
# say("example 17");
using math_lib;

int mod_call_res = add_offset(25);
int mod_field_val = math_lib.base_offset;

# say("Imported function add_offset(25) (expected 125):");
# say(mod_call_res);
# say("File-qualified variable math_lib.base_offset (expected 100):");
# say(mod_field_val);

_reader := Cpp_processor;

// 18. Test `switch / case / default` (with fall-through) & `do ... while`
# say("example 18");
int code_in = 2;
int sw_out = 0;
switch (code_in) {
    case 1:
        sw_out = 10;
        break;
    case 2:
        sw_out += 20;
    case 3:
        sw_out += 5;
        break;
    default:
        sw_out = -1;
}

int dw_count = 0;
do {
    dw_count++;
} while (dw_count < 4);

# say("Switch with fall-through 20+5 (expected 25):");
# say(sw_out);
# say("Do-while count (expected 4):");
# say(dw_count);

_reader := Cpp_processor;

// 19. Test File I/O (`file_write`, `file_append`, `file_read`, `file_exists`, `file_delete`)
# say("example 19");
string tmp_file = "_tparser_io_test.txt";
file_write(tmp_file, "Line 1: TMI");
file_append(tmp_file, " | Line 2: C++");

string loaded_txt = file_read(tmp_file);
int loaded_len = len(loaded_txt);
file_delete(tmp_file);

# say("Read back from file (expected Line 1: TMI | Line 2: C++):");
# say(loaded_txt);
# say("Loaded file length (expected 25):");
# say(loaded_len);

_reader := Cpp_processor;

// 20. Test Dynamic Collections (`list`, `dict`, `append`, `for (x in items)`)
# say("example 20");
list items = [10, 20, 30];
append(items, 40);
int list_total = 0;
for (int x in items) {
    list_total += x;
}

dict scores = dict();
scores["alice"] = 95;
scores["bob"] = 88;
int alice_score = scores["alice"];
int dict_len = len(scores);

# say("Dynamic list for-in sum 10+20+30+40 (expected 100):");
# say(list_total);
# say("Dict lookup scores['alice'] (expected 95):");
# say(alice_score);
# say("Dict size (expected 2):");
# say(dict_len);

_reader := Cpp_processor;

// 21. Test Exception Handling (`try`, `catch`, `throw`)
# say("example 21");
int safe_divide(int a, int b) {
    if (b == 0) {
        throw 404;
    }
    return a / b;
}

int caught_code = 0;
int ok_div = 0;
try {
    ok_div = safe_divide(84, 2);
    ok_div = safe_divide(10, 0);
} catch (int err) {
    caught_code = err;
}

# say("Successful division before throw (expected 42):");
# say(ok_div);
# say("Caught exception code from safe_divide(10, 0) (expected 404):");
# say(caught_code);

_reader := Cpp_processor;

// 22. Test Operator Overloading (`operator+`, `operator==`) & Destructors (`~ClassName()`)
# say("example 22");
int destroyed_count = 0;

class Vec2 {
public:
    int x;
    int y;
    Vec2(int vx, int vy) {
        x = vx;
        y = vy;
    }
    ~Vec2() {
        destroyed_count++;
    }
    Vec2 operator+(Vec2 other) {
        Vec2 res(x + other.x, y + other.y);
        return res;
    }
    bool operator==(Vec2 other) {
        return (x == other.x) && (y == other.y);
    }
};

Vec2 v1(3, 4);
Vec2 v2(7, 11);
Vec2 v3 = v1 + v2;
Vec2 v_expected(10, 15);

int vec_eq = 0;
if (v3 == v_expected) {
    vec_eq = 1;
}

Vec2* heap_v = new Vec2(1, 2);
delete heap_v;

# say("Overloaded v1 + v2 -> v3.x + v3.y (expected 25):");
# say(v3.x + v3.y);
# say("Overloaded v3 == v_expected (expected 1):");
# say(vec_eq);
# say("Destructor call count after delete heap_v (expected 1):");
# say(destroyed_count);

int lex_captured = 0;
_reader := Programmer;

// 23. Test User-Defined Language T `lexer` Execution (`lex.<name>` & Direct Visible Call)
# say("example 23");
using lexicals;
sentence kv_pair {
    lexicals.identifier key;
    ":";
    lexicals.int_literal val;
};
lexer parse_kv(sentence kv_pair item) {
    # lex_captured = item.val;
    # say(item.key);
};

# lex.parse_kv("score:88");
# lex.parse_kv("bonus:12");
# say("Captured lexer value (expected 12):");
# say(lex_captured);

_reader := Cpp_processor;
int calc_reg = 0;
_reader := Programmer;

// 24. Test Custom Communicator (`Calc_processor`) Mid-File Context Switching
# say("example 24");
communicator Calc_processor;

Calc_processor::{
    using lexicals;
    sentence add_cmd {
        "ADD";
        lexicals.blanks;
        lexicals.int_literal a;
        ",";
        lexicals.blanks;
        lexicals.int_literal b;
        ";";
    };
    sentence mul_cmd {
        "MUL";
        lexicals.blanks;
        lexicals.int_literal a;
        ",";
        lexicals.blanks;
        lexicals.int_literal b;
        ";";
    };
    lexer implicit run_add(sentence add_cmd cmd) {
        # calc_reg = cmd.a + cmd.b;
    };
    lexer implicit run_mul(sentence mul_cmd cmd) {
        # calc_reg = cmd.a * cmd.b;
    };
};

_reader := Calc_processor;
ADD 15, 27;
_reader := Programmer;
# say("Calc_processor ADD 15, 27 (expected 42):");
# say(calc_reg);

_reader := Calc_processor;
MUL 6, 7;
_reader := Programmer;
# say("Calc_processor MUL 6, 7 (expected 42):");
# say(calc_reg);

_reader := Cpp_processor;
string emitted_asm = "";
int arg_count = 0;

_reader := Programmer;

// 25. Test ParseNode & typeof Reflection for Semantic AST Translation
# say("example 25");
proc lower_node_to_asm(entity ast_node) {
    string rname = node_rule(ast_node);
    if (rname == "add_cmd") {
        emitted_asm = "MOV EAX, " + node_text(get_field(ast_node, "a")) + "; ADD EAX, " + node_text(get_field(ast_node, "b")) + ";";
        arg_count = len(node_children(ast_node));
    }
    if (rname == "mul_cmd") {
        emitted_asm = "MOV EAX, " + node_text(get_field(ast_node, "a")) + "; IMUL EAX, " + node_text(get_field(ast_node, "b")) + ";";
    }
};

communicator AsmEmitter_processor;
AsmEmitter_processor::{
    using lexicals;
    using Calc_processor;
    lexer implicit emit_add(sentence add_cmd cmd) {
        # lower_node_to_asm(cmd);
    };
    lexer implicit emit_mul(sentence mul_cmd cmd) {
        # lower_node_to_asm(cmd);
    };
};

_reader := AsmEmitter_processor;
_writer := Asm_processor;
ADD 10, 32;
_reader := Programmer;
# say("Lowered x86 asm (expected MOV EAX, 10; ADD EAX, 32;):");
# say(emitted_asm);
# say("AST child count (expected 7):");
# say(arg_count);

_reader := Cpp_processor;
string synthesized_py = "";

_reader := Programmer;

// 26. Test Declarative Semantic Synthesis (`Calc_processor` -> `PyEmitter_processor`)
# say("example 26");
communicator PyEmitter_processor;

Calc_processor::{
    lexer implicit sem_src_add(sentence add_cmd cmd) {
        # semantics("sem_add");
    };
    lexer implicit sem_src_mul(sentence mul_cmd cmd) {
        # semantics("sem_mul");
    };
};

PyEmitter_processor::{
    lexer emit_py_add(entity cmd) {
        # semantics("sem_add");
        # return "res = " + node_text(get_field(cmd, "a")) + " + " + node_text(get_field(cmd, "b"));
    };
    lexer emit_py_mul(entity cmd) {
        # semantics("sem_mul");
        # return "res = " + node_text(get_field(cmd, "a")) + " * " + node_text(get_field(cmd, "b"));
    };
};

string synthesized_py;
# synthesized_py = translate("ADD 15, 27; MUL 6, 7;", "Calc_processor", "PyEmitter_processor");
# say("Synthesized Python from Calc_processor semantics:");
# say(synthesized_py);

_reader := Cpp_processor;
int t_out_sum = 0;
int t_causal_res = 0;

_reader := Programmer;

// 27. Test Native Language T Semantics (`out` params, `=>` return, `.{ ... }` field blocks)
# say("example 27");
class Box2D {
    int w;
    int h;
};

proc compute_area(int width, int height, out int area_out) {
    area_out = width * height;
};

proc double_val(int x) {
    => x * 2;
};

Box2D my_box;
my_box.{
    w = 6;
    h = 7;
};

# compute_area(my_box.w, my_box.h, t_out_sum);
int t_causal_res;
# t_causal_res = double_val(21);
# say("Native T out parameter area 6*7 (expected 42):");
# say(t_out_sum);
# say("Native T => return 21*2 (expected 42):");
# say(t_causal_res);

_reader := Cpp_processor;
string py_to_t_code = "";

_reader := Programmer;

// 28. Test Python -> Language T Semantic Translation (`Python_processor` -> `TEmitter_processor`)
using pythonProcessor;
# say("example 28");
_reader := Cpp_processor;
string py_src = "def calc_total(a, b):\n    return a * b + 10\nres = calc_total(4, 8)\nprint(res)\n";
_reader := Programmer;
string py_to_t_code;
# py_to_t_code = translate(py_src, "Python_processor", "TEmitter_processor");
# say("Synthesized Language T from Python:");
# say(py_to_t_code);

// 29. Test Python -> C++ Semantic Translation (`Python_processor` -> `CppEmitter_processor`)
# say("example 29");
communicator CppEmitter_processor;

CppEmitter_processor::{
    lexer emit_cpp_fn(entity s) {
        # semantics("sem_py_def");
        string body_c = translate(node_text(get_field(s, "body")), "Python_processor", "CppEmitter_processor");
        # return "int " + node_text(get_field(s, "fname")) + "(" + node_text(get_field(s, "params")) + ") { " + body_c + " }";
    };
    lexer emit_cpp_ret(entity s) {
        # semantics("sem_py_return");
        # return "return " + node_text(get_field(s, "expr")) + ";";
    };
    lexer emit_cpp_var(entity s) {
        # semantics("sem_py_assign");
        # return "int " + node_text(get_field(s, "vname")) + " = " + node_text(get_field(s, "expr")) + ";";
    };
    lexer emit_cpp_printf(entity s) {
        # semantics("sem_py_call");
        # return "printf(\"%d\\n\", " + node_text(get_field(s, "args")) + ");";
    };
};

string py_to_cpp_code;
# py_to_cpp_code = translate(py_src, "Python_processor", "CppEmitter_processor");
# say("Synthesized C++ from the same Python source:");
# say(py_to_cpp_code);

// 30. Pure Specification-Driven Conversion of Complete `test_regression.py` -> `_generated_regression.t` (opt-in via `--gen-regression`)
using pythonProcessor;
using pythonStdlib;
# say("example 30");
# file_delete("_generated_regression.t");
# if (has_arg("--gen-regression")) {
    # string raw_py_reg = file_read("test_regression.py");
    # string gen_t_reg = translate(raw_py_reg, "Python_processor", "TEmitter_processor");
    # file_write("_generated_regression.t", "using pythonStdlib;\n" + gen_t_reg);
}
# say("Converted complete test_regression.py to _generated_regression.t");
