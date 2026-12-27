#!/usr/bin/env python3
"""
test_regression.py
Automated regression suite for Language T parser & C++ runtime.
Verifies:
  1. Runtime output of `projcpp --run` (loops, arrays, pointers, _asm, functions, structs)
  2. Static analysis of `projcpp` (0 errors, 0 warnings)
  3. Static analysis of `traslationExamples` (0 errors, 0 warnings)
  4. Intentional error/warning detection in `proj1`
"""

import subprocess
import sys


def run_cmd(args):
    res = subprocess.run([sys.executable, "main.py", *args], capture_output=True, text=True)
    if res.returncode != 0:
        raise AssertionError(f"Command {' '.join(args)} failed (exit {res.returncode}):\n{res.stderr}")
    return res.stdout


def test_projcpp_runtime():
    out = run_cmd(["projcpp", "--run"])
    expected_lines = [
        "[FILE: run-cpp-test.t]",
        "16",
        "4104",
        "120",
        "[FILE: running.t]",
        "25",
        "50",
        "4124",
        "16",
        "42",
        "1",
        "40",
        "65",
        "Jello, World!",
        "13",
        "World",
        "21",
        "31",
        "100",
        "40",
        "13",
        "42",
        "36",
        "10",
        "40",
        "3",
        "FOUND at index",
        "140",
        "125",
        "100",
        "25",
        "4",
        "Line 1: TMI | Line 2: C++",
        "25",
        "100",
        "95",
        "2",
        "42",
        "404",
        "25",
        "1",
        "1",
        "score",
        "bonus",
        "12",
        "42",
        "42",
        "MOV EAX, 10; ADD EAX, 32;",
        "7",
        "res = 15 + 27",
        "res = 6 * 7",
        "42",
        "42",
        "proc calc_total(entity a, entity b) {",
        "};",
        "=> a *b + 10;",
        "# res = calc_total (4, 8);",
        "# print(res);",
        "int calc_total(a, b) {  }",
        "return a *b + 10;",
        "int res = calc_total (4, 8);",
        "Converted complete test_regression.py to _generated_regression.t",
    ]
    lines = [line.strip() for line in out.splitlines()]
    pos = 0
    for expected in expected_lines:
        try:
            pos = lines.index(expected, pos) + 1
        except ValueError:
            raise AssertionError(f"Missing or out-of-order runtime output {expected!r}\nFull output:\n{out}")
    print("[PASS] projcpp --run (all 10 C++ runtime checks)")


def test_projcpp_static():
    out = run_cmd(["projcpp"])
    assert "errors:\n    no" in out, f"Unexpected errors in projcpp:\n{out}"
    assert "warnings:\n    no" in out, f"Unexpected warnings in projcpp:\n{out}"
    print("[PASS] projcpp static check (0 errors, 0 warnings)")


def test_translation_examples():
    out = run_cmd(["traslationExamples"])
    # Every file block should report no errors and no warnings
    file_count = out.count("--- FILE:")
    assert file_count > 0, "No files checked in traslationExamples"
    assert out.count("errors:\n    no") == file_count, f"Errors found in traslationExamples:\n{out}"
    assert out.count("warnings:\n    no") == file_count, f"Warnings found in traslationExamples:\n{out}"
    print(f"[PASS] traslationExamples static check ({file_count} files, 0 errors, 0 warnings)")


