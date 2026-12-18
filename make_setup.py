#!/usr/bin/env python3
"""
make_setup.py
Builds T-system.py from the source files in this directory.

Usage:
    python make_setup.py
    python make_setup.py --output ../T-system.py
"""

import base64
import argparse
from pathlib import Path

def collect_files(root: Path) -> dict:
    patterns = ["*.md", "Tparser/**/*.py", "Tparser/**/*.t", "Tparser/**/*.txt", "Tparser/**/*.md"]
    files = []
    for pattern in patterns:
        files.extend(root.glob(pattern))
    files = [p for p in dict.fromkeys(files) if p.is_file()]
    result = {}
    for p in sorted(files):
        rel = str(p.relative_to(root)).replace("\\", "/")
        result[rel] = base64.b64encode(p.read_bytes()).decode("ascii")
    return result

def build(root: Path, output: Path):
    files_b64 = collect_files(root)
    rules_path = root / "AI-translate-user-guide.md"
    rules_text = rules_path.read_text(encoding="utf-8") if rules_path.exists() else ""

    header = f'''#!/usr/bin/env python3
"""
T-system.py
Self-contained Language T package for AI translation and local testing.

=== INSTRUCTIONS FOR AN AI READING THIS FILE ===
This single file contains the complete Language T system.
The content is base64-encoded in the FILES_B64 dictionary below.
You may decode any entry to obtain the original text.

Key sections:
- "AI-translate-user-guide.md"  → mandatory translation rules and workflow
- "LanguageT.md"                → full Language T specification
- "Tparser/stdlib-voc.t"        → universal vocabulary (lowercase)
- "Tparser/traslationExamples/*.t" → verified examples
- "Tparser/proj1/" and "Tparser/projcpp/" → sample projects
- "Tparser/*.py"                → parser source

Workflow:
1. Ask for the text.
2. Translate to Language T.
3. Produce a short blind back-translation.
4. Compare with the original; if differences remain, refine and repeat until successful.
5. Only then give the result to the user.
6. Ask if a longer back-translation is wanted.

Every translation file must contain:
- the original text in a header comment
- the short blind back-translation in a footer comment

=== END AI INSTRUCTIONS ===

=== RULES (plain text for immediate reading) ===
{rules_text}
=== END RULES ===

FOR A HUMAN:
Run this file in the directory where you want the files:
    python T-system.py
"""

import os
import base64
from pathlib import Path

FILES_B64 = {{
'''

    with open(output, "w", encoding="utf-8") as out:
        out.write(header)
        for name, b64 in files_b64.items():
            out.write(f'    "{name}": "{b64}",\n')
        out.write('''}

def install(target="."):
    base = Path(target)
    base.mkdir(exist_ok=True)
    for rel_path, b64 in FILES_B64.items():
        content = base64.b64decode(b64)
        dest = base / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
    print(f"Installed {len(FILES_B64)} files into {base.resolve()}/")

if __name__ == "__main__":
    install()
''')
    print(f"Built {output} with {len(files_b64)} files ({output.stat().st_size} bytes)")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", default="T-system.py", help="output path")
    args = parser.parse_args()
    root = Path(__file__).parent
    build(root, Path(args.output))
