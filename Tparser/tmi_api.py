#!/usr/bin/env python3
"""
tmi_api.py
Direct in-process Python API for Language T (Tparser & TMIRunner).
Eliminates temporary directories, file copying, and subprocess calls.
"""
import os
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

sys.dont_write_bytecode = True

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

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
    """In-process Language T runtime session with seamless Python <-> T parameter bridging."""

    def __init__(self, base_dir: Optional[str] = None, preload_core_only: bool = True):
        self.proj = Project()
        self.file_containers: List[FileContainer] = []
        self.errors: List[str] = []
        self.warnings: List[str] = []

        if base_dir is None:
            here = os.path.dirname(os.path.abspath(__file__))
            cand = os.path.join(here, "projcpp")
            if os.path.isdir(cand):
                base_dir = cand

        if base_dir and os.path.isdir(base_dir):
            all_fcs = self.proj.load_directory(base_dir)
            if preload_core_only:
                all_fcs = [fc for fc in all_fcs if fc.name in ("fundtype", "lexicals") or fc.name.startswith("stdlib")]
            for fc in all_fcs:
                with open(fc.filepath, encoding="utf-8") as f:
                    fc.source = f.read()
                self._compile_fc(fc)
                self.file_containers.append(fc)

        self.runner = TMIRunner(self.proj, self.file_containers)
        for fc in self.file_containers:
            self.runner._collect_grammar_rules(fc.scope)
            if not fc.name.startswith("stdlib"):
                self.runner._index_file(fc)
                self.runner._execute_top_level(fc)

    def _compile_fc(self, fc: FileContainer) -> None:
        for prev_fc in self.file_containers:
            if prev_fc.scope not in fc.scope.visible_scopes:
                fc.scope.visible_scopes.append(prev_fc.scope)
        tokens = lex(fc.source)
        fc.parser = ModuleParser(tokens, fc)
        fc.parser.parse_decls(fc.scope)
        fc.parser.verify()
        for l, c, m in fc.parser.errors:
            self.errors.append(f"{fc.name} ({l},{c}): {m}")
        for l, c, m in fc.parser.warnings:
            self.warnings.append(f"{fc.name} ({l},{c}): {m}")

    def load_file(self, filepath: str, strict: bool = False) -> "TSession":
        with open(filepath, encoding="utf-8") as f:
            code = f.read()
        mod_name = os.path.splitext(os.path.basename(filepath))[0]
        return self.load_code(code, name=mod_name, filepath=filepath, strict=strict)

    def load_code(self, code: str, name: str = "inline", filepath: Optional[str] = None, strict: bool = False) -> "TSession":
        fc = FileContainer(name, filepath or f"{name}.t", self.proj, self.proj.scope)
        fc.source = code
        self.proj.files[name] = fc
        self.errors.clear()
        self.warnings.clear()
        self._compile_fc(fc)
        if strict and self.errors:
            raise SyntaxError("T compilation errors:\n" + "\n".join(self.errors))
        self.file_containers.append(fc)
        self.runner._collect_grammar_rules(fc.scope)
        self.runner._index_file(fc)
        self.runner._execute_top_level(fc)
        return self

    def to_t(self, py_val: Any, hint_type: Optional[str] = None) -> Any:
        """Convert a Python value into a Language T runtime value."""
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
        if isinstance(py_val, (list, tuple)):
            return [self.to_t(x) for x in py_val]
        if isinstance(py_val, dict):
            if hint_type and hint_type in self.runner.classes:
                inst = self.runner._instantiate(hint_type, "_py_obj")
                for k, v in py_val.items():
                    inst.set(k, self.to_t(v))
                return inst
            return {self.to_py(k): self.to_py(v) for k, v in py_val.items()}
        return py_val

    def to_py(self, t_val: Any) -> Any:
        """Convert a Language T runtime value back into a native Python value."""
        v = self.runner._deref(t_val)
        if isinstance(v, ParseNode):
            return v.text.strip()
        if isinstance(v, list):
            return [self.to_py(x) for x in v]
        if isinstance(v, dict):
            return {self.to_py(k): self.to_py(val) for k, val in v.items()}
        if isinstance(v, TInstance):
            if v.type_name == "bool" and "val" in v.fields:
                return bool(v.fields["val"])
            if v.type_name in ("int", "char", "float", "string", "func_ptr") and "val" in v.fields:
                return v.fields["val"]
            return {
                k: self.to_py(val)
                for k, val in v.fields.items()
                if not k.startswith("_") and k not in ("addr", "size", "contents")
            }
        return v

    def set(self, name: str, py_val: Any, type_name: Optional[str] = None) -> None:
        self.runner.globals[name] = self.to_t(py_val, hint_type=type_name)

    def get(self, name: str) -> Any:
        return self.to_py(self.runner.globals.get(name))

    def call(self, func_name: str, *args: Any, out_indices: Optional[List[int]] = None) -> Any:
        """Invoke a T proc/func/rule/info or C++ function directly with Python arguments."""
        self.runner.stdout.clear()
        out_set = set(out_indices or [])
        arg_groups = []
        out_holders: Dict[int, str] = {}

        # Detect formal `out` parameters automatically if callable is registered
        cdef = self.runner.callables.get(func_name)
        if cdef:
            for idx, (_, _, is_out) in enumerate(cdef.params):
                if is_out:
                    out_set.add(idx)

        for idx, a in enumerate(args):
            tmp_name = f"__py_call_arg_{idx}"
            if idx in out_set:
                self.runner.globals[tmp_name] = self.to_t(a)
                out_holders[idx] = tmp_name
                arg_groups.append([("word", tmp_name, 0, 0, 0)])
            else:
                self.runner.globals[tmp_name] = self.to_t(a)
                arg_groups.append([("word", tmp_name, 0, 0, 0)])

        raw_ret = self.runner._invoke_callable(func_name, arg_groups, self.runner.globals)
        py_ret = self.to_py(raw_ret)

        # Clean up temporary argument bindings and collect any `out` parameter updates
        updated_outs = {}
        for idx in range(len(args)):
            tmp_name = f"__py_call_arg_{idx}"
            if idx in out_holders:
                updated_outs[idx] = self.to_py(self.runner.globals.get(tmp_name))
            self.runner.globals.pop(tmp_name, None)

        if updated_outs:
            return py_ret, updated_outs
        return py_ret

    def verify(self, t_code: str, name: str = "_verify_snippet") -> TResult:
        """Gate 1: Parse and semantically verify a Language T snippet without executing side effects."""
        fc = FileContainer(name, f"{name}.t", self.proj, self.proj.scope)
        fc.source = t_code
        self.errors.clear()
        self.warnings.clear()
        self._compile_fc(fc)
        ast_nodes = list(getattr(fc.parser, "ast", [])) if fc.parser else []
        return TResult(
            value=None,
            stdout=[],
            errors=list(self.errors),
            warnings=list(self.warnings),
            ast=ast_nodes,
        )

    def eval(self, t_code: str) -> TResult:
        """Evaluate an inline Language T snippet in the current session."""
        self.runner.stdout.clear()
        self.load_code(t_code, name="_eval_snippet")
        last_fc = self.file_containers[-1] if self.file_containers else None
        ast_nodes = list(getattr(last_fc.parser, "ast", [])) if (last_fc and last_fc.parser) else []
        return TResult(
            value=None,
            stdout=list(self.runner.stdout),
            errors=list(self.errors),
            warnings=list(self.warnings),
            ast=ast_nodes,
        )
