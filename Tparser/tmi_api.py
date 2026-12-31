#!/usr/bin/env python3
"""tmi_api.py - in-process Language T session."""
import os
from pathlib import Path
import sys
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

sys.dont_write_bytecode = True

_HERE = os.path.dirname(os.path.abspath(__file__))
_TLANG = os.environ.get("TLANGME", "")
_TPARSER = os.path.join(_TLANG, "Tparser") if _TLANG else ""
for _p in (_HERE, _TPARSER):
    if _p and _p not in sys.path:
        sys.path.insert(0, _p)

from lexer import lex
from project import Project, FileContainer
from module import ModuleParser
from runner import TMIRunner, TInstance, TRef
from grammar import ParseNode


@dataclass
class TResult:
    value: Any
    stdout: List[str]
    errors: List[str]
    warnings: List[str]
    ast: List[Any] = None


class TSession:
    def __init__(self, target: Optional[str] = None):
        self.root = _TLANG or _HERE
        self.proj = Project()
        self.file_containers: List[FileContainer] = []
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.runner = TMIRunner(self.proj, self.file_containers)

    def _compile_fc(self, fc: FileContainer) -> None:
        for prev in self.file_containers:
            if prev.scope not in fc.scope.visible_scopes:
                fc.scope.visible_scopes.append(prev.scope)
        tokens = lex(fc.source)
        fc.parser = ModuleParser(tokens, fc)
        fc.parser.parse_decls(fc.scope)
        fc.parser.verify()
        for l, c, m in fc.parser.errors:
            self.errors.append(f"{fc.name} ({l},{c}): {m}")
        for l, c, m in fc.parser.warnings:
            self.warnings.append(f"{fc.name} ({l},{c}): {m}")

    def _ns(self, parent, name):
        from scopes import Scope
        entry = parent.members.get(name)
        if entry and isinstance(entry[1], Scope):
            return entry[1]
        ns = Scope(name, "namespace", parent)
        parent.members[name] = ("namespace", ns)
        return ns

    def _ensure_lib(self, name: str) -> None:
        if name in self.proj.files:
            return
        path = os.path.join(self.root, "libs", f"{name}.t")
        if not os.path.isfile(path):
            self.errors.append(f"using me.libs.{name}: {path} not found")
            return
        with open(path, encoding="utf-8") as f:
            code = f.read()
        fc = FileContainer(name, path, self.proj, self.proj.scope)
        fc.source = code
        self.proj.files[name] = fc
        # visible as demo_math and as me.libs.demo_math
        self.proj.scope.members[name] = ("file", fc.scope)
        libs = self._ns(self._ns(self.proj.scope, "me"), "libs")
        libs.members[name] = ("file", fc.scope)
        self._compile_fc(fc)
        self.file_containers.append(fc)
        self.runner._collect_grammar_rules(fc.scope)
        self.runner._index_file(fc)
        self.runner._execute_top_level(fc)

    def load_code(self, code: str, name: str = "inline", filepath: Optional[str] = None, strict: bool = False) -> "TSession":
        for m in re.findall(r"using\s+me\.libs\.([A-Za-z_]\w*)", code):
            self._ensure_lib(m)
        fc = FileContainer(name, filepath or f"{name}.t", self.proj, self.proj.scope)
        fc.source = code
        self.proj.files[name] = fc
        self._compile_fc(fc)
        if strict and self.errors:
            raise SyntaxError("T compilation errors:\n" + "\n".join(self.errors))
        self.file_containers.append(fc)
        self.runner._collect_grammar_rules(fc.scope)
        self.runner._index_file(fc)
        self.runner._execute_top_level(fc)
        return self

    def to_t(self, py_val: Any, hint_type: Optional[str] = None) -> Any:
        if isinstance(py_val, (TInstance, TRef, ParseNode)):
            return py_val
        if isinstance(py_val, bool):
            return self.runner._alloc_storage("bool", "_py_arg", 1 if py_val else 0)
        if isinstance(py_val, int):
            return self.runner._alloc_storage("int", "_py_arg", py_val)
        if isinstance(py_val, float):
            return self.runner._alloc_storage("float", "_py_arg", py_val)
        if isinstance(py_val, str):
            return self.runner._alloc_storage("string", "_py_arg", py_val)
        return py_val

    def to_py(self, t_val: Any) -> Any:
        v = self.runner._deref(t_val) if hasattr(self.runner, "_deref") else t_val
        if isinstance(v, ParseNode):
            return v.text.strip()
        if isinstance(v, bool):
            return 1 if v else 0
        if isinstance(v, (int, float, str)) or v is None:
            return v
        if hasattr(v, "value"):
            return self.to_py(v.value)
        # TInstance storage: unwrap the held value
        fields = getattr(v, "fields", None)
        if isinstance(fields, dict) and "val" in fields:
            return self.to_py(fields["val"])
        return v

    def load_file(self, path: str, strict: bool = False) -> "TSession":
        with open(path, encoding="utf-8") as f:
            return self.load_code(f.read(), name=Path(path).stem, filepath=path, strict=strict)

    def verify(self, code: str):
        """Parse and verify a snippet. Returns an object with .errors, .warnings, .ast."""
        from module import ModuleParser
        from project import FileContainer
        fc = FileContainer("_verify", "_verify.t", self.proj, self.proj.scope)
        fc.source = code
        for prev in self.file_containers:
            if prev.scope not in fc.scope.visible_scopes:
                fc.scope.visible_scopes.append(prev.scope)
        tokens = lex(fc.source)
        parser = ModuleParser(tokens, fc)
        parser.parse_decls(fc.scope)
        parser.verify()
        class _R:
            pass
        r = _R()
        r.errors = [f"({l},{c}): {m}" for l, c, m in parser.errors]
        r.warnings = [f"({l},{c}): {m}" for l, c, m in parser.warnings]
        r.ast = parser.ast
        return r

    def call(self, func_name: str, *args: Any) -> Any:
        arg_groups = []
        tmps = []
        for idx, a in enumerate(args):
            tmp = f"__py_call_arg_{idx}"
            self.runner.globals[tmp] = self.to_t(a)
            arg_groups.append([("word", tmp, 0, 0, 0)])
            tmps.append(tmp)
        raw = self.runner._invoke_callable(func_name, arg_groups, self.runner.globals)
        cdef = self.runner.callables.get(func_name)
        outs = {}
        if cdef:
            for idx, (_ptype, _pname, is_out) in enumerate(cdef.params):
                if is_out and idx < len(tmps):
                    outs[idx] = self.to_py(self.runner.globals.get(tmps[idx]))
        for tmp in tmps:
            self.runner.globals.pop(tmp, None)
        result = self.to_py(raw)
        return (result, outs) if outs else result


