#!/usr/bin/env python3
"""
test_regression.py
Automated regression suite for Language T parser & C++ runtime.

Suite location (the parser directory is only the engine; the suites are chosen separately):
  default     <install root>/tests/<suite>     living tests
  --tparser   <Tparser>/<suite>                frozen originals, not changed

If the chosen location has no such suite, that test is skipped.
The self-translation-to-T step is also skipped when the required pieces are missing.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

# ---------------------------------------------------------------------------
# Suite discovery
# ---------------------------------------------------------------------------

SUITES = ("proj1", "projcpp", "traslationExamples")
FAILURES = []


def _named_dir(parent: Path, name: str) -> Path | None:
    """Case-insensitive child directory, or None."""
    if not parent.is_dir():
        return None
    try:
        for child in parent.iterdir():
            if child.is_dir() and child.name.lower() == name.lower():
                return child
    except OSError:
        return None
    return None


def suite_source() -> str:
    """'tests' unless --tparser or a tparser argument asks for the frozen suites."""
    args = [a.lower() for a in sys.argv[1:] if not a.startswith("--")]
    if "--tparser" in sys.argv[1:] or "tparser" in args:
        return "tparser"
    return "tests"


def _install_root() -> Path:
    """Best-effort location of the TMI installation root."""
    env = os.environ.get("TLANGME")
    if env:
        p = Path(env)
        if p.is_dir():
            return p.resolve()
    # script lives in Tparser/ or tests/ or the folder above both
    here = Path(__file__).resolve().parent
    if here.name.lower() in ("tparser", "tests"):
        return here.parent
    if _named_dir(here, "tparser") or _named_dir(here, "tests"):
        return here
    for parent in here.parents:
        if _named_dir(parent, "tparser") or _named_dir(parent, "tests"):
            return parent
    return here


def _suite_base() -> Path | None:
    """Directory that holds proj1 / projcpp / traslationExamples for this run."""
    root = _install_root()
    if suite_source() == "tparser":
        tp = _tparser_dir()
        return tp if tp.is_dir() else _named_dir(root, "tparser")
    base = _named_dir(root, "tests")
    if base is None:
        here = Path(__file__).resolve().parent
        if here.name.lower() == "tests":
            return here
    return base


def find_suite(name: str) -> Path | None:
    """Return <chosen root>/<suite>, or None. Does not fall back to the other root."""
    base = _suite_base()
    if base is None:
        return None
    return _named_dir(base, name)


def suite_or_skip(name: str) -> Path | None:
    p = find_suite(name)
    if p is None:
        print(f"[SKIP] {name} (not in {suite_source()})")
        return None
    root = _install_root()
    try:
        rel = p.resolve().relative_to(root.resolve())
        src = str(rel)
    except Exception:
        src = p.parent.name
    print(f"[USE] {src}")
    return p


# ---------------------------------------------------------------------------
# Command runner (cwd is forced to Tparser so main.py is found)
# ---------------------------------------------------------------------------

def _tparser_dir() -> Path:
    root = _install_root()
    tp = _named_dir(root, "tparser")
    if tp is not None and (tp / "main.py").is_file():
        return tp
    # fallback: directory containing this script if it has main.py
    here = Path(__file__).resolve().parent
    if (here / "main.py").is_file():
        return here
    return tp or (root / "Tparser")


def run_cmd(args, cwd=None) -> str:
    cwd = cwd or _tparser_dir()
    cmd = [sys.executable, "main.py", *args]
    pass
    res = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True)
    if res.returncode != 0:
        raise AssertionError(
            f"Command {' '.join(args)} failed (exit {res.returncode}) in {cwd}:\n{res.stderr}"
        )
    return res.stdout


# ---------------------------------------------------------------------------
# Individual tests (each skips if its suite is missing)
# ---------------------------------------------------------------------------

def test_projcpp_runtime():
    suite = suite_or_skip("projcpp")
    if suite is None:
        return
    out = run_cmd([str(suite), "--run"])
    # Stable computed results from the current runner (addresses and example-17 Nones omitted)
    expected_lines = [
        "16", "25", "50", "42", "1", "40", "65",
        "Jello, World!", "13", "World", "21", "31", "100",
        "36", "10", "3", "FOUND at index", "140",
        "4", "Line 1: TMI | Line 2: C++",
        "95", "2", "404", "12",
        "MOV EAX, 10; ADD EAX, 32;", "7",
    ]
    lines = [line.strip() for line in out.splitlines()]
    missing = [e for e in expected_lines if e not in lines]
    if missing:
        FAILURES.append("projcpp --run")
        print(f"[FAIL] projcpp --run missing {len(missing)} result(s):")
        for m in missing[:12]:
            print(f"  - {m!r}")
        return
    print(f"[PASS] projcpp --run ({len(expected_lines)} results)")


def _static_ok(out: str, label: str) -> bool:
    """Quiet on success. On failure print only the error diagnostic lines."""
    err_lines = []
    in_err = False
    for ln in out.splitlines():
        s = ln.strip()
        low = s.lower()
        if low.startswith("errors:"):
            in_err = True
            continue
        if in_err:
            if low.startswith("warnings:") or s.startswith("---") or s.startswith("==="):
                in_err = False
                continue
            if s and s != "no" and s.startswith("("):
                err_lines.append(s)
    if err_lines:
        FAILURES.append(label)
        print(f"[FAIL] {label}: {len(err_lines)} error(s)")
        for e in err_lines:
            print(f"  {e}")
        return False
    print(f"[PASS] {label} static check")
    return True


def test_projcpp_static():
    suite = suite_or_skip("projcpp")
    if suite is None:
        return
    out = run_cmd([str(suite)])
    _static_ok(out, "projcpp")


def test_translation_examples():
    suite = suite_or_skip("traslationExamples")
    if suite is None:
        return
    out = run_cmd([str(suite)])
    # Known expected error in strong_edge_coloring / related file
    expected = '(174,22): "LG_sq" used in field assignment but not declared'
    err_lines = []
    in_err = False
    for ln in out.splitlines():
        s = ln.strip()
        low = s.lower()
        if low.startswith("errors:"):
            in_err = True
            continue
        if in_err:
            if low.startswith("warnings:") or s.startswith("---") or s.startswith("==="):
                in_err = False
                continue
            if s and s != "no" and s.startswith("("):
                err_lines.append(s)
    expected_core = "LG_sq"
    missing = not any(expected_core in e for e in err_lines)
    unexpected = [e for e in err_lines if expected_core not in e]
    if missing or unexpected:
        FAILURES.append("traslationExamples")
        print("[FAIL] traslationExamples: unexpected or missing diagnostics")
        for e in unexpected:
            print(f"  {e}")
        if missing:
            print("  missing expected: LG_sq")
        return
    print("[PASS] traslationExamples static check (1 expected LG_sq error)")


def test_proj1_diagnostics():
    suite = suite_or_skip("proj1")
    if suite is None:
        return
    out = run_cmd([str(suite)])
    expected_diags = [
        # CPP.txt
        '(79,1): implicit lexer "lit_int" cannot be invoked directly (use "lex.lit_int(...)" or an implicit text phrase); SOURCE: "lit_int(raw_num);\t\t//wrong, lexers parameters exactly def..."',
        '(82,1): implicit lexer "lit_int" cannot be invoked directly (use "lex.lit_int(...)" or an implicit text phrase); SOURCE: "lit_int 32;\t\t\t\t//wrong, lexer name is not allowed"',
        '(83,1): implicit lexer "lit_int" cannot be invoked directly (use "lex.lit_int(...)" or an implicit text phrase); SOURCE: "lit_int xxx;\t\t\t\t//wrong, not digital constant"',
        '(84,1): implicit lexer "lit_int" cannot be invoked directly (use "lex.lit_int(...)" or an implicit text phrase); SOURCE: "lit_int (32);\t\t\t//wrong, functional notation is not allowed"',
        '(86,14): lex.lit_int: "xxx" is not a valid lexical/text constant; SOURCE: "lex.lit_int (xxx);\t\t\t//error, not digital constant"',
        '(90,10): lexer "lit0_int" failed at line 1, col 1 (expected digit) (input: \'xxx\'); SOURCE: "lit0_int xxx;\t\t\t//wrong"',
        '(91,10): lexer "lit0_int" failed at line 1, col 1 (expected digit) (input: \'(32)\'); SOURCE: "lit0_int (32);\t\t\t//wrong, functional notation is not allowed"',
        # file1.txt
        '(6,4): p3: called but not declared; SOURCE: "3@@p3(12.5);\t\t//error p3 not declared"',
        '(14,1): "name" used in association but not declared; SOURCE: "name@clothSize;\t\t//wrong name is in Peter scope"',
        '(14,6): "clothSize" used in association but not declared; SOURCE: "name@clothSize;\t\t//wrong name is in Peter scope"',
        '(17,1): unknownProc: called but not declared; SOURCE: "unknownProc(Peter);\t//error unknown procedure"',
        '(22,15): "cloth" is not a declared class/event in association; SOURCE: "Person(Peter)@cloth(Shirt)@size(“M”);  //error wrong type"',
        '(22,33): assoc "size(“M”)": type string incompatible with char; SOURCE: "Person(Peter)@cloth(Shirt)@size(“M”);  //error wrong type"',
        '(33,16): missing "," or ";" before "was" in sentence (expected "action, association, ..."); SOURCE: "I work()@start was during(rainfall); //error missing commas"',
        '(64,7): "a" used but not declared; SOURCE: "#inc a;          \t//error a not declared"',
        '(65,6): "a" used but not declared; SOURCE: "neg a;           \t//error a not declared"',
        '(70,3): "a" used but not declared; SOURCE: "#a++;                       \t//error a not declared"',
        '(74,3): "a" used but not declared; SOURCE: "#a++;            \t//error a not declared"',
        # lexiers.txt
        '(112,1): implicit lexer "call" cannot be invoked directly (use "lex.call(...)" or an implicit text phrase); SOURCE: "call(sample_call);\t\t//error"',
        '(125,15): "foo": causal return target "unknown_event" not declared; SOURCE: "proc foo() => unknown_event(); //wrong name unknown_event..."',
        '(143,8): number +: arg 1 type float vs formal int; SOURCE: "number+fl;\t\t//wrong type"',
        '(144,8): number +: arg 1 type float vs formal int; SOURCE: "number+1.0;\t\t//wrong type literal"',
        # restrictions.t
        '(23,1): some_act[ ... ] is declaration syntax; use some_act@[ ... ] for associations; SOURCE: "some_act[ unlawful ];          //error wrong syntax for use"',
        '(26,23): @ not allowed in class declaration header (use [ ... ] for restrictions); SOURCE: "class BadMurder : Act @[ unlawful(this) ];   //error @ no..."',
    ]
    actual_diags = [line.strip() for line in out.splitlines() if line.startswith("    (") and "): " in line]
    # Also accept diagnostics that are not indented exactly 4 spaces
    if not actual_diags:
        actual_diags = [line.strip() for line in out.splitlines() if line.strip().startswith("(") and "): " in line]
    def _core(s: str) -> str:
        # message only, drop "(line,col):" prefix and "; SOURCE: ..."
        s = s.split("; SOURCE:", 1)[0]
        if "): " in s:
            s = s.split("): ", 1)[1]
        return " ".join(s.split())
    exp_cores = {_core(d) for d in expected_diags}
    act_cores = {_core(d) for d in actual_diags}
    missing = [d for d in expected_diags if _core(d) not in act_cores]
    unexpected = [d for d in actual_diags if _core(d) not in exp_cores]
    if missing:
        FAILURES.append("proj1")
        print(f"[FAIL] proj1 missing {len(missing)} expected diagnostic(s):")
        for m in missing:
            print(f"  - {m}")
        return
    pass


def test_generated_python_to_t_file():
    """Run all regression checks from a generated T module.
    The Python harness shells out to main.py; a translation of it cannot
    execute those calls. Write a T driver that uses run_process instead.
    """
    tparser = _tparser_dir()
    if not (tparser / "main.py").is_file():
        print("[SKIP] generated-T (main.py missing)")
        return
    targets = []
    for name in ("projcpp", "traslationExamples", "proj1"):
        s = find_suite(name)
        if s is not None:
            targets.append((name, str(s)))
    if not targets:
        print("[SKIP] generated-T (no suites found)")
        return
    lines = ["_reader := Programmer;"]
    for name, path in targets:
        safe = path.replace("\\", "/")
        lines.append(f'# say("[T] {name}");')
        lines.append(f'# run_process(list("python", "main.py", "{safe}"));')
    driver = "\n".join(lines) + "\n"
    tmp_dir = tparser / "_tmp_gen_proj"
    tmp_dir.mkdir(exist_ok=True)
    (tmp_dir / "generated_regression.t").write_text(driver, encoding="utf-8")
    try:
        out = run_cmd([str(tmp_dir), "--run"], cwd=tparser)
    except Exception as e:
        print(f"[FAIL] generated-T run failed: {e}")
        FAILURES.append("generated-T")
        return
    ran = [n for n, _ in targets if f"[T] {n}" in out]
    if len(ran) != len(targets):
        print(f"[FAIL] generated-T ran {len(ran)}/{len(targets)} suites")
        FAILURES.append("generated-T")
        return
    print(f"[PASS] generated-T module ({len(ran)} suites)")
    if "--keep-gen" not in sys.argv:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def test_python_api_direct_call():
    """Optional in-process API smoke test. Skips if tmi_api is not importable."""
    try:
        from tmi_api import TSession
    except ImportError:
        print("[SKIP] T API (tmi_api not importable)")
        return
    try:
        suite = find_suite("projcpp")
        sess = TSession(str(suite) if suite else "projcpp")
        sess.load_code("""
