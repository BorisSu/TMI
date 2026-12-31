#!/usr/bin/env python3
"""tlang command dispatcher."""
import os, sys, shutil, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent

def _root():
    env = os.environ.get("TLANGME")
    if env and Path(env).is_dir():
        return Path(env).resolve()
    return HERE.parent

def _run_main(args, cwd=None):
    cwd = cwd or HERE
    return subprocess.run([sys.executable, str(HERE / "main.py"), *args], cwd=str(cwd))

def cmd_tests(root):
    reg = HERE / "test_regression.py"
    if not reg.is_file():
        print("test_regression.py not found")
        sys.exit(1)
    os.chdir(HERE)
    sys.exit(subprocess.run([sys.executable, str(reg)]).returncode)

def cmd_test(arg, root, execute=False):
    target = Path(arg)
    if not target.exists():
        for base in (root / "tests2", root / "tests", HERE, root):
            cand = base / arg
            if cand.exists():
                target = cand
                break
            for ext in (".t", ".txt"):
                if (base / f"{arg}{ext}").exists():
                    target = base / f"{arg}{ext}"
                    break
    if not target.exists():
        print(f"Test target not found: {arg}")
        sys.exit(1)
    args = [str(target)]
    if execute:
        args.append("--run")
    sys.exit(_run_main(args).returncode)

def cmd_run(spec, root):
    # projectdir | file.fname | file.main | file
    if Path(spec).is_dir():
        sys.exit(_run_main([spec, "--run"]).returncode)
    if "." in spec and not any(sep in spec for sep in ("/", "\\")):
        file_part, func = spec.rsplit(".", 1)
        for base in (Path.cwd(), root, root / "tests2", root / "tests", HERE):
            for ext in (".t", ".txt", ""):
                cand = base / f"{file_part}{ext}"
                if cand.is_file():
                    # For now invoke the file; function selection can be refined
                    sys.exit(_run_main([str(cand), "--run"]).returncode)
    for base in (Path.cwd(), root, root / "tests2", root / "tests", HERE):
        for ext in (".t", ".txt", ""):
            cand = base / f"{spec}{ext}"
            if cand.is_file():
                sys.exit(_run_main([str(cand), "--run"]).returncode)
    print(f"Run target not found: {spec}")
    sys.exit(1)

def cmd_deinstall(root):
    if not root or not root.exists():
        print("TLANGME installation not found.")
        return
    for sp in __import__("site").getsitepackages() + [__import__("site").getusersitepackages()]:
        pth = Path(sp) / "tlangme.pth"
        if pth.exists():
            try:
                pth.unlink()
                print(f"Removed {pth}")
            except OSError:
                pass
    if os.name == "nt":
        subprocess.run(["reg", "delete", "HKCU\\Environment", "/F", "/V", "TLANGME"], capture_output=True)
    print(f"Removing {root}")
    shutil.rmtree(root, ignore_errors=True)

def main():
    if len(sys.argv) < 2:
        print("Usage: tlang <tests | test | testrun | run | deinstall> [target]")
        sys.exit(1)
    root = _root()
    sub = sys.argv[1].lower()
    if sub == "tests":
        cmd_tests(root)
    elif sub == "test" and len(sys.argv) >= 3:
        cmd_test(sys.argv[2], root, execute=False)
    elif sub == "testrun" and len(sys.argv) >= 3:
        cmd_test(sys.argv[2], root, execute=True)
    elif sub == "run" and len(sys.argv) >= 3:
        cmd_run(sys.argv[2], root)
    elif sub == "deinstall":
        cmd_deinstall(root)
    else:
        print(f"Unknown or incomplete command: {' '.join(sys.argv[1:])}")
        sys.exit(1)

if __name__ == "__main__":
    main()
