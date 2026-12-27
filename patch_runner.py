#!/usr/bin/env python3
"""
Patch the local Tparser/runner.py in place.
Fixes the infinite while (x > 0) and adds --trace.
Run from the Tparser directory:
    python patch_runner.py
"""

from pathlib import Path

p = Path("runner.py")
if not p.exists():
    raise SystemExit("runner.py not found in the current directory")

text = p.read_text(encoding="utf-8")
original = text

# 1. honor --trace
old = '''    def __init__(self, project, file_containers, trace: bool = False):
        self.project = project
        self.files = file_containers
        self.trace = trace
'''
new = '''    def __init__(self, project, file_containers, trace: bool = False):
        self.project = project
        self.files = file_containers
        import sys as _sys
        self.trace = trace or ("--trace" in _sys.argv)
'''
if old not in text:
    print("init block already changed or not found — skipping")
else:
    text = text.replace(old, new, 1)
    print("trace switch added")

# 2. map sentence names to lexer names
old = '''    def _execute_innate_node(self, lexer_name: str, node: ParseNode, env: Dict[str, Any], scope: Scope):
        self._op(f"  innate_node({lexer_name}) text={node.text!r}")
'''
new = '''    def _execute_innate_node(self, lexer_name: str, node: ParseNode, env: Dict[str, Any], scope: Scope):
        sentence_to_lexer = {
            "expr_statement": "expr",
            "code_if": "if",
            "code_while": "while",
            "code_block": "block",
            "code_call": "call",
            "code_return": "return",
            "code_asm": "_asm",
            "var_declaration": "decl",
        }
        lexer_name = sentence_to_lexer.get(lexer_name, lexer_name)
        self._op(f"  innate_node({lexer_name}) text={node.text!r}")
'''
if "sentence_to_lexer" in text:
    print("sentence mapping already present — skipping")
elif old not in text:
    raise SystemExit("could not find _execute_innate_node anchor — file differs")
else:
    text = text.replace(old, new, 1)
    print("sentence mapping added")

# 3. trace lines inside while
old = '''        if lexer_name == "while":
            guard = 0
            while self._eval_innate_expr(node.fields["cond"], env):
                guard += 1
                if guard > 10000:
                    raise RuntimeError(f"Infinite loop in while ({node.fields['cond'].text})")
                self._execute_innate_node("block", node.fields["body"], env, scope)
            return
'''
new = '''        if lexer_name == "while":
            guard = 0
            cond_text = node.fields["cond"].text
            while self._eval_innate_expr(node.fields["cond"], env):
                guard += 1
                if self.trace:
                    x = env.get("x")
                    xval = x.fields.get("val") if hasattr(x, "fields") else x
                    print(f"  [TRACE] while ({cond_text}) iteration {guard} x={xval}", flush=True)
                if guard > 10000:
                    raise RuntimeError(f"Infinite loop in while ({cond_text})")
                self._execute_innate_node("block", node.fields["body"], env, scope)
            if self.trace:
                print(f"  [TRACE] while ({cond_text}) done after {guard}", flush=True)
            return
'''
if "cond_text = node.fields" in text:
    print("while trace already present — skipping")
elif old not in text:
    print("while block not in expected form — skipping trace lines")
else:
    text = text.replace(old, new, 1)
    print("while trace added")

if text == original:
    print("no changes made")
else:
    p.write_text(text, encoding="utf-8")
    print(f"patched {p.resolve()}")
    print("now run: python main.py projcpp --run")
