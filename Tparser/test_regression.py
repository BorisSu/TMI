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
    # Verify intentional errors in CPP.txt, file1.txt, lexiars.txt, restrictions.t are still caught
    required_diagnostics = [
        'implicit lexer "lit_int" cannot be invoked directly',
        'type string incompatible with char',
        'missing "," or ";" before "was"',
        'implicit lexer "call" cannot be invoked directly',
        'arg 1 type float vs formal int',
        'is declaration syntax; use some_act@[ ... ]',
        '@ not allowed in class declaration header',
    ]
    for diag in required_diagnostics:
        assert diag in out, f"Expected diagnostic {diag!r} missing from proj1 output:\n{out}"
    print("[PASS] proj1 intentional diagnostic checks")


if __name__ == "__main__":
    test_projcpp_runtime()
    test_projcpp_static()
    test_translation_examples()
    test_proj1_diagnostics()
    print("\nALL REGRESSION TESTS PASSED!")