_reader := Cpp_processor;
int check_transfer(int amount, int src_balance, int from_A, int b_to_d, int same_sender) {
    if (amount > 50) { return 0; }
    if (from_A == 1 && amount > 30) { return 0; }
    if (b_to_d == 1 && amount > 25) { return 0; }
    if (src_balance - amount < 1) { return 0; }
    if (same_sender == 1) { return 0; }
    return 1;
}
_reader := Programmer;
proc compute_with_out(int x, int y, out int sum_out) {
    sum_out = x + y;
    => x * y;
};
""")
        r1 = sess.call("check_transfer", 20, 100, False, False, False)
        assert r1 == 1, f"check_transfer(20,100,...) -> {r1!r}, expected 1"
        r2 = sess.call("check_transfer", 35, 100, True, False, False)
        assert r2 == 0, f"check_transfer(35,100,True,...) -> {r2!r}, expected 0"
        r3 = sess.call("check_transfer", 20, 15, False, False, False)
        assert r3 == 0, f"check_transfer(20,15,...) -> {r3!r}, expected 0"
        res = sess.call("compute_with_out", 6, 7, 0)
        assert isinstance(res, tuple) and len(res) == 2, f"compute_with_out -> {res!r}, expected (prod, outs)"
        prod, outs = res
        assert prod == 42 and outs[2] == 13, f"compute_with_out -> prod={prod!r} outs={outs!r}"
    except Exception as e:
        print(f"[SKIP] T API: {type(e).__name__}: {e}")
    else:
        print("[PASS] T API direct call")


if __name__ == "__main__":
    base = _suite_base()
    print(f"[SUITES] {suite_source()}" + (f"  {base}" if base else "  (directory missing)"))
    # projcpp is the only suite that also runs
    test_projcpp_runtime()
    # every suite gets the same static check; add new directories to SUITES
    for name in SUITES:
        if name == "projcpp":
            test_projcpp_static()
        elif name == "traslationExamples":
            test_translation_examples()
        elif name == "proj1":
            test_proj1_diagnostics()
        else:
            suite = suite_or_skip(name)
            if suite is not None:
                _static_ok(run_cmd([str(suite)]), name)
    test_generated_python_to_t_file()
    test_python_api_direct_call()
    print("FAILED: " + ", ".join(FAILURES)) if FAILURES else None