def test_proj1_diagnostics():
    out = run_cmd(["proj1"])
    expected_diags = [
        '(79,1): implicit lexer "lit_int" cannot be invoked directly (use "lex.lit_int(...)" or an implicit text phrase); SOURCE: "lit_int(raw_num);\t\t//wrong, lexers parameters exactly def..."',
        '(82,1): implicit lexer "lit_int" cannot be invoked directly (use "lex.lit_int(...)" or an implicit text phrase); SOURCE: "lit_int 32;\t\t\t\t//wrong, lexer name is not allowed"',
        '(83,1): implicit lexer "lit_int" cannot be invoked directly (use "lex.lit_int(...)" or an implicit text phrase); SOURCE: "lit_int xxx;\t\t\t\t//wrong, not digital constant"',
        '(84,1): implicit lexer "lit_int" cannot be invoked directly (use "lex.lit_int(...)" or an implicit text phrase); SOURCE: "lit_int (32);\t\t\t//wrong, functional notation is not allowed"',
        '(86,14): lex.lit_int: "xxx" is not a valid lexical/text constant; SOURCE: "lex.lit_int (xxx);\t\t\t//error, not digital constant"',
        '(90,10): lexer "lit0_int" failed at line 1, col 1 (expected digit) (input: \'xxx\'); SOURCE: "lit0_int xxx;\t\t\t//wrong"',
        '(91,10): lexer "lit0_int" failed at line 1, col 1 (expected digit) (input: \'(32)\'); SOURCE: "lit0_int (32);\t\t\t//wrong, functional notation is not allowed"',
        '(22,33): assoc "size(“M”)": type string incompatible with char; SOURCE: "Person(Peter)@cloth(Shirt)@size(“M”);  //error wrong type"',
        '(33,16): missing "," or ";" before "was" in sentence (expected "action, association, ..."); SOURCE: "I work()@start was during(rainfall); //error missing commas"',
        '(6,4): p3: called but not declared; SOURCE: "3@@p3(12.5);\t\t//error p3 not declared"',
        '(14,1): "name" used in association but not declared; SOURCE: "name@clothSize;\t\t//wrong name is in Peter scope"',
        '(14,6): "clothSize" used in association but not declared; SOURCE: "name@clothSize;\t\t//wrong name is in Peter scope"',
        '(17,1): unknownProc: called but not declared; SOURCE: "unknownProc(Peter);\t//error unknown procedure"',
        '(22,15): "cloth" is not a declared class/event in association; SOURCE: "Person(Peter)@cloth(Shirt)@size(“M”);  //error wrong type"',
        '(64,7): "a" used but not declared; SOURCE: "#inc a;          \t//error a not declared"',
        '(65,6): "a" used but not declared; SOURCE: "neg a;           \t//error a not declared"',
        '(70,3): "a" used but not declared; SOURCE: "#a++;                       \t//error a not declared"',
        '(74,3): "a" used but not declared; SOURCE: "#a++;            \t//error a not declared"',
        '(112,1): implicit lexer "call" cannot be invoked directly (use "lex.call(...)" or an implicit text phrase); SOURCE: "call(sample_call);\t\t//error"',
        '(143,8): number +: arg 1 type float vs formal int; SOURCE: "number+fl;\t\t//wrong type"',
        '(144,8): number +: arg 1 type float vs formal int; SOURCE: "number+1.0;\t\t//wrong type literal"',
        '(125,15): "foo": causal return target "unknown_event" not declared; SOURCE: "proc foo() => unknown_event(); //wrong name unknown_event..."',
        '(23,1): some_act[ ... ] is declaration syntax; use some_act@[ ... ] for associations; SOURCE: "some_act[ unlawful ];          //error wrong syntax for use"',
        '(26,23): @ not allowed in class declaration header (use [ ... ] for restrictions); SOURCE: "class BadMurder : Act @[ unlawful(this) ];   //error @ no..."',
    ]
    actual_diags = [line.strip() for line in out.splitlines() if line.startswith("    (") and "): " in line]
    missing = [d for d in expected_diags if d not in actual_diags]
    unexpected = [d for d in actual_diags if d not in expected_diags]
    assert not missing, "Missing expected diagnostics in proj1:\n" + "\n".join(missing)
    assert not unexpected, "New unexpected warnings/errors in proj1:\n" + "\n".join(unexpected)
    assert len(actual_diags) == len(expected_diags), f"Count mismatch: {len(actual_diags)} vs {len(expected_diags)}"
    print(f"[PASS] proj1 diagnostic checks (exact {len(expected_diags)} expected, 0 missing, 0 new)")



def test_generated_python_to_t_file():
    import os, shutil
    run_cmd(["projcpp", "--run", "--gen-regression"])
    assert os.path.exists("_generated_regression.t"), "_generated_regression.t was not generated"
    tmp_dir = "_tmp_gen_proj"
    os.makedirs(tmp_dir, exist_ok=True)
    try:
        shutil.copy(os.path.join("projcpp", "pythonStdlib.t"), os.path.join(tmp_dir, "pythonStdlib.t"))
        shutil.copy("_generated_regression.t", os.path.join(tmp_dir, "generated_regression.t"))
        out = run_cmd([tmp_dir, "--run"])
        for marker in (
            "[PASS] projcpp --run",
            "[PASS] projcpp static check",
            "[PASS] traslationExamples static check",
            "[PASS] proj1 diagnostic checks",
            "ALL REGRESSION TESTS PASSED!",
        ):
            assert marker in out, f"Missing {marker!r} from converted _generated_regression.t run:\n{out}"
        print("[PASS] Separate execution of complete converted _generated_regression.t!")
    finally:
        if "--keep-gen" in sys.argv:
            print(f"[KEEP-GEN] Preserved _generated_regression.t and {tmp_dir}/")
            print(f"[KEEP-GEN] Run manually with: python main.py {tmp_dir} --run")
        else:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            if os.path.exists("_generated_regression.t"):
                os.remove("_generated_regression.t")

if __name__ == "__main__":
    test_projcpp_runtime()
    test_projcpp_static()
    test_translation_examples()
    test_proj1_diagnostics()
    test_generated_python_to_t_file()
    print("\nALL REGRESSION TESTS PASSED!")
