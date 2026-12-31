#!/usr/bin/env python3
"""
make_tsystem.py
Packs `Tparser/` (core) and top-level repo files (complete) into `T-system.py`.

Generated `T-system.py` usage:
    python T-system.py [target_dir]              # Complete install (Tparser/ + top-level docs/files)
    python T-system.py [target_dir] --reduced   # Reduced install (strictly <target_dir>/Tparser/)
"""
import base64
from pathlib import Path

HERE = Path(__file__).resolve().parent
TPARSER_DIR = HERE / "Tparser"
OUT_FILE = HERE / "T-system.py"

SKIP_DIRS = {"__pycache__", ".git", "_tmp_gen_proj", "_manual_t_proj", "Tparser"}
SKIP_FILES = {
    "tmp.py", "tmp.ps1", "_generated_regression.t",
    "T-system.py", "make_tsystem.py", "make_setup.py",
    "tlang.bat", "tlang",
}


def build():
    core_b64 = {}
    extra_b64 = {}

    init_code = "from .tmi_api import TSession, TResult\n__all__ = ['TSession', 'TResult']\n"
    core_b64["Tparser/__init__.py"] = base64.b64encode(init_code.encode("utf-8")).decode("ascii")

    for p in sorted(TPARSER_DIR.rglob("*")):
        if not p.is_file():
            continue
        rel_parts = p.relative_to(TPARSER_DIR).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        if p.name in SKIP_FILES or p.suffix in (".pyc", ".pyo"):
            continue
        rel_key = "Tparser/" + "/".join(rel_parts)
        core_b64[rel_key] = base64.b64encode(p.read_bytes()).decode("ascii")

    for p in sorted(HERE.iterdir()):
        if not p.is_file():
            continue
        if p.name in SKIP_FILES or p.suffix in (".pyc", ".pyo"):
            continue
        extra_b64[p.name] = base64.b64encode(p.read_bytes()).decode("ascii")

    lines = [
        "#!/usr/bin/env python3",
        '"""',
        "T-system.py",
        "Self-extracting Language T parser, runner, and Python API (`Tparser/`).",
        "",
        "Usage:",
        "    python T-system.py [target_dir]              # Complete install (Tparser/ + top-level files)",
        "    python T-system.py [target_dir] --reduced   # Reduced install (Tparser/ only)",
        '"""',
        "import base64",
        "import sys",
        "from pathlib import Path",
        "",
        "sys.dont_write_bytecode = True",
        "",
        "CORE_B64 = {",
    ]
    for k, v in core_b64.items():
        lines.append(f'    "{k}": "{v}",')
    lines += [
        "}",
        "",
        "EXTRA_B64 = {",
    ]
    for k, v in extra_b64.items():
        lines.append(f'    "{k}": "{v}",')
    lines += [
        "}",
        "",
        'def install(target: str = ".", full: bool = True) -> Path:',
        "    base = Path(target).resolve()",
        "    bundle = dict(CORE_B64)",
        "    if full:",
        "        bundle.update(EXTRA_B64)",
        "    for rel, b64 in bundle.items():",
        "        dest = base / rel",
        "        dest.parent.mkdir(parents=True, exist_ok=True)",
        "        dest.write_bytes(base64.b64decode(b64))",
        '    tparser_path = base / "Tparser"',
        "    _write_launcher(base, tparser_path)",
        "    _register(base)",
        '    mode = "complete" if full else "reduced"',
        '    print(f"Installed Tparser [{mode}] ({len(bundle)} files) into {tparser_path}/")',
        "    return tparser_path",
        "",
        "def _write_launcher(base: Path, tparser: Path) -> None:",
        '    cli = tparser / "cli.py"',
        '    nl = chr(13) + chr(10)',
        '    bat = base / "tlang.bat"',
        '    bat.write_text("@echo off" + nl + "set TLANGME=" + str(base) + nl + "python \\"" + str(cli) + "\\" %*" + nl, encoding="utf-8")',
        '    sh = base / "tlang"',
        '    sh.write_text("#!/bin/sh\\nexport TLANGME=\\"" + str(base) + "\\"\\nexec python3 \\"" + str(cli) + "\\" \\"$@\\"\\n", encoding="utf-8")',
        "    try:",
        "        sh.chmod(0o755)",
        "    except OSError:",
        "        pass",
        "",
        "def _register(base: Path) -> None:",
        "    import os, site",
        '    os.environ["TLANGME"] = str(base)',
        "    try:",
        "        sp = site.getusersitepackages()",
        "        Path(sp).mkdir(parents=True, exist_ok=True)",
        '        (Path(sp) / "tlangme.pth").write_text(str(base / "Tparser") + "\\n", encoding="utf-8")',
        "    except OSError:",
        "        pass",
        '    if os.name == "nt":',
        "        import subprocess",
        '        subprocess.run(["setx", "TLANGME", str(base)], capture_output=True)',
        "",
        'if __name__ == "__main__":',
        '    args = [a for a in sys.argv[1:] if a != "--reduced"]',
        '    is_full = "--reduced" not in sys.argv[1:]',
        '    install(args[0] if args else ".", full=is_full)',
        "",
    ]
    OUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT_FILE} ({OUT_FILE.stat().st_size} bytes: {len(core_b64)} core files, {len(extra_b64)} extra files)")


if __name__ == "__main__":
    build()
