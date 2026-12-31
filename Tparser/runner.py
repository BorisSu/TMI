#!/usr/bin/env python3
"""
runner.py (v19)
Unified TMI Runner for Language T.
Supports:
  1. High-level imperative T (`rule`, `#proc(...)`, `if/else`, `while`, `for`, `switch`, `info` predicates)
  2. Causal event links (`event() => rule()`)
  3. Dynamic communicator switching (`_reader := Cpp_processor;`) and `GrammarEngine` lexer dispatch
  4. C++ innate processor runtime (`Cpp_processor`, `Asm_processor`, `storage_object`, `memory`, `EAX`, `_asm`)
"""

import operator
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from lexer import lex
from grammar import GrammarEngine, ParseNode
from scopes import Scope


@dataclass
class TInstance:
    type_name: str
    fields: Dict[str, Any] = field(default_factory=dict)

    def get(self, name: str) -> Any:
        if name not in self.fields:
            self.fields[name] = None
        return self.fields[name]

    def set(self, name: str, value: Any) -> None:
        self.fields[name] = value

    def __repr__(self) -> str:
        return f"<{self.type_name} {self.fields}>"


@dataclass
class TRef:
    target_map: Any
    key: str

    def read(self) -> Any:
        if isinstance(self.target_map, TInstance):
            return self.target_map.get(self.key)
        return self.target_map.get(self.key)

    def write(self, val: Any) -> None:
        if isinstance(self.target_map, TInstance):
            cur_v = self.target_map.get(self.key)
            if isinstance(cur_v, TInstance) and "val" in cur_v.fields:
                cur_v.set("val", val)
            else:
                self.target_map.set(self.key, val)
        else:
            cur_v = self.target_map.get(self.key)
            if isinstance(cur_v, TInstance) and "val" in cur_v.fields:
                cur_v.set("val", val)
            else:
                self.target_map[self.key] = val


@dataclass
class CallableDef:
    kind: str
    name: str
    owner: Optional[str]
    params: List[Tuple[str, Optional[str], bool]]
    body_tokens: List[tuple]
    scope: Scope
    enum_values: List[str] = field(default_factory=list)


class ReturnSignal(Exception):
    def __init__(self, value: Any = None):
        self.value = value


class BreakSignal(Exception):
    pass


class ContinueSignal(Exception):
    pass

class ThrowSignal(Exception):
    def __init__(self, value: Any = None):
        self.value = value


class TokenCursor:
    def __init__(self, tokens: List[tuple], source_text: str = ""):
        self.t = tokens
        self.i = 0
        self.source_text = source_text

    def at_end(self) -> bool:
        return self.i >= len(self.t)

    def peek(self, k: int = 0) -> tuple:
        j = self.i + k
        return self.t[j] if 0 <= j < len(self.t) else (None, None, None, None, None)

    def eat(self, expected_val: Optional[str] = None) -> tuple:
        if self.at_end():
            return (None, None, None, None, None)
        tok = self.t[self.i]
        if expected_val is not None and tok[1] != expected_val:
            raise RuntimeError(f"Expected {expected_val!r}, got {tok[1]!r} at line {tok[3]}")
        self.i += 1
        return tok

    def collect_balanced(self, open_ch: str, close_ch: str) -> List[tuple]:
        self.eat(open_ch)
        depth = 1
        inner = []
        while not self.at_end() and depth > 0:
            tok = self.eat()
            if tok[1] == open_ch:
                depth += 1
                inner.append(tok)
            elif tok[1] == close_ch:
                depth -= 1
                if depth > 0:
                    inner.append(tok)
            else:
                inner.append(tok)
        return inner

    def collect_until(self, stop_vals: Tuple[str, ...]) -> List[tuple]:
        out = []
        depth_p = depth_b = depth_c = 0
        while not self.at_end():
            v = self.peek()[1]
            if depth_p == 0 and depth_b == 0 and depth_c == 0 and v in stop_vals:
                break
            tok = self.eat()
            if tok[1] == "(":
                depth_p += 1
            elif tok[1] == ")":
                depth_p -= 1
            elif tok[1] == "[":
                depth_b += 1
            elif tok[1] == "]":
                depth_b -= 1
            elif tok[1] == "{":
                depth_c += 1
            elif tok[1] == "}":
                depth_c -= 1
            out.append(tok)
        return out


class TMIRunner:
    def __init__(self, project, file_containers, trace: bool = False):
        self.project = project
        self.files = file_containers
        import sys as _sys
        self.trace = trace or ("--trace" in _sys.argv)
        self.globals: Dict[str, Any] = {}
        self.classes: Dict[str, Dict[str, str]] = {}
        self.enums: Dict[str, List[str]] = {}
        self.callables: Dict[str, CallableDef] = {}
        self.cpp_funcs: Dict[str, Tuple[str, List[Tuple[str, str]], ParseNode]] = {}
        self.cpp_structs: Dict[str, List[Tuple[str, str]]] = {}
        self.cpp_classes: Dict[str, Dict[str, Any]] = {}
        self.heap_allocs: Dict[int, TInstance] = {}
        self.executed_files: Set[str] = set()
        self.file_envs: Dict[str, TInstance] = {}
        self.lexer_bodies: Dict[str, CallableDef] = {}
        self.lexer_rules: Dict[str, Any] = {}
        self.semantic_lexers: Dict[Tuple[str, str], str] = {}
        self.semantic_emitters: Dict[Tuple[str, str], str] = {}
        self.causal_links: Dict[str, List[str]] = {}
        self.memory = bytearray(0x10000)
        self.next_addr = 0x1000
        self.registers: Dict[str, int] = {"EAX": 0, "EBX": 0, "ECX": 0, "EDX": 0, "IP": 0}
        self.reader: Optional[str] = None
        self.writer: Optional[str] = None
        self.stdout: List[str] = []

        self._register_builtins()

    def _op(self, msg: str):
        if self.trace:
            print(f"  [OP] {msg}", flush=True)

    def _deref(self, val: Any) -> Any:
        while isinstance(val, TRef):
            val = val.read()
        return val

    def _unwrap_scalar(self, val: Any) -> Any:
        val = self._deref(val)
        if isinstance(val, ParseNode):
            txt = val.text.strip()
            try:
                return float(txt) if "." in txt else int(txt)
            except ValueError:
                return txt
        if isinstance(val, TInstance):
            if "val" in val.fields:
                return val.fields["val"]
            if "contents" in val.fields and len(val.fields) <= 3:
                return val.fields["contents"]
            user_keys = [k for k in val.fields if k not in ("_name", "contents", "addr", "size")]
            if len(user_keys) == 1:
                return self._unwrap_scalar(val.fields[user_keys[0]])
        return val

    def _alloc_storage(self, type_name: str, inst_name: str, init_val: Any = 0) -> TInstance:
        if type_name == "string" or isinstance(init_val, str):
            sval = str(init_val) if init_val is not None else ""
            sz = max(len(sval) + 1, 64)
            addr = self.next_addr
            self.next_addr += sz
            inst = TInstance(
                type_name="string",
                fields={"_name": inst_name, "addr": addr, "size": sz, "val": sval},
            )
            self._sync_to_memory(inst)
            self._op(f"alloc string {inst_name} @ addr={addr} init={sval!r}")
            return inst
        sizes = {"char": 1, "bool": 1, "int": 4, "float": 4}
        sz = sizes.get(type_name, 4)
        addr = self.next_addr
        self.next_addr += sz
        inst = TInstance(
            type_name=type_name,
            fields={"_name": inst_name, "addr": addr, "size": sz, "val": init_val},
        )
        self._sync_to_memory(inst)
        self._op(f"alloc {type_name} {inst_name} @ addr={addr} init={init_val}")
        return inst

    def _alloc_array(self, type_name: str, inst_name: str, length: int) -> TInstance:
        sizes = {"char": 1, "bool": 1, "int": 4, "float": 4}
        elem_sz = sizes.get(type_name, 4)
        addr = self.next_addr
        self.next_addr += elem_sz * length
        self._op(f"alloc array {type_name}[{length}] {inst_name} @ addr={addr}")
        return TInstance(
            type_name=f"{type_name}[]",
            fields={"_name": inst_name, "addr": addr, "elem_size": elem_sz, "length": length},
        )

    def _sync_to_memory(self, inst: TInstance):
        if not isinstance(inst, TInstance) or "addr" not in inst.fields:
            return
        addr = inst.fields["addr"]
        val = inst.fields.get("val", 0) or 0
        if inst.type_name == "int":
            self.memory[addr:addr + 4] = int(val).to_bytes(4, "little", signed=True)
        elif inst.type_name in ("char", "bool"):
            b = ord(val) if isinstance(val, str) and val else int(val)
            self.memory[addr] = b & 0xFF
        elif inst.type_name == "string":
            raw_b = str(val).encode("utf-8") + b"\x00"
            self.memory[addr:addr + len(raw_b)] = raw_b

    def _sync_from_memory(self, inst: TInstance):
        if not isinstance(inst, TInstance) or "addr" not in inst.fields:
            return
        addr = inst.fields["addr"]
        if inst.type_name == "int":
            inst.fields["val"] = int.from_bytes(self.memory[addr:addr + 4], "little", signed=True)
        elif inst.type_name == "char":
            inst.fields["val"] = self.memory[addr]

    def _register_builtins(self):
        self.builtins = {
            "say": self._builtin_say,
            "printf": self._builtin_printf,
            "visible": self._builtin_visible,
            "say_list_in": self._builtin_say_list_in,
            "move_all_in": self._builtin_move_all_in,
            "remove_from_play": self._builtin_remove_from_play,
            "sum_weights": self._builtin_sum_weights,
            "breaking_strain": self._builtin_breaking_strain,
            "len": lambda s: len(self._unwrap_scalar(s)) if isinstance(self._unwrap_scalar(s), (list, dict, str)) else len(str(self._unwrap_scalar(s) or "")),
            "strlen": lambda s: len(str(self._unwrap_scalar(s) or "")),
            "substr": lambda s, start, length=None: (
                str(self._unwrap_scalar(s) or "")[int(self._unwrap_scalar(start)):]
                if length is None
                else str(self._unwrap_scalar(s) or "")[int(self._unwrap_scalar(start)):int(self._unwrap_scalar(start)) + int(self._unwrap_scalar(length))]
            ),
            "input": lambda prompt="": input(str(self._unwrap_scalar(prompt) or "")),
            "file_write": self._builtin_file_write,
            "file_append": self._builtin_file_append,
            "file_read": self._builtin_file_read,
            "file_exists": lambda path: os.path.exists(str(self._unwrap_scalar(path) or "")),
            "file_delete": self._builtin_file_delete,
            "list": lambda *items: [self._unwrap_scalar(x) for x in items],
            "dict": lambda: {},
            "append": lambda lst, item: (self._deref(lst).append(self._unwrap_scalar(item)) if isinstance(self._deref(lst), list) else None),
            "pop": lambda lst, idx=-1: (self._deref(lst).pop(int(self._unwrap_scalar(idx))) if isinstance(self._deref(lst), list) else None),
            "keys": lambda d: (list(self._deref(d).keys()) if isinstance(self._deref(d), dict) else []),
            "has_key": lambda d, k: (self._unwrap_scalar(k) in self._deref(d) if isinstance(self._deref(d), dict) else False),
            "split": lambda s, sep="\n": [p.strip() for p in str(self._unwrap_scalar(s) or "").split(str(self._unwrap_scalar(sep) or "\n")) if p.strip()],
            "contains": lambda s, sub: (str(self._unwrap_scalar(sub) or "") in str(self._unwrap_scalar(s) or "")),
            "replace": lambda s, old, new: str(self._unwrap_scalar(s) or "").replace(str(self._unwrap_scalar(old) or ""), str(self._unwrap_scalar(new) or "")),
            "escape_nl": lambda s: str(self._unwrap_scalar(s) or "").replace("\n", "\\n"),
            "has_arg": lambda flag: (str(self._unwrap_scalar(flag) or "") in __import__("sys").argv),
            "py_lower_expr": self._builtin_py_lower_expr,
            "count_sub": lambda s, sub: str(self._unwrap_scalar(s) or "").count(str(self._unwrap_scalar(sub) or "")),
            "list_index": lambda lst, item, st=0: (self._deref(lst).index(self._unwrap_scalar(item), int(self._unwrap_scalar(st) or 0)) if isinstance(self._deref(lst), list) else -1),
            "list_diff": lambda a, b: [x for x in (self._deref(a) or []) if x not in (self._deref(b) or [])],
            "run_process": self._builtin_run_process,
            "eval_t": self._builtin_eval_t,
            "node_rule": lambda n: (self._deref(n).rule_name if isinstance(self._deref(n), ParseNode) else ""),
            "node_text": lambda n: (self._deref(n).text.strip() if isinstance(self._deref(n), ParseNode) else str(self._unwrap_scalar(n) or "").strip()),
            "node_children": lambda n: (list(self._deref(n).children) if isinstance(self._deref(n), ParseNode) else []),
            "node_fields": lambda n: (list(self._deref(n).fields.keys()) if isinstance(self._deref(n), ParseNode) else []),
            "has_field": lambda n, k: (str(self._unwrap_scalar(k)) in self._deref(n).fields if isinstance(self._deref(n), ParseNode) else False),
            "get_field": lambda n, k: (self._deref(n).fields.get(str(self._unwrap_scalar(k))) if isinstance(self._deref(n), ParseNode) else None),
            "typeof": self._builtin_typeof,
            "translate": self._builtin_translate,
            "execute_asm": self._builtin_execute_asm,
            "Asm_processor::execute_asm": self._builtin_execute_asm,
            "fire_event": self.trigger_event,
        }

    # --- Built-in Implementations ---
    def _builtin_say(self, msg: Any):
        text = str(self._unwrap_scalar(msg))
        self.stdout.append(text)
        print(text, flush=True)

    def _builtin_py_lower_expr(self, expr_val: Any) -> str:
        ex = str(self._unwrap_scalar(expr_val) or "").strip()
        ex = ex.replace("\u201c", '\\"').replace("\u201d", '\\"')
        # General Python f-string interpolation: f"a {x} b" -> "a " + x + " b"
        def _repl_fstr(m):
            inner = m.group(1)
            parts = re.split(r"\{([^}]+)\}", inner)
            out_p = []
            for idx_p, seg in enumerate(parts):
                if idx_p % 2 == 0:
                    if seg:
                        out_p.append(f'"{seg}"')
                else:
                    expr_s = seg.split("!")[0].strip()
                    if expr_s.startswith("len(") and expr_s.endswith(")"):
                        out_p.append(expr_s)
                    elif "." in expr_s or "(" in expr_s:
                        out_p.append(f'"{seg}"')
                    else:
                        out_p.append(expr_s)
            return " + ".join(out_p) if out_p else '""'
        ex = re.sub(r'\bf\s*"([^"]*)"', _repl_fstr, ex)
        ex = re.sub(r"\bf\s*'([^']*)'", _repl_fstr, ex)
        # General Python method & comprehension lowering
        ex = re.sub(r"\[\s*([A-Za-z_]\w*)\s*\.\s*strip\s*\(\s*\)\s+for\s+\1\s+in\s+([A-Za-z_]\w*)\s*\.\s*splitlines\s*\(\s*\)\s+if\s+\1\s*\.\s*startswith\s*\(\s*([^)]+)\s*\)[^\]]*\]", r"filter_prefix(splitlines(\2), \3)", ex)
        ex = re.sub(r"\[\s*([A-Za-z_]\w*)\s*\.\s*strip\s*\(\s*\)\s+for\s+\1\s+in\s+([A-Za-z_]\w*)\s*\.\s*splitlines\s*\(\s*\)(?:\s+if\s+[^\]]+)?\]", r"splitlines(\2)", ex)
        ex = re.sub(r"\[\s*([A-Za-z_]\w*)\s+for\s+\1\s+in\s+([A-Za-z_]\w*)\s+if\s+\1\s+not\s+in\s+([A-Za-z_]\w*)\s*\]", r"list_diff(\2, \3)", ex)
        ex = re.sub(r"([A-Za-z_]\w*)\s*\.\s*index\s*\(", r"index(\1, ", ex)
        ex = re.sub(r"([A-Za-z_]\w*)\s*\.\s*count\s*\(", r"count(\1, ", ex)
        ex = re.sub(r"subprocess\s*\.\s*run\s*\(\s*\[\s*sys\s*\.\s*executable\s*,\s*\"main\.py\"\s*,\s*\*\s*([A-Za-z_]\w*)\s*\][^)]*\)", r"subprocess_run(\1)", ex)
        return ex


    def _builtin_run_process(self, argv_val: Any) -> str:
        import subprocess
        argv = [str(self._unwrap_scalar(x)) for x in (self._deref(argv_val) or [])]
        res = subprocess.run(argv, capture_output=True, text=True)
        return res.stdout

    def _builtin_eval_t(self, t_code: Any):
        code_str = str(self._unwrap_scalar(t_code) or "")
        from types import SimpleNamespace
        temp_fc = SimpleNamespace(
            name="_eval_t_chunk",
            source=code_str,
            scope=self.project.scope,
            reader="Programmer",
            writer=None,
        )
        self._index_file(temp_fc)
        self._execute_top_level(temp_fc)


    def _normalize_python_to_blocks(self, code: str) -> str:
        code = re.sub(r'"""[\s\S]*?"""', "", code)
        code = code.replace("\u201c", '\\"').replace("\u201d", '\\"')
        lines, buf, depth = [], None, 0
        for raw_ln in code.splitlines():
            s = raw_ln.strip()
            if not s or s.startswith("#"):
                continue
            indent = len(raw_ln) - len(raw_ln.lstrip(" "))
            if depth == 0:
                buf = [indent, s]
            else:
                buf[1] += " " + s
            in_str, i_ch = None, 0
            while i_ch < len(s):
                ch = s[i_ch]
                if in_str and ch == "\\":
                    i_ch += 2
                    continue
                if ch in ('"', "'"):
                    in_str = None if in_str == ch else (ch if in_str is None else in_str)
                elif not in_str:
                    if ch in "([": depth += 1
                    elif ch in ")]": depth -= 1
                i_ch += 1
            if depth <= 0:
                depth = 0
                lines.append((buf[0], buf[1]))
        out, stack = [], [0]
        for indent, stmt in lines:
            while indent < stack[-1]:
                stack.pop()
                out.append("};")
            if stmt.endswith(":"):
                out.append(stmt[:-1] + " {")
                stack.append(indent + 4)
            else:
                out.append(stmt + ";")
        while len(stack) > 1:
            stack.pop()
            out.append("};")
        return "\n".join(out)

    def _builtin_translate(self, code_val: Any, src_comm_val: Any, dst_comm_val: Any) -> str:
        raw_code = str(self._unwrap_scalar(code_val) or "").replace("\\n", "\n").replace("\\t", "\t")
        src_comm = str(self._unwrap_scalar(src_comm_val) or "")
        dst_comm = str(self._unwrap_scalar(dst_comm_val) or "")
        if src_comm == "Python_processor" and "\n" in raw_code:
            raw_code = self._normalize_python_to_blocks(raw_code)
        src_scope = self._resolve_communicator_scope(src_comm, self.project.scope)
        dst_scope = self._resolve_communicator_scope(dst_comm, self.project.scope)
        if not src_scope or not dst_scope:
            return ""
        eng = GrammarEngine(src_scope)
        cur = TokenCursor(lex(raw_code), raw_code)
        emitted_lines: List[str] = []
        while not cur.at_end():
            stmt = self._collect_reader_statement_text(cur).strip()
            if not stmt:
                break
            lname, pnode, sem_id = None, None, None
            for (c_name, l_name), s_id in self.semantic_lexers.items():
                if c_name == src_comm:
                    _, le = src_scope.resolve(l_name)
                    if le and le[0] == "lexical-rule":
                        ok, pn = eng.parse_with_lexer(le[1], stmt, require_full_match=True)
                        if ok and pn:
                            lname, pnode, sem_id = l_name, pn, s_id
                            break
            if not sem_id:
                lname, pnode = eng.try_implicit_lexers(stmt)
                sem_id = self.semantic_lexers.get((src_comm, lname)) if lname else None
            if not sem_id:
                continue
            target_lex = self.semantic_emitters.get((dst_comm, sem_id))
            cdef = self.lexer_bodies.get(f"{dst_comm}::{target_lex}") if target_lex else None
            if cdef and cdef.body_tokens:
                local_env = dict(self.globals)
                if cdef.params and cdef.params[0][1]:
                    local_env[cdef.params[0][1]] = pnode
                saved_r = self.reader
                self.reader = None
                try:
                    self._exec_block(cdef.body_tokens, local_env, cdef.scope)
                except ReturnSignal as ret:
                    if ret.value is not None:
                        emitted_lines.append(str(self._unwrap_scalar(ret.value)))
                finally:
                    self.reader = saved_r
        return "\n".join(emitted_lines)

    def _builtin_typeof(self, val: Any) -> str:
        v = self._deref(val)
        if isinstance(v, TInstance):
            return v.type_name
        if isinstance(v, ParseNode):
            return f"ParseNode:{v.rule_name}"
        if isinstance(v, bool):
            return "bool"
        if isinstance(v, int):
            return "int"
        if isinstance(v, float):
            return "float"
        if isinstance(v, str):
            return "string"
        if isinstance(v, list):
            return "list"
        if isinstance(v, dict):
            return "dict"
        return "void"


    def _builtin_file_write(self, path: Any, content: Any) -> int:
        p = str(self._unwrap_scalar(path) or "")
        txt = str(self._unwrap_scalar(content) or "")
        with open(p, "w", encoding="utf-8") as f:
            return f.write(txt)

    def _builtin_file_append(self, path: Any, content: Any) -> int:
        p = str(self._unwrap_scalar(path) or "")
        txt = str(self._unwrap_scalar(content) or "")
        with open(p, "a", encoding="utf-8") as f:
            return f.write(txt)

    def _builtin_file_read(self, path: Any) -> str:
        p = str(self._unwrap_scalar(path) or "")
        with open(p, "r", encoding="utf-8") as f:
            return f.read()

    def _builtin_file_delete(self, path: Any) -> bool:
        p = str(self._unwrap_scalar(path) or "")
        if os.path.exists(p):
            os.remove(p)
            return True
        return False

    def _builtin_printf(self, fmt: str, *args):
        clean_args = tuple(self._unwrap_scalar(a) for a in args)
        text = str(self._unwrap_scalar(fmt)) % clean_args if clean_args else str(self._unwrap_scalar(fmt))
        self.stdout.append(text)
        print(text, end="", flush=True)

    def _builtin_visible(self, obj: Any) -> bool:
        obj = self._deref(obj)
        if isinstance(obj, TInstance):
            vis = obj.fields.get("visible")
            in_p = obj.fields.get("in_play")
            return (vis is not False) and (in_p is not False)
        return True

    def _builtin_say_list_in(self, container: Any):
        container = self._deref(container)
        items = container.fields.get("contents") or [] if isinstance(container, TInstance) else []
        names = []
        for x in items:
            x = self._deref(x)
            if isinstance(x, TInstance):
                names.append(x.fields.get("_name", str(x)))
            else:
                names.append(str(x))
        line = ", ".join(names) if names else "(nothing)"
        self.stdout.append(line)
        print(line, flush=True)

    def _builtin_move_all_in(self, container: Any, dest: Any):
        container = self._deref(container)
        dest = self._deref(dest)
        if not isinstance(container, TInstance):
            return
        items = container.fields.get("contents") or []
        for item in items:
            item = self._deref(item)
            if isinstance(item, TInstance):
                item.set("location", dest)
        container.set("contents", [])

    def _builtin_remove_from_play(self, target: Any):
        target = self._deref(target)
        if isinstance(target, TInstance):
            target.set("in_play", False)
            target.set("visible", False)

    def _builtin_sum_weights(self, items: Any, total_ref: Any):
        total = 0
        items = self._deref(items)
        if isinstance(items, list):
            for it in items:
                it = self._deref(it)
                if isinstance(it, TInstance):
                    w = self._deref(it.fields.get("item_weight"))
                    if isinstance(w, TInstance):
                        total += w.fields.get("kg_value", 0) or 0
        inst = self._deref(total_ref)
        if isinstance(inst, TInstance):
            inst.set("kg_value", total)

    def _builtin_breaking_strain(self, box: Any, limit_ref: Any):
        box = self._deref(box)
        if isinstance(box, TInstance):
            lim = self._deref(box.fields.get("strain_limit"))
            target = self._deref(limit_ref)
            if isinstance(lim, TInstance) and isinstance(target, TInstance):
                target.set("kg_value", lim.fields.get("kg_value", 0))

    def _builtin_execute_asm(self, asm_code: Any, env: Optional[Dict[str, Any]] = None):
        lookup = env if env is not None else self.globals
        if isinstance(asm_code, ParseNode):
            code = asm_code.text
        else:
            code = str(self._deref(asm_code)).strip()

        self._op(f"execute_asm: {code!r}")
        m_mov = re.search(r"mov\s+(EAX|EBX|ECX|EDX)\s*,\s*([A-Za-z_]\w*|0x[0-9a-fA-F]+|\d+)", code, re.IGNORECASE)
        if m_mov:
            reg = m_mov.group(1).upper()
            operand = m_mov.group(2)
            target_inst = lookup.get(operand) or self.globals.get(operand)
            if isinstance(target_inst, TInstance):
                self.registers[reg] = target_inst.fields.get("addr", 0)
            else:
                self.registers[reg] = int(operand, 0)
            self._op(f"  reg {reg} = {self.registers[reg]}")

        m_inc = re.search(r"inc\s+(?:dword\s+ptr\s+)?\[\s*(EAX|EBX|ECX|EDX)\s*\]", code, re.IGNORECASE)
        if m_inc:
            reg = m_inc.group(1).upper()
            addr = self.registers.get(reg, 0)
            if 0 <= addr + 4 <= len(self.memory):
                val = int.from_bytes(self.memory[addr:addr + 4], "little", signed=True)
                self.memory[addr:addr + 4] = (val + 1).to_bytes(4, "little", signed=True)
                self._op(f"  mem[{addr}] = {val + 1}")
                for inst in list(lookup.values()) + list(self.globals.values()):
                    if isinstance(inst, TInstance) and inst.fields.get("addr") == addr:
                        self._sync_from_memory(inst)

    # --- Public Execution API ---
    def run(self):
        seen = set()
        to_index = list(self.files) + list(getattr(self.project, "file_list", []) or [])
        for fc in to_index:
            if id(fc) in seen:
                continue
            seen.add(id(fc))
            self._collect_grammar_rules(fc.scope)
            if fc.name.startswith("stdlib"):
                continue
            self._index_file(fc)

        print(f"[TRACE] files to run: {[fc.name for fc in self.files]}", flush=True)
        for fc in self.files:
            if fc.name.startswith("stdlib") or fc.name in self.executed_files:
                print(f"[TRACE] skip {fc.name}", flush=True)
                continue
            print(f"[TRACE] enter {fc.name}", flush=True)
            try:
                self._execute_top_level(fc)
            except Exception as exc:
                import traceback
                traceback.print_exc()
                print(f"[RUN-ERROR] {fc.name}: {exc}", flush=True)
                continue
            print(f"[TRACE] leave {fc.name}", flush=True)

    def trigger_event(self, event_name: str, *args):
        for triggered in self.causal_links.get(event_name, []):
            arg_toks = [[("word", a, 0, 0, 0)] if isinstance(a, str) else [("number", str(a), 0, 0, 0)] for a in args]
            self._invoke_callable(triggered, arg_toks, self.globals)

    # --- Pass 3: Indexing Declarations & Bodies ---
    def _collect_grammar_rules(self, scope: Scope, seen: Optional[Set[int]] = None):
        seen = seen or set()
        if id(scope) in seen:
            return
        seen.add(id(scope))
        for name, entry in scope.members.items():
            if isinstance(entry, tuple) and entry[0] == "lexical-rule" and entry[1].kind == "lexer":
                self.lexer_rules[name] = (entry[1], scope)
            elif isinstance(entry, tuple) and isinstance(entry[1], Scope):
                self._collect_grammar_rules(entry[1], seen)

    def _invoke_lexer(self, name: str, arg_groups: List[List[tuple]], env: Dict[str, Any]) -> Any:
        rule_entry = self.lexer_rules.get(name)
        if not rule_entry:
            return None
        grule, gscope = rule_entry
        raw_input = str(self._unwrap_scalar(self._eval_expr(arg_groups[0], env)) or "") if arg_groups else ""
        ok, pnode = GrammarEngine(gscope).parse_with_lexer(grule, raw_input, require_full_match=True)
        if not ok or not pnode:
            return None
        cdef = self.lexer_bodies.get(name) or next(
            (v for k, v in self.lexer_bodies.items() if k.endswith(f"::{name}")), None
        )
        if cdef and cdef.body_tokens:
            local_env = dict(self.globals)
            local_env.update(env)
            if cdef.params:
                for _, p_alias, _ in cdef.params:
                    if p_alias:
                        local_env[p_alias] = pnode
                # Also bind the actual variable name when written as `lexer f(sentence rule_type var_name)`
                if len(grule.params) >= 1 and grule.params[0][1]:
                    local_env[grule.params[0][1]] = pnode
            saved_reader = self.reader
            self.reader = None
            try:
                self._exec_block(cdef.body_tokens, local_env, cdef.scope)
            except ReturnSignal as ret:
                return self._unwrap_scalar(ret.value)
            finally:
                self.reader = saved_reader
        return pnode

    def _index_file(self, fc):
        cur = TokenCursor(lex(fc.source), fc.source)
        while not cur.at_end():
            kw = cur.peek()[1]

            if kw == "enum":
                cur.eat("enum")
                ename = cur.eat()[1] if cur.peek()[0] == "word" else None
                if cur.peek()[1] == "(":
                    cur.collect_balanced("(", ")")
                if cur.peek()[1] == ":":
                    cur.eat(":")
                    cur.eat()
                members = []
                if cur.peek()[1] == "{":
                    ebody = cur.collect_balanced("{", "}")
                    ecur = TokenCursor(ebody)
                    while not ecur.at_end():
                        t = ecur.eat()
                        if t[0] in ("word", "opword") or t[1] in ("<", ">", "==", "!=", "<=", ">="):
                            members.append(t[1])
                if ename:
                    self.enums[ename] = members
                if cur.peek()[1] == ";":
                    cur.eat(";")
                continue

            if kw in ("class", "struct"):
                cur.eat()
                cname = cur.eat()[1]
                base_name = None
                if cur.peek()[1] == ":":
                    cur.eat(":")
                    base_name = cur.eat()[1]
                fields_schema: Dict[str, str] = {}
                if base_name and base_name in self.classes:
                    fields_schema.update(self.classes[base_name])
                if cur.peek()[1] == "{":
                    body = cur.collect_balanced("{", "}")
                    bcur = TokenCursor(body)
                    while not bcur.at_end():
                        t0 = bcur.peek()
                        if t0[1] in ("public", "private", "protected") and bcur.peek(1)[1] == ":":
                            bcur.eat()
                            bcur.eat(":")
                            continue
                        if t0[0] == "word" and (bcur.peek(1)[0] == "word" or (bcur.peek(1)[1] == ".." and bcur.peek(2)[0] == "word")):
                            ftype = bcur.eat()[1]
                            if bcur.peek()[1] == "..":
                                bcur.eat("..")
                                ftype += ".."
                            fname = bcur.eat()[1]
                            fields_schema[fname] = ftype
                            while bcur.peek()[1] == ",":
                                bcur.eat(",")
                                fields_schema[bcur.eat()[1]] = ftype
                        bcur.eat()
                self.classes[cname] = fields_schema
                if cur.peek()[1] == "[":
                    attr_toks = cur.collect_balanced("[", "]")
                    acur = TokenCursor(attr_toks)
                    while not acur.at_end():
                        at0 = acur.peek()
                        if at0[1] in ("public", "private", "protected") and acur.peek(1)[1] == ":":
                            acur.eat()
                            acur.eat(":")
                            continue
                        if at0[0] == "word" and (acur.peek(1)[0] == "word" or (acur.peek(1)[1] == ".." and acur.peek(2)[0] == "word")):
                            ftype = acur.eat()[1]
                            if acur.peek()[1] == "..":
                                acur.eat("..")
                                ftype += ".."
                            fname = acur.eat()[1]
                            fields_schema[fname] = ftype
                            while acur.peek()[1] == ",":
                                acur.eat(",")
                                fields_schema[acur.eat()[1]] = ftype
                        acur.eat()
                if cur.peek()[1] == ";":
                    cur.eat(";")
                continue

            if kw in ("proc", "func", "rule", "info", "lexer"):
                kind = cur.eat()[1]
                if kind == "lexer" and cur.peek()[1] == "implicit":
                    cur.eat("implicit")
                enum_vals: List[str] = []
                if kind == "info" and cur.peek()[1] == "{":
                    eb = cur.collect_balanced("{", "}")
                    enum_vals = [t[1] for t in eb if t[0] == "word"]
                owner = None
                name = None
                if cur.peek()[0] == "word":
                    name = cur.eat()[1]
                    if kind in ("func", "rule") and cur.peek()[0] == "word":
                        name = cur.eat()[1]
                    if cur.peek()[1] == "::":
                        cur.eat("::")
                        owner = name
                        name = cur.eat()[1]
                params = []
                if cur.peek()[1] == "(":
                    p_toks = cur.collect_balanced("(", ")")
                    params = self._parse_param_list(p_toks)
                if cur.peek()[1] == "/" and cur.peek(1)[1] == "priority":
                    cur.eat("/")
                    cur.eat("priority")
                    if cur.peek()[1] == "(":
                        cur.collect_balanced("(", ")")
                body_toks = []
                if cur.peek()[1] == "{":
                    body_toks = cur.collect_balanced("{", "}")
                if cur.peek()[1] == ";":
                    cur.eat(";")

                if kind == "info" and enum_vals and not name:
                    for ev_name in enum_vals:
                        cdef = CallableDef(kind, ev_name, owner, params, body_toks, fc.scope, enum_vals)
                        if body_toks or ev_name not in self.callables:
                            self.callables[ev_name] = cdef
                elif name:
                    full_key = f"{owner}::{name}" if owner else name
                    cdef = CallableDef(kind, name, owner, params, body_toks, fc.scope, enum_vals)
                    if kind == "lexer":
                        self.lexer_bodies[full_key] = cdef
                    elif body_toks or full_key not in self.callables:
                        self.callables[full_key] = cdef
                continue

            if cur.peek()[0] == "word" and cur.peek(1)[1] == "::" and cur.peek(2)[1] == "{":
                owner = cur.eat()[1]
                cur.eat("::")
                block = cur.collect_balanced("{", "}")
                self._index_owner_block(owner, block, fc.scope)
                if cur.peek()[1] == ";":
                    cur.eat(";")
                continue

            cur.eat()

    def _index_owner_block(self, owner: str, tokens: List[tuple], scope: Scope):
        cur = TokenCursor(tokens)
        while not cur.at_end():
            kw = cur.peek()[1]
            if kw in ("proc", "func", "rule", "lexer"):
                kind = cur.eat()[1]
                if kind == "lexer" and cur.peek()[1] == "implicit":
                    cur.eat("implicit")
                name = cur.eat()[1]
                params = []
                if cur.peek()[1] == "(":
                    params = self._parse_param_list(cur.collect_balanced("(", ")"))
                if cur.peek()[1] == "/" and cur.peek(1)[1] == "priority":
                    cur.eat("/")
                    cur.eat("priority")
                    if cur.peek()[1] == "(":
                        cur.collect_balanced("(", ")")
                body = cur.collect_balanced("{", "}") if cur.peek()[1] == "{" else []
                if cur.peek()[1] == ";":
                    cur.eat(";")
                full_key = f"{owner}::{name}"
                cdef = CallableDef(kind, name, owner, params, body, scope)
                if kind == "lexer":
                    self.lexer_bodies[full_key] = cdef
                    body_txt = " ".join(t[1] for t in body)
                    m_sem = re.search(r'semantics\s*\(\s*"([^"]+)"\s*\)', body_txt)
                    if m_sem:
                        sem_id = m_sem.group(1)
                        self.semantic_lexers[(owner, name)] = sem_id
                        self.semantic_emitters[(owner, sem_id)] = name
                else:
                    self.callables[full_key] = cdef
            else:
                cur.eat()

    def _parse_param_list(self, tokens: List[tuple]) -> List[Tuple[str, Optional[str], bool]]:
        params = []
        cur = TokenCursor(tokens)
        while not cur.at_end():
            if cur.peek()[1] == ",":
                cur.eat(",")
                continue
            is_out = False
            if cur.peek()[1] in ("out", "local"):
                is_out = cur.eat()[1] == "out"
            if cur.peek()[0] == "word":
                ptype = cur.eat()[1]
                if cur.peek()[1] == "..":
                    cur.eat("..")
                    ptype += ".."
                if cur.peek()[1] in ("&", "*"):
                    cur.eat()
                pname = cur.eat()[1] if cur.peek()[0] == "word" else None
                if ptype in ("sentence", "lexphrase", "lexunion") and cur.peek()[0] == "word":
                    ptype = pname
                    pname = cur.eat()[1]
                params.append((ptype, pname, is_out))
            else:
                cur.eat()
        return params

    # --- Pass 4: Top-Level Execution ---
    def _execute_file_module(self, mod_name: str):
        target_fc = next((f for f in self.files if f.name == mod_name), None)
        if target_fc is None and hasattr(self.project, "files"):
            target_fc = self.project.files.get(mod_name)
            if target_fc is not None and target_fc not in self.files:
                self.files.append(target_fc)
                self._index_file(target_fc)
        if not target_fc:
            return
        if mod_name not in self.executed_files:
            saved_reader, saved_writer = self.reader, self.writer
            before_keys = set(self.globals.keys())
            self._execute_top_level(target_fc)
            new_fields = {k: v for k, v in self.globals.items() if k not in before_keys}
            self.file_envs[mod_name] = TInstance(type_name="file_module", fields=new_fields)
            self.reader, self.writer = saved_reader, saved_writer
        if mod_name in self.file_envs:
            self.globals[mod_name] = self.file_envs[mod_name]

    def _execute_top_level(self, fc):
        self.executed_files.add(fc.name)
        before_keys = set(self.globals.keys())
        self._op(f"=== FILE: {fc.name} ===")
        if any(fc.name.startswith(p) for p in ("run", "test")) or fc.name not in ("fundtype", "lexicals"):
            fname = f"{fc.name}.t" if not fc.name.endswith(".t") else fc.name
            print(f"[FILE: {fname}]", flush=True)
        self.reader = fc.reader
        if fc.writer:
            self.writer = fc.writer

        cur = TokenCursor(lex(fc.source), fc.source)
        while not cur.at_end():
            tok = cur.peek()
            w = tok[1]

            if tok[0] == "word" and cur.peek(1)[1] == "." and cur.peek(2)[0] == "word" and cur.peek(3)[1] in ("+=", "-=", "*=", "/="):
                obj_name = cur.eat()[1]
                cur.eat(".")
                attr = cur.eat()[1]
                op = cur.eat()[1]
                rhs_toks = cur.collect_until((";",))
                if cur.peek()[1] == ";":
                    cur.eat(";")
                obj = self._deref(self.globals.get(obj_name))
                rhs = self._num(self._eval_expr(rhs_toks, self.globals))
                leaf = obj.get(attr) if isinstance(obj, TInstance) else None
                cur_v = self._num(leaf if leaf is not None else 0)
                new_v = {"+=": operator.add, "-=": operator.sub, "*=": operator.mul, "/=": operator.truediv}[op](cur_v, rhs)
                if isinstance(leaf, TInstance) and "val" in leaf.fields:
                    leaf.set("val", new_v)
                    self._sync_to_memory(leaf)
                elif isinstance(obj, TInstance):
                    obj.set(attr, new_v)
                continue

            if w in ("int", "char", "float", "bool", "string", "void") and cur.peek(1)[1] == "(" and cur.peek(2)[1] == "*":
                save_fp = cur.i
                fp_toks = []
                while not cur.at_end() and cur.peek()[1] != ";":
                    fp_toks.append(cur.eat())
                if cur.peek()[1] == ";":
                    cur.eat(";")
                fp_text = " ".join(t[1] for t in fp_toks)
                m_fp = re.search(r"\(\s*\*\s*([A-Za-z_]\w*)\s*\)\s*\(.*\)(?:\s*=\s*&?\s*([A-Za-z_]\w*))?", fp_text)
                if m_fp:
                    self.globals[m_fp.group(1)] = TInstance(type_name="func_ptr", fields={"_name": m_fp.group(1), "val": m_fp.group(2) or ""})
                    continue
                cur.i = save_fp

            if tok[0] == "word" and (w in self.cpp_classes or w in self.cpp_structs) and cur.peek(1)[0] == "word" and cur.peek(2)[1] == "=" and cur.peek(3)[1] == "{":
                cname = cur.eat()[1]
                vname = cur.eat()[1]
                cur.eat("=")
                init_toks = cur.collect_balanced("{", "}")
                if cur.peek()[1] == ";":
                    cur.eat(";")
                if init_toks and init_toks[0][1] == "{":
                    vals = self._eval_expr(init_toks, self.globals)
                    if not isinstance(vals, list):
                        vals = []
                else:
                    vals = [self._unwrap_scalar(self._eval_expr(g, self.globals)) for g in self._split_args(init_toks) if g]
                fields = self.cpp_classes.get(cname, {}).get("fields") or self.cpp_structs.get(cname) or []
                ifields = {"_name": vname, "addr": self.next_addr}
                for idx, (ftype, fname) in enumerate(fields):
                    ival = self._unwrap_scalar(vals[idx]) if idx < len(vals) else 0
                    ifields[fname] = self._alloc_storage(ftype, f"{vname}.{fname}", ival)
                self.globals[vname] = TInstance(type_name=cname, fields=ifields)
                continue

            if w not in ("#", "^") and self._exec_reader_statement(cur, self.globals, fc.scope):
                continue

            if w in ("class", "struct"):
                save_i = cur.i
                raw = self._collect_reader_statement_text(cur)
                import re as _re
                m = _re.match(r"^(class|struct)\s+([A-Za-z_]\w*)(?:\s*:\s*(?:public|private|protected)?\s*([A-Za-z_]\w*))?\s*\{(.*)\}\s*;?$", raw.strip(), _re.DOTALL)
                if m:
                    cname, base_name, body_txt = m.group(2), m.group(3), m.group(4)
                    fields, methods, ctor, dtor = [], {}, None, None
                    if base_name and base_name in self.cpp_classes:
                        fields.extend(self.cpp_classes[base_name]["fields"])
                        methods.update(self.cpp_classes[base_name]["methods"])
                    bcur = TokenCursor(lex(body_txt))
                    fields, methods, ctor, dtor = self._scan_cpp_class_members(cname, bcur, fields, methods, ctor, dtor)
                    self.cpp_classes[cname] = {"fields": fields, "methods": methods, "ctor": ctor, "dtor": dtor}
                    self.cpp_structs[cname] = fields
                    continue
                cur.i = save_i
            if self.reader == "Cpp_processor" and w in ("struct", "class") and self._try_dispatch_reader_lexer(cur, self.globals, fc.scope):
                continue

            if w == "using" and cur.peek(1)[0] == "word":
                cur.eat("using")
                mod_parts = [cur.eat()[1]]
                while cur.peek()[1] == "-" and cur.peek(1)[0] == "word":
                    cur.eat("-")
                    mod_parts[-1] += "-" + cur.eat()[1]
                while cur.peek()[1] == "." and cur.peek(1)[0] == "word":
                    cur.eat(".")
                    mod_parts.append(cur.eat()[1])
                if cur.peek()[1] == ";":
                    cur.eat(";")
                self._execute_file_module(mod_parts[-1])
                continue

            if w in ("class", "struct", "union", "enum", "proc", "func", "rule", "info", "lexer", "communicator", "using", "typedef", "sentence", "lexunion", "extern"):
                cur.collect_until((";", "{"))
                if cur.peek()[1] == "{":
                    cur.collect_balanced("{", "}")
                if cur.peek()[1] == "[":
                    cur.collect_balanced("[", "]")
                if cur.peek()[1] == ";":
                    cur.eat(";")
                continue

            if tok[0] == "word" and cur.peek(1)[1] == "::" and cur.peek(2)[1] == "{":
                cur.eat()
                cur.eat("::")
                cur.collect_balanced("{", "}")
                if cur.peek()[1] == ";":
                    cur.eat(";")
                continue

            if w in ("_reader", "_writer") and cur.peek(1)[1] == ":=":
                role = cur.eat()[1]
                cur.eat(":=")
                comm = cur.eat()[1]
                if cur.peek()[1] == ";":
                    cur.eat(";")
                if role == "_reader":
                    self.reader = comm
                else:
                    self.writer = comm
                self._op(f"set {role} := {comm}")
                continue
            _decl_head = w in ("int", "char", "float", "bool", "string", "void", "auto", "list", "dict")
            if tok[0] == "word" and cur.peek(1)[1] == "." and cur.peek(2)[0] == "word" and cur.peek(3)[1] == "(":
                obj_name = cur.eat()[1]
                cur.eat(".")
                method_name = cur.eat()[1]
                arg_toks = cur.collect_balanced("(", ")")
                if cur.peek()[1] == ";": cur.eat(";")
                obj = self._deref(self.globals.get(obj_name))
                if isinstance(obj, TInstance) and obj.type_name in self.cpp_classes:
                    cinfo = self.cpp_classes[obj.type_name]
                    if method_name in cinfo["methods"]:
                        rtype, params, body = cinfo["methods"][method_name]
                        arg_groups = self._split_args(arg_toks)
                        self._invoke_cpp_callable(method_name, params, body, arg_groups, self.globals, this_inst=obj)
                continue
            if w in ("class", "struct"):
                save_i = cur.i
                raw = self._collect_reader_statement_text(cur)
                import re as _re
                m = _re.match(r"^(class|struct)\s+([A-Za-z_]\w*)(?:\s*:\s*(?:public|private|protected)?\s*([A-Za-z_]\w*))?\s*\{(.*)\}\s*;?$", raw.strip(), _re.DOTALL)
                if m:
                    cname, base_name, body_txt = m.group(2), m.group(3), m.group(4)
                    fields, methods, ctor, dtor = [], {}, None, None
                    if base_name and base_name in self.cpp_classes:
                        fields.extend(self.cpp_classes[base_name]["fields"])
                        methods.update(self.cpp_classes[base_name]["methods"])
                        dtor = self.cpp_classes[base_name].get("dtor")
                    bcur = TokenCursor(lex(body_txt))
                    fields, methods, ctor, dtor = self._scan_cpp_class_members(cname, bcur, fields, methods, ctor, dtor)
                    self.cpp_classes[cname] = {"fields": fields, "methods": methods, "ctor": ctor, "dtor": dtor}
                    continue
                cur.i = save_i
            if w in ("int", "char", "float", "bool", "string", "void") and cur.peek(1)[0] == "word" and cur.peek(2)[1] == "(":
                save_i = cur.i
                raw = self._collect_reader_statement_text(cur)
                import re as _re
                m = _re.match(r"^(int|char|float|bool|string|void)\s*\*?\s*([A-Za-z_]\w*)\s*\((.*?)\)\s*(\{.*\})\s*;?$", raw.strip(), _re.DOTALL)
                if m:
                    ret_type, fname, params_str, body_str = m.group(1), m.group(2), m.group(3), m.group(4)
                    self.cpp_funcs[fname] = (ret_type, self._parse_cpp_params(lex(params_str)), lex(body_str)[1:-1])
                    continue
                cur.i = save_i
            if self.reader and w not in ("#", "^") and not _decl_head and self._try_dispatch_reader_lexer(cur, self.globals, fc.scope):
                continue
            if _decl_head and self.reader == "Cpp_processor":
                if self._exec_cpp_innate_fallback(cur, self.globals, fc.scope):
                    continue

            if tok[0] == "word" and w in self.classes and cur.peek(1)[0] == "word":
                tname = cur.eat()[1]
                iname = cur.eat()[1]
                self._op(f"instantiate {tname} {iname}")
                self.globals[iname] = self._instantiate(tname, iname)
                while cur.peek()[1] == ",":
                    cur.eat(",")
                    next_name = cur.eat()[1]
                    self._op(f"instantiate {tname} {next_name}")
                    self.globals[next_name] = self._instantiate(tname, next_name)
                if cur.peek()[1] == ";":
                    cur.eat(";")
                continue

            if tok[0] == "word" and w in self.globals and cur.peek(1)[1] == "." and cur.peek(2)[1] == "{":
                iname = cur.eat()[1]
                cur.eat(".")
                assigns = cur.collect_balanced("{", "}")
                if cur.peek()[1] == ";":
                    cur.eat(";")
                self._op(f"field_block {iname}.{{...}}")
                self._exec_field_block(self.globals[iname], assigns, self.globals)
                continue

            if tok[0] == "word" and w in self.globals and cur.peek(1)[1] == ".":
                save_i = cur.i
                root_name = cur.eat()[1]
                target = self._deref(self.globals[root_name])
                while cur.peek()[1] == "." and cur.peek(1)[0] == "word":
                    cur.eat(".")
                    attr = cur.eat()[1]
                    if cur.peek()[1] == "." and cur.peek(1)[1] == "{":
                        target = self._deref(target.get(attr))
                        break
                    elif cur.peek()[1] in ("+=", "-=", "*=", "/="):
                        op = cur.eat()[1]
                        val_toks = cur.collect_until((";",))
                        if cur.peek()[1] == ";":
                            cur.eat(";")
                        rhs = self._num(self._eval_expr(val_toks, self.globals))
                        leaf = target.get(attr) if isinstance(target, TInstance) else None
                        cur_v = self._num(leaf if leaf is not None else 0)
                        new_v = {"+=": operator.add, "-=": operator.sub, "*=": operator.mul, "/=": operator.truediv}[op](cur_v, rhs)
                        if isinstance(leaf, TInstance) and "val" in leaf.fields:
                            leaf.set("val", new_v)
                            self._sync_to_memory(leaf)
                        elif isinstance(target, TInstance):
                            target.set(attr, new_v)
                        target = None
                        break
                    elif cur.peek()[1] == "=":
                        val_toks = cur.collect_until((";",))
                        if cur.peek()[1] == ";":
                            cur.eat(";")
                        val = self._eval_expr(val_toks[1:], self.globals)
                        self._op(f"assign {root_name}...{attr} = {val}")
                        target.set(attr, val)
                        target = None
                        break
                    else:
                        target = self._deref(target.get(attr))
                if target is not None and cur.peek()[1] == "." and cur.peek(1)[1] == "{":
                    cur.eat(".")
                    assigns = cur.collect_balanced("{", "}")
                    if cur.peek()[1] == ";":
                        cur.eat(";")
                    self._op(f"nested_field_block {root_name}...{{...}}")
                    self._exec_field_block(target, assigns, self.globals)
                    continue
                elif target is None:
                    continue
                else:
                    cur.i = save_i

            if tok[0] == "word" and cur.peek(1)[1] == "(" and self._looks_like_causal(cur):
                ev_name = cur.eat()[1]
                cur.collect_balanced("(", ")")
                cur.eat("=>")
                eff_name = cur.eat()[1]
                if cur.peek()[1] == "(":
                    cur.collect_balanced("(", ")")
                if cur.peek()[1] == ";":
                    cur.eat(";")
                self._op(f"causal_link {ev_name} => {eff_name}")
                self.causal_links.setdefault(ev_name, []).append(eff_name)
                continue

            if w == "#":
                cur.eat("#")
                self._op(f"imperative # {cur.peek()[1]}")
                self._exec_statement(cur, self.globals, fc.scope)
                continue

            if tok[0] == "word" and w in self.callables and self.callables[w].kind == "rule":
                self._op(f"rule_call {w}")
                self._exec_statement(cur, self.globals, fc.scope)
                continue

            if tok[0] == "word" and (w in self.builtins or w in self.cpp_funcs) and cur.peek(1)[1] == "(":
                self._op(f"builtin_call {w}")
                self._exec_statement(cur, self.globals, fc.scope)
                continue

            if w == "for" and self.reader == "Cpp_processor":
                self._exec_statement(cur, self.globals, fc.scope)
                continue
            if tok[0] == "word" and cur.peek(1)[1] == "[" and w in self.globals:
                self._exec_statement(cur, self.globals, fc.scope)
                continue

            skipped = cur.collect_until((";",))
            if cur.peek()[1] == ";":
                cur.eat(";")
            if skipped:
                self._op(f"skip_indicative: {' '.join(t[1] for t in skipped[:8])}")
        new_fields = {k: v for k, v in self.globals.items() if k not in before_keys}
        self.file_envs[fc.name] = TInstance(type_name="file_module", fields=new_fields)
        self.globals[fc.name] = self.file_envs[fc.name]

    def _looks_like_causal(self, cur: TokenCursor) -> bool:
        k = 2
        depth = 1
        while cur.peek(k)[1] is not None and depth > 0:
            if cur.peek(k)[1] == "(":
                depth += 1
            elif cur.peek(k)[1] == ")":
                depth -= 1
            k += 1
        return cur.peek(k)[1] == "=>"

    def _instantiate(self, type_name: str, inst_name: str = "", visited: Optional[Set[str]] = None) -> Any:
        if type_name.endswith(".."):
            return []
        if type_name in ("int", "char", "float", "bool") and type_name in self.classes:
            return self._alloc_storage(type_name, inst_name, 0)
        if type_name in ("int", "integer"):
            return 0
        if type_name == "float":
            return 0.0
        if type_name == "bool":
            return False
        if type_name == "string":
            return ""
        visited = set(visited) if visited else set()
        if type_name in visited:
            return None
        visited.add(type_name)
        inst = TInstance(type_name=type_name, fields={"_name": inst_name, "contents": []})
        for fname, ftype in self.classes.get(type_name, {}).items():
            inst.fields[fname] = self._instantiate(ftype, fname, visited)
        return inst

    def _exec_field_block(self, inst: TInstance, tokens: List[tuple], env: Dict[str, Any]):
        inst = self._deref(inst)
        cur = TokenCursor(tokens)
        while not cur.at_end():
            if cur.peek()[1] == ";":
                cur.eat(";")
                continue
            fname = cur.eat()[1]
            cur.eat("=")
            val_toks = cur.collect_until((";",))
            if cur.peek()[1] == ";":
                cur.eat(";")
            val = self._eval_expr(val_toks, env)
            self._op(f"  field {fname} = {val}")
            inst.set(fname, val)

    # --- Imperative Statement & Block Execution ---
    def _exec_block(self, tokens: List[tuple], env: Dict[str, Any], scope: Scope):
        cur = TokenCursor(tokens)
        while not cur.at_end():
            if cur.peek()[1] == ";":
                cur.eat(";")
                continue
            if cur.peek()[1] == "#":
                cur.eat("#")
            self._exec_statement(cur, env, scope)

    def _exec_statement(self, cur: TokenCursor, env: Dict[str, Any], scope: Scope):
        tok = cur.peek()
        w = tok[1]

        if w == "^":
            cur.collect_until((";",))
            if cur.peek()[1] == ";":
                cur.eat(";")
            return

        if w in ("_reader", "_writer") and cur.peek(1)[1] == ":=":
            role = cur.eat()[1]
            cur.eat(":=")
            comm = cur.eat()[1]
            if cur.peek()[1] == ";":
                cur.eat(";")
            if role == "_reader":
                self.reader = comm
            else:
                self.writer = comm
            self._op(f"set {role} := {comm}")
            return

        if self.reader and self._try_dispatch_reader_lexer(cur, env, scope):
            return

        if tok[0] == "word" and (w in self.classes or w in ("int", "char", "float", "bool", "string", "list", "dict")) and cur.peek(1)[0] == "word":
            tname = cur.eat()[1]
            vname = cur.eat()[1]
            init_val = 0
            if cur.peek()[1] == "=":
                cur.eat("=")
                init_val = self._eval_expr(cur.collect_until((";",)), env)
            if cur.peek()[1] == ";":
                cur.eat(";")
            env[vname] = ([] if tname == "list" else ({} if tname == "dict" else (self._alloc_storage(tname, vname, self._unwrap_scalar(init_val)) if tname in ("int", "char", "float", "bool", "string") else self._instantiate(tname, vname))))
            return

        if w == "if":
            cur.eat("if")
            cond_toks = cur.collect_balanced("(", ")")
            then_toks = cur.collect_balanced("{", "}") if cur.peek()[1] == "{" else cur.collect_until((";",))
            if cur.peek()[1] == ";":
                cur.eat(";")
            else_toks = []
            if cur.peek()[1] == "else":
                cur.eat("else")
                else_toks = cur.collect_balanced("{", "}") if cur.peek()[1] == "{" else cur.collect_until((";",))
                if cur.peek()[1] == ";":
                    cur.eat(";")
            cond_res = bool(self._eval_expr(cond_toks, env))
            self._op(f"if ({' '.join(t[1] for t in cond_toks)}) -> {cond_res}")
            if cond_res:
                self._exec_block(then_toks, env, scope)
            elif else_toks:
                self._exec_block(else_toks, env, scope)
            return

        if w == "do":
            cur.eat("do")
            body_toks = cur.collect_balanced("{", "}")
            cur.eat("while")
            cond_toks = cur.collect_balanced("(", ")")
            if cur.peek()[1] == ";":
                cur.eat(";")
            while True:
                try:
                    self._exec_block(body_toks, env, scope)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                if not self._eval_expr(cond_toks, env):
                    break
            return

        if w == "switch":
            cur.eat("switch")
            expr_toks = cur.collect_balanced("(", ")")
            body_toks = cur.collect_balanced("{", "}")
            if cur.peek()[1] == ";":
                cur.eat(";")
            sw_val = self._unwrap_scalar(self._eval_expr(expr_toks, env))
            scur = TokenCursor(body_toks)
            entries = []
            while not scur.at_end():
                if scur.peek()[1] == "case":
                    scur.eat("case")
                    c_toks = scur.collect_until((":",))
                    if scur.peek()[1] == ":":
                        scur.eat(":")
                    c_val = self._unwrap_scalar(self._eval_expr(c_toks, env))
                    entries.append(("case", c_val, []))
                elif scur.peek()[1] == "default":
                    scur.eat("default")
                    if scur.peek()[1] == ":":
                        scur.eat(":")
                    entries.append(("default", None, []))
                else:
                    tok = scur.eat()
                    if entries:
                        entries[-1][2].append(tok)
            start_idx = next((i for i, e in enumerate(entries) if e[0] == "case" and e[1] == sw_val), None)
            if start_idx is None:
                start_idx = next((i for i, e in enumerate(entries) if e[0] == "default"), None)
            if start_idx is not None:
                try:
                    for _, _, blk in entries[start_idx:]:
                        self._exec_block(blk, env, scope)
                except BreakSignal:
                    pass
            return

        if w == "while":
            cur.eat("while")
            cond_toks = cur.collect_balanced("(", ")")
            body_toks = cur.collect_balanced("{", "}")
            if cur.peek()[1] == ";":
                cur.eat(";")
            self._op(f"while ({' '.join(t[1] for t in cond_toks)})")
            while self._eval_expr(cond_toks, env):
                try:
                    self._exec_block(body_toks, env, scope)
                except ContinueSignal:
                    continue
                except BreakSignal:
                    break
            return

        if w == "for":
            cur.eat("for")
            header = cur.collect_balanced("(", ")")
            body_toks = cur.collect_balanced("{", "}")
            if cur.peek()[1] == ";":
                cur.eat(";")
            in_idx = next((i for i, t in enumerate(header) if t[1] == "in"), -1)
            if in_idx > 0 and not any(t[1] == ";" for t in header):
                var_name = [t[1] for t in header[:in_idx] if t[0] == "word"][-1]
                iterable = self._unwrap_scalar(self._eval_expr(header[in_idx + 1:], env)) or []
                for item in iterable:
                    env[var_name] = item
                    try:
                        self._exec_block(body_toks, env, scope)
                    except ContinueSignal:
                        continue
                    except BreakSignal:
                        break
                return
            hcur = TokenCursor(header)
            init_toks = hcur.collect_until((";",))
            if hcur.peek()[1] == ";":
                hcur.eat(";")
            cond_toks = hcur.collect_until((";",))
            if hcur.peek()[1] == ";":
                hcur.eat(";")
            step_toks = hcur.collect_until((";",))
            if init_toks:
                self._exec_block(init_toks + [("special", ";", 0, 0, 0)], env, scope)
            while not cond_toks or self._eval_expr(cond_toks, env):
                try:
                    self._exec_block(body_toks, env, scope)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                if step_toks:
                    self._exec_block(step_toks + [("special", ";", 0, 0, 0)], env, scope)
            return

        if w == "break":
            cur.eat("break")
            if cur.peek()[1] == ";":
                cur.eat(";")
            raise BreakSignal()

        if w == "continue":
            cur.eat("continue")
            if cur.peek()[1] == ";":
                cur.eat(";")
            raise ContinueSignal()

        if w == "throw":
            cur.eat("throw")
            expr_toks = cur.collect_until((";",))
            if cur.peek()[1] == ";":
                cur.eat(";")
            val = self._unwrap_scalar(self._eval_expr(expr_toks, env)) if expr_toks else None
            self._op(f"throw {val!r}")
            raise ThrowSignal(val)

        if w == "try":
            cur.eat("try")
            try_toks = cur.collect_balanced("{", "}")
            catches = []
            while cur.peek()[1] == "catch":
                cur.eat("catch")
                c_params = cur.collect_balanced("(", ")") if cur.peek()[1] == "(" else []
                c_body = cur.collect_balanced("{", "}")
                catches.append((c_params, c_body))
            if cur.peek()[1] == ";":
                cur.eat(";")
            try:
                self._exec_block(try_toks, env, scope)
            except (ThrowSignal, ValueError) as exc:
                if not isinstance(exc, ThrowSignal):
                    exc = ThrowSignal(str(exc))
                handled = False
                for c_params, c_body in catches:
                    words = [t[1] for t in c_params if t[0] == "word"]
                    is_catch_all = any(t[1] == "..." for t in c_params) or not words
                    if is_catch_all:
                        self._exec_block(c_body, env, scope)
                        handled = True
                        break
                    ctype, cname = words[0], words[-1]
                    val = exc.value
                    type_ok = (
                        (ctype == "int" and isinstance(val, int) and not isinstance(val, bool))
                        or (ctype == "float" and isinstance(val, (int, float)))
                        or (ctype == "string" and isinstance(val, str))
                        or (ctype == "bool" and isinstance(val, bool))
                        or (isinstance(val, TInstance) and val.type_name == ctype)
                    )
                    if type_ok:
                        env[cname] = val if isinstance(val, TInstance) else self._alloc_storage(ctype, cname, val)
                        self._exec_block(c_body, env, scope)
                        handled = True
                        break
                if not handled:
                    raise
            return

        if w == "=>":
            cur.eat("=>")
            expr_toks = cur.collect_until((";",))
            if cur.peek()[1] == ";":
                cur.eat(";")
            val = self._unwrap_scalar(self._eval_expr(expr_toks, env)) if expr_toks else None
            self._op(f"causal_return => {val}")
            raise ReturnSignal(val)

        if tok[0] == "word" and w in env and cur.peek(1)[1] == "." and cur.peek(2)[1] == "{":
            iname = cur.eat()[1]
            cur.eat(".")
            assigns = cur.collect_balanced("{", "}")
            if cur.peek()[1] == ";":
                cur.eat(";")
            self._exec_field_block(env[iname], assigns, env)
            return

        if w == "return":
            cur.eat("return")
            expr_toks = cur.collect_until((";",))
            if cur.peek()[1] == ";":
                cur.eat(";")
            val = self._eval_expr(expr_toks, env) if expr_toks else None
            self._op(f"return {val}")
            raise ReturnSignal(val)

        stmt_toks = cur.collect_until((";",))
        if cur.peek()[1] == ";":
            cur.eat(";")
        if not stmt_toks:
            return

        if len(stmt_toks) == 2 and stmt_toks[0][0] == "word" and stmt_toks[1][1] in ("++", "--"):
            delta = 1 if stmt_toks[1][1] == "++" else -1
            cur_v = self._unwrap_scalar(env.get(stmt_toks[0][1])) or 0
            self._assign_lhs([stmt_toks[0]], cur_v + delta, env)
            return

        depth = 0
        for idx, t in enumerate(stmt_toks):
            if t[1] in ("(", "[", "{"):
                depth += 1
            elif t[1] in (")", "]", "}"):
                depth -= 1
            elif depth == 0 and t[1] in ("=", "+=", "-=", "*=", "/="):
                lhs = stmt_toks[:idx]
                rhs = stmt_toks[idx + 1:]
                val = self._eval_expr(rhs, env)
                if t[1] != "=":
                    cur_v = self._num(self._eval_expr(lhs, env))
                    val = self._num(val)
                    op_map = {"+=": operator.add, "-=": operator.sub, "*=": operator.mul, "/=": operator.truediv}
                    val = op_map[t[1]](cur_v, val)
                self._op(f"assign {' '.join(x[1] for x in lhs)} {t[1]} {val}")
                self._assign_lhs(lhs, val, env)
                return

        self._eval_expr(stmt_toks, env)

    # --- Executable Lexer Bridge (`GrammarEngine` -> `ParseNode` -> Innate Processor) ---
    def _resolve_communicator_scope(self, name: str, scope: Scope) -> Optional[Scope]:
        comm = getattr(self.project, "communicators", {}).get(name)
        if isinstance(comm, Scope):
            return comm
        _, comm_entry = scope.resolve(name)
        if comm_entry and isinstance(comm_entry[1], Scope):
            return comm_entry[1]
        _, comm_entry = self.project.scope.resolve(name)
        if comm_entry and isinstance(comm_entry[1], Scope):
            return comm_entry[1]
        return None

    def _try_dispatch_reader_lexer(self, cur: TokenCursor, env: Dict[str, Any], scope: Scope) -> bool:
        comm_scope = self._resolve_communicator_scope(self.reader, scope)
        if not comm_scope:
            # no communicator loaded (API session): still register plain C++ functions
            if self.reader == "Cpp_processor":
                save_i = cur.i
                raw_stmt = self._collect_reader_statement_text(cur)
                m_fn = re.match(
                    r"^(int|char|float|bool|string|void)\s*\*?\s*([A-Za-z_]\w*)\s*\((.*?)\)\s*(\{.*\})\s*;?$",
                    raw_stmt.strip(), re.DOTALL,
                )
                if m_fn:
                    ret_type, fname, params_str, body_str = m_fn.group(1), m_fn.group(2), m_fn.group(3), m_fn.group(4)
                    self.cpp_funcs[fname] = (ret_type, self._parse_cpp_params(lex(params_str)), lex(body_str)[1:-1])
                    return True
                cur.i = save_i
            return False

        engine = GrammarEngine(comm_scope)
        save_i = cur.i
        raw_stmt = self._collect_reader_statement_text(cur)
        if not raw_stmt:
            cur.i = save_i
            return False

        self._op(f"reader[{self.reader}] stmt: {raw_stmt!r}")
        if self.reader == "Cpp_processor":
            m_star = re.match(r"^\*\s*([A-Za-z_]\w*)\s*=\s*(.+);?$", raw_stmt.strip())
            if m_star:
                pname, rhs_src = m_star.group(1), m_star.group(2).rstrip(";").strip()
                rhs_val = self._unwrap_scalar(self._eval_expr(lex(rhs_src), env))
                ptr_obj = env.get(pname)
                addr = self._unwrap_scalar(ptr_obj) or 0
                try:
                    addr = int(addr)
                except (TypeError, ValueError):
                    addr = 0
                if isinstance(rhs_val, (int, float)):
                    rhs_val = int(rhs_val)
                    if 0 <= addr + 4 <= len(self.memory):
                        self.memory[addr:addr + 4] = rhs_val.to_bytes(4, "little", signed=True)
                    for inst in list(env.values()):
                        if isinstance(inst, TInstance) and inst.fields.get("addr") == addr:
                            inst.set("val", rhs_val)
                            self._sync_to_memory(inst)
                self._op(f"  star_assign *{pname} = {rhs_val} @ {addr}")
                return True

        if self.reader == "Cpp_processor":
            m_fptr_early = re.match(
                r"^(int|char|float|bool|string|void)\s*\(\s*\*\s*([A-Za-z_]\w*)\s*\)\s*\([^)]*\)(?:\s*=\s*&?\s*([A-Za-z_]\w*))?\s*;$",
                raw_stmt.strip(),
            )
            if m_fptr_early:
                pname, target_fn = m_fptr_early.group(2), m_fptr_early.group(3) or ""
                env[pname] = TInstance(type_name="func_ptr", fields={"_name": pname, "val": target_fn})
                self._op(f"  alloc_func_ptr {pname} -> {target_fn!r}")
                return True

        # 1. Keyword-anchored lexer call (`while (...) { ... }`, `if (...) { ... }`, `_asm { ... }`)
        # Cpp_processor is executed by the innate fallback below, not by the reader lexer.
        if self.reader != "Cpp_processor":
            first_word = raw_stmt.split()[0] if raw_stmt.split() else ""
            _, lex_entry = comm_scope.resolve(first_word)
            if lex_entry and lex_entry[0] == "lexical-rule" and lex_entry[1].kind == "lexer" and not lex_entry[1].implicit:
                ok, parse_node = engine.parse_with_lexer(lex_entry[1], raw_stmt, require_full_match=True)
                self._op(f"  explicit_lexer {first_word!r} -> ok={ok}")
                if ok and parse_node:
                    self._execute_innate_node(first_word, parse_node, env, scope)
                    return True

        if self.reader == "Cpp_processor":
            clean_s = raw_stmt.strip()
            m_del = re.match(r"^delete(?:\s*\[\s*\])?\s+([A-Za-z_]\w*)\s*;$", clean_s)
            if m_del:
                vname = m_del.group(1)
                addr = self._unwrap_scalar(env.get(vname)) or 0
                inst = self.heap_allocs.get(addr)
                if isinstance(inst, TInstance) and inst.type_name in self.cpp_classes:
                    dtor_toks = self.cpp_classes[inst.type_name].get("dtor")
                    if dtor_toks:
                        self._invoke_cpp_callable(f"~{inst.type_name}", [], dtor_toks, [], env, this_inst=inst)
                self.heap_allocs.pop(addr, None)
                if isinstance(env.get(vname), TInstance):
                    env[vname].set("val", 0)
                return True
            m_using = re.match(r"^using\s+([A-Za-z0-9_.-]+)\s*;$", clean_s)
            if m_using:
                mod_name = m_using.group(1).split(".")[-1]
                self._execute_file_module(mod_name)
                return True
            m_fptr = re.match(
                r"^(int|char|float|bool|string|void)\s*\(\s*\*\s*([A-Za-z_]\w*)\s*\)\s*\([^)]*\)(?:\s*=\s*&?\s*([A-Za-z_]\w*))?\s*;$",
                raw_stmt.strip(),
            )
            if m_fptr:
                pname, target_fn = m_fptr.group(2), m_fptr.group(3) or ""
                env[pname] = TInstance(type_name="func_ptr", fields={"_name": pname, "val": target_fn})
                self._op(f"  alloc_func_ptr {pname} -> {target_fn!r}")
                return True
            m_cls = re.match(r"^(class|struct)\s+([A-Za-z_]\w*)(?:\s*:\s*(?:public|private|protected)?\s*([A-Za-z_]\w*))?\s*\{(.*)\}\s*;$", clean_s, re.DOTALL)
            if m_cls:
                cname, base_name, body_txt = m_cls.group(2), m_cls.group(3), m_cls.group(4)
                fields, methods, ctor, dtor = [], {}, None, None
                if base_name and base_name in self.cpp_classes:
                    fields.extend(self.cpp_classes[base_name]["fields"])
                    methods.update(self.cpp_classes[base_name]["methods"])
                    dtor = self.cpp_classes[base_name].get("dtor")
                bcur = TokenCursor(lex(body_txt))
                while not bcur.at_end():
                    if bcur.peek()[1] in ("public", "private", "protected") and bcur.peek(1)[1] == ":":
                        bcur.eat(); bcur.eat(":"); continue
                    if bcur.peek()[1] == cname and bcur.peek(1)[1] == "(":
                        bcur.eat()
                        ptoks = bcur.collect_balanced("(", ")")
                        btoks = bcur.collect_balanced("{", "}")
                        if bcur.peek()[1] == ";": bcur.eat(";")
                        ctor = (self._parse_cpp_params(ptoks), btoks); continue
                    if bcur.peek()[1] == "~" and bcur.peek(1)[1] == cname and bcur.peek(2)[1] == "(":
                        bcur.eat("~"); bcur.eat(cname)
                        bcur.collect_balanced("(", ")")
                        btoks = bcur.collect_balanced("{", "}")
                        if bcur.peek()[1] == ";": bcur.eat(";")
                        dtor = btoks; continue
                    if bcur.peek()[0] == "word" and bcur.peek(1)[1] == "operator":
                        rtype = bcur.eat()[1]
                        bcur.eat("operator")
                        op_sym = bcur.eat()[1]
                        ptoks = bcur.collect_balanced("(", ")")
                        btoks = bcur.collect_balanced("{", "}")
                        if bcur.peek()[1] == ";": bcur.eat(";")
                        methods[f"operator{op_sym}"] = (rtype, self._parse_cpp_params(ptoks), btoks); continue
                    if bcur.peek()[0] == "word" and bcur.peek(1)[0] == "word" and bcur.peek(2)[1] == "(":
                        rtype, mname = bcur.eat()[1], bcur.eat()[1]
                        ptoks = bcur.collect_balanced("(", ")")
                        if bcur.peek()[1] == "{":
                            btoks = bcur.collect_balanced("{", "}")
                            methods[mname] = (rtype, self._parse_cpp_params(ptoks), btoks)
                        else:
                            bcur.collect_until((";",))
                        if bcur.peek()[1] == ";": bcur.eat(";")
                        continue
                    if bcur.peek()[0] == "word" and bcur.peek(1)[0] == "word":
                        ftype, fname = bcur.eat()[1], bcur.eat()[1]
                        fields.append((ftype, fname))
                        while bcur.peek()[1] == ",":
                            bcur.eat(","); fields.append((ftype, bcur.eat()[1]))
                        if bcur.peek()[1] == ";": bcur.eat(";")
                        continue
                    bcur.eat()
                self.cpp_classes[cname] = {"fields": fields, "methods": methods, "ctor": ctor, "dtor": dtor}
                self.cpp_structs[cname] = fields
                return True

            m_cinst = re.match(r"^([A-Za-z_]\w*)\s+([A-Za-z_]\w*)\s*(?:\((.*)\))?\s*;$", clean_s, re.DOTALL)
            if m_cinst and m_cinst.group(1) in self.cpp_classes:
                cname, vname, arg_str = m_cinst.group(1), m_cinst.group(2), m_cinst.group(3)
                cinfo = self.cpp_classes[cname]
                base_addr = self.next_addr
                ifields = {"_name": vname, "addr": base_addr}
                for ftype, fname in cinfo["fields"]:
                    ifields[fname] = self._alloc_storage(ftype, f"{vname}.{fname}", 0)
                inst = TInstance(type_name=cname, fields=ifields)
                env[vname] = inst
                if cinfo["ctor"]:
                    agrps = self._split_args(lex(arg_str)) if arg_str and arg_str.strip() else []
                    try:
                        self._invoke_cpp_callable(cname, cinfo["ctor"][0], cinfo["ctor"][1], agrps, env, this_inst=inst)
                    except Exception as e:
                        import traceback
                        traceback.print_exc()
                        raise
                return True

            m_struct = re.match(r"^struct\s+([A-Za-z_]\w*)\s*\{(.*)\}\s*;$", clean_s, re.DOTALL)
            if m_struct:
                sname, sbody = m_struct.group(1), m_struct.group(2)
                sfields: List[Tuple[str, str]] = []
                for part in sbody.split(";"):
                    words = [t[1] for t in lex(part) if t[0] == "word"]
                    if len(words) >= 2:
                        ftype = words[0]
                        for fname in words[1:]:
                            sfields.append((ftype, fname))
                self.cpp_structs[sname] = sfields
                self._op(f"  register_cpp_struct {sname} {sfields}")
                return True

            m_sinst = re.match(r"^([A-Za-z_]\w*)\s+([A-Za-z_]\w*)(?:\s*=\s*\{(.*)\})?\s*;$", clean_s, re.DOTALL)
            if m_sinst and m_sinst.group(1) in self.cpp_structs:
                sname, vname, init_body = m_sinst.group(1), m_sinst.group(2), m_sinst.group(3)
                sfields = self.cpp_structs[sname]
                init_vals = []
                if init_body is not None:
                    for grp in self._split_args(lex(init_body)):
                        if grp:
                            init_vals.append(self._unwrap_scalar(self._eval_expr(grp, env)))
                base_addr = self.next_addr
                inst_fields: Dict[str, Any] = {"_name": vname, "addr": base_addr}
                for idx, (ftype, fname) in enumerate(sfields):
                    ival = init_vals[idx] if idx < len(init_vals) else 0
                    inst_fields[fname] = self._alloc_storage(ftype, f"{vname}.{fname}", ival)
                inst_fields["size"] = self.next_addr - base_addr
                env[vname] = TInstance(type_name=sname, fields=inst_fields)
                self._op(f"  alloc_cpp_struct {sname} {vname} @ addr={base_addr}")
                return True

            m_copy = re.match(r"^([A-Za-z_]\w*)\s+([A-Za-z_]\w*)\s*=\s*(.+);$", clean_s, re.DOTALL)
            if m_copy and (m_copy.group(1) in self.cpp_classes or m_copy.group(1) in self.cpp_structs):
                cname, vname, rhs = m_copy.group(1), m_copy.group(2), m_copy.group(3).strip()
                fields = self.cpp_classes.get(cname, {}).get("fields") or self.cpp_structs.get(cname) or []
                if rhs.startswith("{") and rhs.endswith("}"):
                    init_vals = []
                    for grp in self._split_args(lex(rhs[1:-1])):
                        if grp:
                            init_vals.append(self._unwrap_scalar(self._eval_expr(grp, env)))
                    base_addr = self.next_addr
                    ifields = {"_name": vname, "addr": base_addr}
                    for idx, (ftype, fname) in enumerate(fields):
                        ival = init_vals[idx] if idx < len(init_vals) else 0
                        ifields[fname] = self._alloc_storage(ftype, f"{vname}.{fname}", ival)
                    env[vname] = TInstance(type_name=cname, fields=ifields)
                    return True
                val = self._deref(self._eval_expr(lex(rhs), env))
                if isinstance(val, TInstance) and val.type_name == cname:
                    env[vname] = val
                    return True

        # 2. Shape-based implicit lexer matching (`int x = 3;`, `sum = sum + x;`, `foo(a);`)
        if self.reader != "Cpp_processor":
            lexer_name, parse_node = engine.try_implicit_lexers(raw_stmt)
            self._op(f"  implicit_lexer -> {lexer_name!r}")
            if lexer_name and parse_node:
                self._execute_innate_node(lexer_name, parse_node, env, scope)
                return True

        # 3. Direct C++ innate fallback when `Cpp_processor` is active
        if self.reader == "Cpp_processor":
            m_fn = re.match(
                r"^(int|char|float|bool|string|void)\s*\*?\s*([A-Za-z_]\w*)\s*\((.*?)\)\s*(\{.*\})\s*;?$",
                raw_stmt.strip(),
                re.DOTALL,
            )
            if m_fn:
                ret_type, fname, params_str, body_str = m_fn.group(1), m_fn.group(2), m_fn.group(3), m_fn.group(4)
                self.cpp_funcs[fname] = (ret_type, self._parse_cpp_params(lex(params_str)), lex(body_str)[1:-1])
                self._op(f"  register_cpp_func_fallback {ret_type} {fname}({self.cpp_funcs[fname][1]})")
                return True
            cur.i = save_i
            res = self._exec_cpp_innate_fallback(cur, env, scope)
            self._op(f"  cpp_fallback -> {res}")
            return res

        cur.i = save_i
        return False

    def _exec_cpp_innate_fallback(self, cur: TokenCursor, env: Dict[str, Any], scope: Scope) -> bool:
        tok = cur.peek()
        w = tok[1]
        if w in ("int", "char", "float", "bool", "string", "void") and cur.peek(1)[1] == "(" and cur.peek(2)[1] == "*":
            save = cur.i
            stmt = []
            while not cur.at_end() and cur.peek()[1] != ";":
                stmt.append(cur.eat())
            if cur.peek()[1] == ";":
                cur.eat(";")
            text = " ".join(t[1] for t in stmt)
            m_fp = re.search(r"\(\s*\*\s*([A-Za-z_]\w*)\s*\)\s*\(.*\)(?:\s*=\s*&?\s*([A-Za-z_]\w*))?", text)
            if m_fp:
                env[m_fp.group(1)] = TInstance(type_name="func_ptr", fields={"_name": m_fp.group(1), "val": m_fp.group(2) or ""})
                return True
            cur.i = save
        if (w in ("int", "char", "float", "bool", "string", "list", "dict") or w in self.cpp_classes) and (
            cur.peek(1)[0] == "word" or (cur.peek(1)[1] == "*" and cur.peek(2)[0] == "word")
        ):
            vtype = cur.eat()[1]
            if cur.peek()[1] == "*":
                cur.eat("*")
                vtype = "int"
            vname = cur.eat()[1]
            if cur.peek()[1] == "[":
                cur.eat("[")
                length = int(cur.eat()[1])
                cur.eat("]")
                if cur.peek()[1] == ";":
                    cur.eat(";")
                env[vname] = self._alloc_array(vtype, vname, length)
                return True
            init_val = 0
            if cur.peek()[1] == "=":
                cur.eat("=")
                expr_toks = cur.collect_until((";",))
                init_raw = self._deref(self._eval_expr(expr_toks, env))
                if isinstance(init_raw, TInstance) and init_raw.type_name in self.cpp_classes:
                    if cur.peek()[1] == ";":
                        cur.eat(";")
                    env[vname] = init_raw
                    return True
                if expr_toks and expr_toks[0][1] == "{" and expr_toks[-1][1] == "}" and vtype in self.cpp_classes:
                    init_vals = [self._unwrap_scalar(self._eval_expr(g, env)) for g in self._split_args(expr_toks[1:-1]) if g]
                    cinfo = self.cpp_classes[vtype]
                    ifields = {"_name": vname, "addr": self.next_addr}
                    for idx, (ftype, fname) in enumerate(cinfo["fields"]):
                        ival = init_vals[idx] if idx < len(init_vals) else 0
                        ifields[fname] = self._alloc_storage(ftype, f"{vname}.{fname}", ival)
                    if cur.peek()[1] == ";":
                        cur.eat(";")
                    env[vname] = TInstance(type_name=vtype, fields=ifields)
                    return True
                init_val = self._unwrap_scalar(init_raw)
            if cur.peek()[1] == ";":
                cur.eat(";")
            if vtype == "list":
                env[vname] = init_val if isinstance(init_val, list) else []
            elif vtype == "dict":
                env[vname] = init_val if isinstance(init_val, dict) else {}
            else:
                env[vname] = self._alloc_storage(vtype, vname, init_val)
            return True
        if w == "delete":
            cur.eat("delete")
            if cur.peek()[1] == "[":
                cur.eat("["); cur.eat("]")
            vname = cur.eat()[1]
            if cur.peek()[1] == ";": cur.eat(";")
            addr = self._unwrap_scalar(env.get(vname)) or 0
            inst = self.heap_allocs.get(addr)
            if isinstance(inst, TInstance) and inst.type_name in self.cpp_classes:
                dtor_toks = self.cpp_classes[inst.type_name].get("dtor")
                if dtor_toks:
                    self._invoke_cpp_callable(f"~{inst.type_name}", [], dtor_toks, [], env, this_inst=inst)
            self.heap_allocs.pop(addr, None)
            if isinstance(env.get(vname), TInstance):
                env[vname].set("val", 0)
            self._op(f"  delete {vname} @ addr={addr}")
            return True
        if w == "_asm":
            cur.eat("_asm")
            asm_toks = cur.collect_balanced("{", "}")
            if cur.peek()[1] == ";":
                cur.eat(";")
            self._builtin_execute_asm(" ".join(t[1] for t in asm_toks))
            return True
        if w in ("if", "while", "do", "for", "switch", "try", "throw", "return", "break", "continue"):
            saved_reader = self.reader
            self.reader = None
            try:
                self._exec_statement(cur, env, scope)
            finally:
                self.reader = saved_reader
            return True
        if tok[0] == "word" and cur.peek(1)[1] == "->" and cur.peek(2)[0] == "word" and cur.peek(3)[1] == "(":
            stmt_toks = cur.collect_until((";",))
            if cur.peek()[1] == ";": cur.eat(";")
            self._eval_expr(stmt_toks, env)
            return True
        if tok[0] == "word" and (w in self.builtins or w in self.cpp_funcs) and cur.peek(1)[1] == "(":
            stmt_toks = cur.collect_until((";",))
            if cur.peek()[1] == ";":
                cur.eat(";")
            self._eval_expr(stmt_toks, env)
            return True
        if tok[0] == "word" and w in env:
            stmt_toks = cur.collect_until((";",))
            if cur.peek()[1] == ";":
                cur.eat(";")
            if len(stmt_toks) == 2 and stmt_toks[1][1] in ("++", "--"):
                delta = 1 if stmt_toks[1][1] == "++" else -1
                cur_v = self._unwrap_scalar(env.get(w)) or 0
                self._assign_lhs([stmt_toks[0]], cur_v + delta, env)
                return True
            comp_map = {"+=": operator.add, "-=": operator.sub, "*=": operator.mul, "/=": operator.truediv}
            for idx, t in enumerate(stmt_toks):
                if t[1] in comp_map:
                    lhs_toks = stmt_toks[:idx]
                    rhs_v = self._num(self._eval_expr(stmt_toks[idx + 1:], env))
                    cur_v = self._num(self._eval_expr(lhs_toks, env))
                    new_v = comp_map[t[1]](cur_v, rhs_v)
                    self._assign_lhs(lhs_toks, new_v, env)
                    return True
                    cur_v = self._unwrap_scalar(self._eval_expr(lhs_toks, env)) or 0
                    res_v = comp_map[t[1]](cur_v, rhs_v)
                    if t[1] == "/=" and isinstance(cur_v, int) and isinstance(rhs_v, int):
                        res_v = int(res_v)
                    self._assign_lhs(lhs_toks, res_v, env)
                    return True
            for idx, t in enumerate(stmt_toks):
                if t[1] == "=":
                    lhs_toks = stmt_toks[:idx]
                    val = self._eval_expr(stmt_toks[idx + 1:], env)
                    if len(lhs_toks) >= 3 and lhs_toks[1][1] == "->":
                        addr = self._unwrap_scalar(env.get(w)) or 0
                        inst = self.heap_allocs.get(addr)
                        if isinstance(inst, TInstance):
                            self._assign_lhs([lhs_toks[2]], val, inst.fields)
                        return True
                    if len(lhs_toks) >= 4 and lhs_toks[1][1] == "[" and lhs_toks[-1][1] == "]":
                        arr = env.get(w)
                        if isinstance(arr, (list, dict)):
                            self._assign_lhs(lhs_toks, val, env)
                            return True
                        if isinstance(arr, TInstance) and arr.type_name == "int" and arr.fields.get("val") in self.heap_allocs:
                            arr = self.heap_allocs[arr.fields["val"]]
                        index = int(self._unwrap_scalar(self._eval_expr(lhs_toks[2:-1], env)))
                        if isinstance(arr, TInstance) and "elem_size" in arr.fields:
                            esz = arr.fields["elem_size"]
                            offset = arr.fields["addr"] + index * esz
                            self.memory[offset:offset + esz] = int(self._unwrap_scalar(val)).to_bytes(esz, "little", signed=True)
                            self._op(f"  cpp_arr_assign {w}[{index}] = {val}")
                            return True
                        if isinstance(arr, TInstance) and arr.type_name == "string":
                            s_list = list(arr.fields.get("val", ""))
                            ch = chr(val) if isinstance(val, int) else str(val)[0]
                            if 0 <= index < len(s_list):
                                s_list[index] = ch
                                arr.set("val", "".join(s_list))
                                self._sync_to_memory(arr)
                                self._op(f"  cpp_str_assign {w}[{index}] = {ch!r}")
                            return True
                    self._op(f"  cpp_assign {w} = {val}")
                    self._assign_lhs(lhs_toks, val, env)
                    return True
            self._eval_expr(stmt_toks, env)
            return True
        return False

    def _collect_reader_statement_text(self, cur: TokenCursor) -> str:
        if cur.at_end():
            return ""
        toks: List[tuple] = []
        depth_p = depth_b = depth_c = 0
        saw_brace = False
        while not cur.at_end():
            tok = cur.eat()
            toks.append(tok)
            if tok[0] in ("string", "char"):
                continue
            w = tok[1]
            if w == "(":
                depth_p += 1
            elif w == ")":
                depth_p -= 1
            elif w == "[":
                depth_b += 1
            elif w == "]":
                depth_b -= 1
            elif w == "{":
                depth_c += 1
                saw_brace = True
            elif w == "}":
                depth_c -= 1
                if saw_brace and depth_c == 0 and depth_p == 0:
                    if cur.peek()[1] in ("else", "except", "finally"):
                        continue
                    if cur.peek()[1] == ";" and cur.peek(1)[1] in ("else", "except", "finally"):
                        cur.eat(";")
                        continue
                    if cur.peek()[1] == ";":
                        toks.append(cur.eat(";"))
                    break
            elif w == ";" and depth_p == 0 and depth_b == 0 and depth_c == 0:
                break

        parts = []
        for idx, t in enumerate(toks):
            w = t[1]
            if idx > 0:
                prev = toks[idx - 1][1]
                if prev not in ("(", "[", "&", "*") and w not in (";", ",", ")", "]", "++", "--"):
                    parts.append(" ")
            parts.append(w)
        return "".join(parts)

    def _num(self, val: Any) -> Any:
        val = self._unwrap_scalar(val)
        if isinstance(val, bool):
            return int(val)
        if isinstance(val, (int, float)):
            return val
        if isinstance(val, TInstance):
            inner = val.fields.get("val", 0)
            if isinstance(inner, (int, float)) and not isinstance(inner, bool):
                return inner
        return 0

    def _exec_reader_statement(self, cur: TokenCursor, env: Dict[str, Any], scope: Scope) -> bool:
        """Run one statement when a reader lexer matches it. No other grammar."""
        if not self.reader or self.reader == "Cpp_processor":
            return False
        comm = self._resolve_communicator_scope(self.reader, scope)
        if comm is None:
            return False
        from grammar import GrammarEngine, collect_statement
        toks, end = collect_statement(cur.t, cur.i)
        if not toks:
            return False
        text = " ".join(t[1] for t in toks if t[1]).strip()
        name, node = GrammarEngine(comm).match_reader_statement(text)
        if not name or name == "call" or node is None:
            return False
        self._execute_innate_node(name, node, env, scope)
        cur.i = end
        return True

    def _register_cpp_class(self, node: ParseNode):
        cname = node.fields["cname"].text.strip()
        base = None
        for child in node.children:
            raw = getattr(child, "text", "") or ""
            if raw.strip().startswith(":"):
                words = [t[1] for t in lex(raw) if t[0] == "word"]
                if words:
                    base = words[-1]
        fields, methods, ctor, dtor = [], {}, None, None
        if base and base in self.cpp_classes:
            fields.extend(self.cpp_classes[base]["fields"])
            methods.update(self.cpp_classes[base]["methods"])
            dtor = self.cpp_classes[base].get("dtor")
        comm = self.project.communicators.get("Cpp_processor")
        eng = GrammarEngine(comm) if comm is not None else None
        for member in node.fields.get("members") or []:
            txt = getattr(member, "text", "")
            if not txt or eng is None:
                continue
            txt = txt.strip()
            ok, pos, sub = eng._match_ref("class_field", txt, 0)
            if ok and eng._skip_ws(txt, pos) >= len(txt):
                fields.append((sub.fields["ftype"].text.strip(), sub.fields["fname"].text.strip()))
                continue
            ok, pos, sub = eng._match_ref("class_method", txt, 0)
            if ok and eng._skip_ws(txt, pos) >= len(txt):
                mname = sub.fields["mname"].text.strip()
                params = self._parse_cpp_params(lex(sub.fields["params"].text)[1:-1])
                body = sub.fields["body"]
                if mname == cname or mname == f"~{cname}":
                    if mname.startswith("~"):
                        dtor = body
                    else:
                        ctor = (params, body)
                else:
                    rtype = sub.fields["rtype"].text.strip() or "void"
                    methods[mname] = (rtype, params, body)
        self.cpp_classes[cname] = {"fields": fields, "methods": methods, "ctor": ctor, "dtor": dtor}
        self.cpp_structs[cname] = fields

    def _cpp_construct(self, node: ParseNode, env: Dict[str, Any]):
        cname = node.fields["ctype"].text.strip()
        vname = node.fields["vname"].text.strip()
        if cname not in self.cpp_classes:
            return
        cinfo = self.cpp_classes[cname]
        ifields = {"_name": vname, "addr": self.next_addr}
        for ftype, fname in cinfo["fields"]:
            ifields[fname] = self._alloc_storage(ftype, f"{vname}.{fname}", 0)
        inst = TInstance(type_name=cname, fields=ifields)
        env[vname] = inst
        args = node.fields.get("args")
        arg_text = args.text.strip() if args is not None and hasattr(args, "text") else ""
        if cinfo.get("ctor") and arg_text.startswith("("):
            groups = self._split_args(lex(arg_text)[1:-1])
            self._invoke_cpp_callable(cname, cinfo["ctor"][0], cinfo["ctor"][1], groups, env, this_inst=inst)

    def _execute_innate_node(self, lexer_name: str, node: ParseNode, env: Dict[str, Any], scope: Scope):
        raw_txt = (getattr(node, "text", None) or "").strip()
        if "(*" in raw_txt and "{" not in raw_txt:
            m_fp = re.search(
                r"\(\s*\*\s*([A-Za-z_]\w*)\s*\)\s*\([^)]*\)(?:\s*=\s*&?\s*([A-Za-z_]\w*))?",
                raw_txt,
            )
            if m_fp:
                env[m_fp.group(1)] = TInstance(type_name="func_ptr", fields={"_name": m_fp.group(1), "val": m_fp.group(2) or ""})
                return
        if self.reader and self.reader != "Cpp_processor":
            cdef = self.lexer_bodies.get(f"{self.reader}::{lexer_name}") or self.lexer_bodies.get(lexer_name)
            if cdef and cdef.body_tokens:
                local_env = dict(self.globals)
                local_env.update(env)
                if cdef.params and cdef.params[0][1]:
                    local_env[cdef.params[0][1]] = node
                saved_r = self.reader
                self.reader = None
                try:
                    self._exec_block(cdef.body_tokens, local_env, cdef.scope)
                finally:
                    self.reader = saved_r
                return

        sentence_to_lexer = {
            "expr_statement": "expr",
            "code_if": "if",
            "code_while": "while",
            "code_for": "for",
            "code_block": "block",
            "code_call": "call",
            "code_return": "return",
            "code_asm": "_asm",
            "var_declaration": "decl",
            "cfunction_definition": "func_def",
        }
        lexer_name = sentence_to_lexer.get(lexer_name, lexer_name)
        if lexer_name == "class":
            self._register_cpp_class(node)
            return
        if lexer_name == "ctor":
            self._cpp_construct(node, env)
            return
        if lexer_name == "method":
            recv = node.fields["recv"].text.strip()
            mname = node.fields["method"].text.strip()
            arg_toks = lex(node.fields["args"].text)[1:-1]
            obj = self._deref(env.get(recv))
            if isinstance(obj, TInstance) and obj.type_name in self.cpp_classes:
                mdef = self.cpp_classes[obj.type_name]["methods"].get(mname)
                if mdef:
                    self._invoke_cpp_callable(mname, mdef[1], mdef[2], self._split_args(arg_toks), env, this_inst=obj)
            return
        self._op(f"  innate_node({lexer_name}) text={node.text!r}")
        if lexer_name == "decl":
            vtype = node.fields["var_type"].text
            vname = node.fields["var_name"].text
            init_val = 0
            init_node = node.fields.get("init")
            if init_node is not None:
                inner = init_node.fields.get("init", init_node) if hasattr(init_node, "fields") else init_node
                init_val = self._num(self._eval_innate_expr(inner, env))
            env[vname] = self._alloc_storage(vtype, vname, init_val)
            return

        if lexer_name == "expr":
            expr_node = node.fields.get("expr", node)
            raw_e = expr_node.text.strip()
            m_arr = re.match(r"^(int|char|float|bool|string)\s+([A-Za-z_]\w*)\s*\[\s*(\d+)\s*\]$", raw_e)
            if m_arr:
                env[m_arr.group(2)] = self._alloc_array(m_arr.group(1), m_arr.group(2), int(m_arr.group(3)))
                return
            m_ptr = re.match(r"^(int|char|float|bool|string)\s*\*\s*([A-Za-z_]\w*)(?:\s*=\s*(.+))?$", raw_e)
            if m_ptr:
                init_val = self._eval_expr(lex(m_ptr.group(3)), env) if m_ptr.group(3) else 0
                env[m_ptr.group(2)] = self._alloc_storage("int", m_ptr.group(2), init_val)
                return
            m_decl = re.match(r"^(int|char|float|bool|string)\s+([A-Za-z_]\w*)(?:\s*=\s*(.+))?$", raw_e)
            if m_decl:
                vtype, vname, rhs_str = m_decl.group(1), m_decl.group(2), m_decl.group(3)
                init_val = self._eval_expr(lex(rhs_str), env) if rhs_str else 0
                env[vname] = self._alloc_storage(vtype, vname, init_val)
                return
            self._eval_innate_expr(expr_node, env)
            return

        if lexer_name == "block":
            # In `projcpp/lexicals.t`, `code_block` has unnamed repeating `control_statement.. statements`,
            # so `GrammarEngine` stores matched `control_statement` nodes in `node.children` (not `node.fields`)!
            stmts = node.fields.get("statements") or node.children or []
            if not isinstance(stmts, list):
                stmts = [stmts]
            for ctrl_stmt in stmts:
                if not isinstance(ctrl_stmt, ParseNode):
                    continue
                if ctrl_stmt.rule_name == "control_statement" and ctrl_stmt.children:
                    inner = ctrl_stmt.children[0]
                    self._execute_innate_node(inner.rule_name, inner, env, scope)
                elif ctrl_stmt.rule_name in ("decl", "expr", "block", "if", "while", "for", "_asm", "call"):
                    self._execute_innate_node(ctrl_stmt.rule_name, ctrl_stmt, env, scope)
            return

        if lexer_name == "if":
            cond_val = self._num(self._eval_innate_expr(node.fields["cond"], env))
            if cond_val:
                self._execute_innate_node("block", node.fields["then_branch"], env, scope)
            elif "else_branch" in node.fields:
                self._execute_innate_node("block", node.fields["else_branch"], env, scope)
            return

        if lexer_name == "while":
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

        if lexer_name == "for":
            if "init" in node.fields:
                init_text = node.fields["init"].text.strip().rstrip(";").strip()
                if init_text:
                    m_decl = re.match(r"^(int|char|float|bool|string)\s+([A-Za-z_]\w*)(?:\s*=\s*(.+))?$", init_text)
                    if m_decl:
                        vtype, vname, rhs_str = m_decl.group(1), m_decl.group(2), m_decl.group(3)
                        init_val = self._eval_expr(lex(rhs_str), env) if rhs_str else 0
                        env[vname] = self._alloc_storage(vtype, vname, init_val)
                    else:
                        self._eval_innate_expr(node.fields["init"], env)
            guard = 0
            cond_node = node.fields.get("cond")
            while not cond_node or self._eval_innate_expr(cond_node, env):
                guard += 1
                if guard > 10000:
                    raise RuntimeError("Infinite loop in C++ for")
                try:
                    self._execute_innate_node("block", node.fields["body"], env, scope)
                except ContinueSignal:
                    pass
                except BreakSignal:
                    break
                if "step" in node.fields:
                    self._eval_innate_expr(node.fields["step"], env)
            return

        if lexer_name == "_asm":
            asm_body = node.fields.get("body", node)
            self._builtin_execute_asm(asm_body, env)
            return

        if lexer_name == "func_def":
            ret_type = node.fields["ret_type"].text
            fname = node.fields["func_name"].text
            param_toks = lex(node.fields["params"].text)[1:-1]
            parsed_params: List[Tuple[str, str]] = []
            for grp in self._split_args(param_toks):
                words = [t[1] for t in grp if t[0] == "word"]
                if len(words) >= 2:
                    parsed_params.append((words[0], words[-1]))
            self.cpp_funcs[fname] = (ret_type, parsed_params, node.fields["body"])
            self._op(f"  register_cpp_func {ret_type} {fname}({parsed_params})")
            return

        if lexer_name == "return":
            val = self._eval_innate_expr(node.fields["expr"], env) if "expr" in node.fields else None
            self._op(f"  innate_return {val}")
            raise ReturnSignal(val)

        if lexer_name == "call":
            fname = node.fields["func_name"].text
            arg_toks = lex(node.fields["args"].text)[1:-1]
            arg_groups = self._split_args(arg_toks)
            if fname in self.cpp_funcs:
                ret_type, params, body_obj = self.cpp_funcs[fname]
                self._invoke_cpp_callable(fname, params, body_obj, arg_groups, env)
            else:
                self._invoke_callable(fname, arg_groups, env)
            return

    def _eval_innate_expr(self, expr_node: ParseNode, env: Dict[str, Any]) -> Any:
        raw_tokens = lex(expr_node.text)
        if not raw_tokens:
            return 0
        if len(raw_tokens) == 2 and raw_tokens[0][0] == "word" and raw_tokens[1][1] in ("++", "--"):
            vname = raw_tokens[0][1]
            delta = 1 if raw_tokens[1][1] == "++" else -1
            cur_v = self._unwrap_scalar(env.get(vname)) or 0
            new_v = cur_v + delta
            target = env.get(vname)
            if isinstance(target, TInstance) and "val" in target.fields:
                target.set("val", new_v)
                self._sync_to_memory(target)
            else:
                env[vname] = new_v
            self._op(f"  innate_incdec {vname}{raw_tokens[1][1]} -> {new_v}")
            return cur_v

        compound_ops = {"+=": operator.add, "-=": operator.sub, "*=": operator.mul, "/=": operator.truediv}
        for idx, t in enumerate(raw_tokens):
            if t[1] in compound_ops and idx > 0:
                lhs_toks = raw_tokens[:idx]
                rhs_val = self._num(self._eval_expr(raw_tokens[idx + 1:], env))
                cur_v = self._num(self._eval_expr(lhs_toks, env))
                new_v = compound_ops[t[1]](cur_v, rhs_val)
                if t[1] == "/=" and isinstance(cur_v, int) and isinstance(rhs_val, int):
                    new_v = int(new_v)
                self._assign_lhs(lhs_toks, new_v, env)
                self._op(f"  innate_compound {''.join(x[1] for x in lhs_toks)} {t[1]} {rhs_val} -> {new_v}")
                return new_v

        for idx, t in enumerate(raw_tokens):
            if t[1] == "=" and idx > 0:
                lhs_toks = raw_tokens[:idx]
                rhs_raw = self._deref(self._eval_expr(raw_tokens[idx + 1:], env))
                if (
                    isinstance(rhs_raw, TInstance)
                    and rhs_raw.type_name in self.cpp_classes
                    and lhs_toks
                    and not any(tok[1] in (".", "[", "*") for tok in lhs_toks)
                ):
                    env[lhs_toks[-1][1]] = rhs_raw
                    return rhs_raw
                rhs_val = self._unwrap_scalar(rhs_raw)
                if lhs_toks[0][1] == "*" and len(lhs_toks) >= 2:
                    addr = self._unwrap_scalar(env.get(lhs_toks[1][1])) or 0
                    self.memory[addr:addr + 4] = int(rhs_val).to_bytes(4, "little", signed=True)
                    for inst in env.values():
                        if isinstance(inst, TInstance) and inst.fields.get("addr") == addr:
                            self._sync_from_memory(inst)
                    self._op(f"  innate_ptr_assign *{lhs_toks[1][1]} = {rhs_val}")
                    return rhs_val
                if len(lhs_toks) >= 4 and lhs_toks[0][0] == "word" and lhs_toks[1][1] == "[" and lhs_toks[-1][1] == "]":
                    arr = env.get(lhs_toks[0][1])
                    index = int(self._unwrap_scalar(self._eval_expr(lhs_toks[2:-1], env)))
                    if isinstance(arr, TInstance) and "elem_size" in arr.fields:
                        esz = arr.fields["elem_size"]
                        offset = arr.fields["addr"] + index * esz
                        self.memory[offset:offset + esz] = int(rhs_val).to_bytes(esz, "little", signed=True)
                        self._op(f"  innate_arr_assign {lhs_toks[0][1]}[{index}] = {rhs_val}")
                    elif isinstance(arr, TInstance) and arr.type_name == "string":
                        s_list = list(arr.fields.get("val", ""))
                        ch = chr(rhs_val) if isinstance(rhs_val, int) else str(rhs_val)[0]
                        if 0 <= index < len(s_list):
                            s_list[index] = ch
                            arr.set("val", "".join(s_list))
                            self._sync_to_memory(arr)
                            self._op(f"  innate_str_assign {lhs_toks[0][1]}[{index}] = {ch!r}")
                    return rhs_val
                if any(tok[1] == "." for tok in lhs_toks):
                    self._assign_lhs(lhs_toks, rhs_val, env)
                    self._op(f"  innate_member_assign {''.join(x[1] for x in lhs_toks)} = {rhs_val}")
                    return rhs_val
                lhs_name = lhs_toks[-1][1]
                target = env.get(lhs_name)
                if isinstance(target, TInstance) and "val" in target.fields:
                    target.set("val", rhs_val)
                    self._sync_to_memory(target)
                else:
                    env[lhs_name] = rhs_val
                self._op(f"  innate_assign {lhs_name} = {rhs_val}")
                return rhs_val
        res = self._eval_expr(raw_tokens, env)
        return res if res is not None else 0

    def _eval_innate_primary(self, prim_node: ParseNode, env: Dict[str, Any]) -> Any:
        txt = prim_node.text.strip()
        if txt.startswith("&"):
            vname = txt[1:].strip()
            inst = env.get(vname)
            return inst.fields.get("addr", 0) if isinstance(inst, TInstance) else 0
        if txt.startswith("*"):
            vname = txt[1:].strip()
            addr = self._unwrap_scalar(env.get(vname)) or 0
            return int.from_bytes(self.memory[addr:addr + 4], "little", signed=True)
        if txt.startswith("'") and txt.endswith("'") and len(txt) >= 3:
            return ord(txt[1])
        try:
            return float(txt) if "." in txt else int(txt)
        except ValueError:
            pass
        if txt in env:
            val = self._unwrap_scalar(env[txt])
            return val if val is not None else 0
        return 0

    # --- Expression & Predicate Evaluator ---
    def _assign_lhs(self, lhs_toks: List[tuple], val: Any, env: Dict[str, Any]):
        if len(lhs_toks) >= 4 and lhs_toks[0][0] == "word" and lhs_toks[1][1] == "[" and lhs_toks[-1][1] == "]":
            arr = env.get(lhs_toks[0][1])
            if isinstance(arr, TInstance) and arr.type_name == "int" and arr.fields.get("val") in self.heap_allocs:
                arr = self.heap_allocs[arr.fields["val"]]
            raw_i = self._unwrap_scalar(self._eval_expr(lhs_toks[2:-1], env))
            index = int(raw_i) if isinstance(raw_i, (int, float)) else raw_i
            if isinstance(arr, list):
                arr[index] = self._unwrap_scalar(val)
                return
            if isinstance(arr, dict):
                arr[index] = self._unwrap_scalar(val)
                return
            if isinstance(arr, TInstance) and "elem_size" in arr.fields:
                esz = arr.fields["elem_size"]
                offset = arr.fields["addr"] + index * esz
                self.memory[offset:offset + esz] = int(self._unwrap_scalar(val)).to_bytes(esz, "little", signed=True)
                self._op(f"  arr_assign {lhs_toks[0][1]}[{index}] = {val}")
            return
        names = [t[1] for t in lhs_toks if t[0] == "word"]
        if len(names) == 1:
            target = env.get(names[0])
            if isinstance(target, TRef):
                target.write(val)
            elif isinstance(target, TInstance) and "val" in target.fields:
                target.set("val", self._unwrap_scalar(val))
                self._sync_to_memory(target)
            else:
                env[names[0]] = val
        elif len(names) > 1:
            obj = self._deref(env.get(names[0]))
            for attr in names[1:-1]:
                if isinstance(obj, TInstance):
                    obj = self._deref(obj.get(attr))
            if isinstance(obj, TInstance):
                leaf = obj.get(names[-1])
                if isinstance(leaf, TInstance) and "val" in leaf.fields:
                    leaf.set("val", val)
                    self._sync_to_memory(leaf)
                else:
                    obj.set(names[-1], val)

    def _eval_expr(self, tokens: List[tuple], env: Dict[str, Any]) -> Any:
        if not tokens:
            return None

        if tokens[0][1] == "[" and tokens[-1][1] == "]":
            depth, wrapped = 0, True
            for idx, t in enumerate(tokens):
                if t[1] == "[": depth += 1
                elif t[1] == "]": depth -= 1
                if depth == 0 and idx < len(tokens) - 1:
                    wrapped = False; break
            if wrapped:
                return [self._unwrap_scalar(self._eval_expr(g, env)) for g in self._split_args(tokens[1:-1]) if g]

        if tokens[0][1] == "{" and tokens[-1][1] == "}":
            depth = 0
            wrapped = True
            for idx, t in enumerate(tokens):
                if t[1] == "{":
                    depth += 1
                elif t[1] == "}":
                    depth -= 1
                if depth == 0 and idx < len(tokens) - 1:
                    wrapped = False
                    break
            if wrapped:
                elem_groups = self._split_args(tokens[1:-1])
                return [self._eval_expr(g, env) for g in elem_groups if g]

        if tokens[0][1] == "(" and tokens[-1][1] == ")":
            depth = 0
            wrapped = True
            for idx, t in enumerate(tokens):
                if t[1] == "(":
                    depth += 1
                elif t[1] == ")":
                    depth -= 1
                if depth == 0 and idx < len(tokens) - 1:
                    wrapped = False
                    break
            if wrapped:
                return self._eval_expr(tokens[1:-1], env)

        for op_str, fn in (("||", lambda a, b: bool(a) or bool(b)), ("&&", lambda a, b: bool(a) and bool(b))):
            depth = 0
            for idx, t in enumerate(tokens):
                if t[1] in ("(", "[", "{"):
                    depth += 1
                elif t[1] in (")", "]", "}"):
                    depth -= 1
                elif depth == 0 and t[1] == op_str:
                    return fn(self._eval_expr(tokens[:idx], env), self._eval_expr(tokens[idx + 1:], env))

        cmp_ops = {
            "==": operator.eq, "!=": operator.ne,
            "<": operator.lt, ">": operator.gt,
            "<=": operator.le, ">=": operator.ge,
        }
        depth = 0
        for idx, t in enumerate(tokens):
            if t[1] in ("(", "[", "{"):
                depth += 1
            elif t[1] in (")", "]", "}"):
                depth -= 1
            elif depth == 0 and t[1] in cmp_ops and idx > 0:
                raw_l = self._deref(self._eval_expr(tokens[:idx], env))
                raw_r = self._deref(self._eval_expr(tokens[idx + 1:], env))
                if isinstance(raw_l, TInstance) and raw_l.type_name in self.cpp_classes:
                    mdef = self.cpp_classes[raw_l.type_name]["methods"].get(f"operator{t[1]}")
                    if mdef:
                        return bool(self._invoke_cpp_callable(f"operator{t[1]}", mdef[1], mdef[2], [tokens[idx + 1:]], env, this_inst=raw_l))
                lhs = self._unwrap_scalar(raw_l)
                rhs = self._unwrap_scalar(raw_r)
                if lhs is None or rhs is None:
                    return False
                return cmp_ops[t[1]](lhs, rhs)

        add_ops = {"+": operator.add, "-": operator.sub}
        depth = 0
        for idx in range(len(tokens) - 1, 0, -1):
            t = tokens[idx]
            if t[1] in (")", "]", "}"):
                depth += 1
            elif t[1] in ("(", "[", "{"):
                depth -= 1
            elif depth == 0 and t[1] in add_ops:
                raw_l = self._deref(self._eval_expr(tokens[:idx], env))
                raw_r = self._deref(self._eval_expr(tokens[idx + 1:], env))
                if isinstance(raw_l, TInstance) and raw_l.type_name in self.cpp_classes:
                    mdef = self.cpp_classes[raw_l.type_name]["methods"].get(f"operator{t[1]}")
                    if mdef:
                        return self._invoke_cpp_callable(f"operator{t[1]}", mdef[1], mdef[2], [tokens[idx + 1:]], env, this_inst=raw_l)
                lhs = self._unwrap_scalar(raw_l)
                rhs = self._unwrap_scalar(raw_r)
                if t[1] == "+" and isinstance(lhs, list) and isinstance(rhs, list):
                    return lhs + rhs
                if t[1] == "+" and (isinstance(lhs, str) or isinstance(rhs, str)):
                    if lhs is None or rhs is None:
                        return None
                    return str(lhs) + str(rhs)
                if not isinstance(lhs, (int, float)) or not isinstance(rhs, (int, float)):
                    return None
                return add_ops[t[1]](lhs, rhs)

        mul_ops = {"*": operator.mul, "/": operator.truediv, "%": operator.mod}
        depth = 0
        for idx in range(len(tokens) - 1, 0, -1):
            t = tokens[idx]
            if t[1] in (")", "]", "}"):
                depth += 1
            elif t[1] in ("(", "[", "{"):
                depth -= 1
            elif depth == 0 and t[1] in mul_ops:
                lhs = self._unwrap_scalar(self._eval_expr(tokens[:idx], env))
                rhs = self._unwrap_scalar(self._eval_expr(tokens[idx + 1:], env))
                if not isinstance(lhs, (int, float)) or not isinstance(rhs, (int, float)):
                    return None
                res = mul_ops[t[1]](lhs, rhs)
                if t[1] == "/" and isinstance(lhs, int) and isinstance(rhs, int):
                    return int(res)
                return res

        if len(tokens) >= 5 and tokens[0][1] == "lex" and tokens[1][1] == "." and tokens[2][0] == "word" and tokens[3][1] == "(" and tokens[-1][1] == ")":
            return self._invoke_lexer(tokens[2][1], self._split_args(tokens[4:-1]), env)

        if len(tokens) >= 5 and tokens[0][0] == "word" and tokens[1][1] == "::" and tokens[2][0] == "word" and tokens[3][1] == "(" and tokens[-1][1] == ")":
            full_name = f"{tokens[0][1]}::{tokens[2][1]}"
            arg_groups = self._split_args(tokens[4:-1])
            return self._invoke_callable(full_name, arg_groups, env)

        if len(tokens) >= 5 and tokens[0][0] == "word" and tokens[1][1] == "." and tokens[2][0] == "word" and tokens[3][1] == "(" and tokens[-1][1] == ")":
            inst = self._deref(env.get(tokens[0][1]))
            mname = tokens[2][1]
            if isinstance(inst, TInstance) and inst.type_name in self.cpp_classes:
                mdef = self.cpp_classes[inst.type_name]["methods"].get(mname)
                if mdef:
                    agrps = self._split_args(tokens[4:-1])
                    return self._invoke_cpp_callable(mname, mdef[1], mdef[2], agrps, env, this_inst=inst)

        if (
            len(tokens) >= 6
            and tokens[0][1] == "("
            and tokens[1][1] == "*"
            and tokens[2][0] == "word"
            and tokens[3][1] == ")"
            and tokens[4][1] == "("
            and tokens[-1][1] == ")"
        ):
            ptr_inst = self._deref(env.get(tokens[2][1]))
            target_fn = ptr_inst.fields.get("val") if isinstance(ptr_inst, TInstance) else ptr_inst
            if isinstance(target_fn, str) and target_fn:
                return self._invoke_callable(target_fn, self._split_args(tokens[5:-1]), env)

        if tokens[0][0] == "word" and len(tokens) >= 3 and tokens[1][1] == "(" and tokens[-1][1] == ")":
            fname = tokens[0][1]
            arg_groups = self._split_args(tokens[2:-1])
            r_ent = self.lexer_rules.get(fname)
            if r_ent and not r_ent[0].implicit and fname not in env and fname not in self.builtins:
                return self._invoke_lexer(fname, arg_groups, env)
            if fname in env:
                ptr_obj = self._deref(env.get(fname))
                if isinstance(ptr_obj, TInstance) and ptr_obj.type_name == "func_ptr":
                    fname = ptr_obj.fields.get("val") or fname
                else:
                    ptr_val = self._unwrap_scalar(ptr_obj)
                    if isinstance(ptr_val, str) and ptr_val:
                        fname = ptr_val
            return self._invoke_callable(fname, arg_groups, env)

        if tokens[0][1] == "new" and len(tokens) >= 2 and tokens[1][0] == "word":
            tname = tokens[1][1]
            if len(tokens) >= 5 and tokens[2][1] == "[" and tokens[-1][1] == "]":
                length = int(self._unwrap_scalar(self._eval_expr(tokens[3:-1], env)) or 0)
                arr_inst = self._alloc_array(tname, f"heap_{tname}[]", length)
                addr = arr_inst.fields["addr"]
                self.heap_allocs[addr] = arr_inst
                return addr
            if tname in self.cpp_classes:
                cinfo = self.cpp_classes[tname]
                base_addr = self.next_addr
                ifields = {"_name": f"heap_{tname}", "addr": base_addr}
                for ftype, fname in cinfo["fields"]:
                    ifields[fname] = self._alloc_storage(ftype, f"heap.{fname}", 0)
                inst = TInstance(type_name=tname, fields=ifields)
                self.heap_allocs[base_addr] = inst
                if cinfo["ctor"] and len(tokens) >= 4 and tokens[2][1] == "(" and tokens[-1][1] == ")":
                    agrps = self._split_args(tokens[3:-1])
                    self._invoke_cpp_callable(tname, cinfo["ctor"][0], cinfo["ctor"][1], agrps, env, this_inst=inst)
                return base_addr
            inst = self._alloc_storage(tname, f"heap_{tname}", 0)
            self.heap_allocs[inst.fields["addr"]] = inst
            return inst.fields["addr"]

        if len(tokens) >= 5 and tokens[0][0] == "word" and tokens[1][1] == "->" and tokens[2][0] == "word" and tokens[3][1] == "(" and tokens[-1][1] == ")":
            addr = self._unwrap_scalar(env.get(tokens[0][1])) or 0
            inst = self.heap_allocs.get(addr)
            mname = tokens[2][1]
            if isinstance(inst, TInstance) and inst.type_name in self.cpp_classes:
                mdef = self.cpp_classes[inst.type_name]["methods"].get(mname)
                if mdef:
                    agrps = self._split_args(tokens[4:-1])
                    return self._invoke_cpp_callable(mname, mdef[1], mdef[2], agrps, env, this_inst=inst)

        if len(tokens) >= 3 and tokens[0][0] == "word" and tokens[1][1] == "->" and tokens[2][0] == "word":
            addr = self._unwrap_scalar(env.get(tokens[0][1])) or 0
            inst = self.heap_allocs.get(addr)
            if isinstance(inst, TInstance):
                return self._deref(inst.get(tokens[2][1]))

        if tokens[0][1] == "&" and len(tokens) >= 2 and tokens[1][0] == "word":
            inst = env.get(tokens[1][1])
            if not isinstance(inst, TInstance):
                return tokens[1][1] if tokens[1][1] in self.cpp_funcs else 0
            base = inst.fields.get("addr", 0)
            if len(tokens) >= 5 and tokens[2][1] == "[" and tokens[-1][1] == "]" and "elem_size" in inst.fields:
                idx = int(self._unwrap_scalar(self._eval_expr(tokens[3:-1], env)))
                return base + idx * inst.fields["elem_size"]
            return base

        if tokens[0][1] == "*" and len(tokens) == 2 and tokens[1][0] == "word":
            addr = self._unwrap_scalar(env.get(tokens[1][1])) or 0
            if 0 <= addr + 4 <= len(self.memory):
                return int.from_bytes(self.memory[addr:addr + 4], "little", signed=True)
            return 0

        if len(tokens) >= 4 and tokens[0][0] == "word" and tokens[1][1] == "[" and tokens[-1][1] == "]":
            arr = env.get(tokens[0][1])
            if isinstance(arr, TInstance) and arr.type_name == "int" and arr.fields.get("val") in self.heap_allocs:
                arr = self.heap_allocs[arr.fields["val"]]
            raw_idx = self._unwrap_scalar(self._eval_expr(tokens[2:-1], env))
            if isinstance(arr, TInstance) and "elem_size" in arr.fields and isinstance(raw_idx, int):
                esz = arr.fields["elem_size"]
                offset = arr.fields["addr"] + raw_idx * esz
                return int.from_bytes(self.memory[offset:offset + esz], "little", signed=True)

            if isinstance(arr, TInstance) and arr.type_name == "string" and isinstance(raw_idx, int):
                sval = arr.fields.get("val", "")
                return sval[raw_idx] if 0 <= raw_idx < len(sval) else ""
            if isinstance(arr, str) and isinstance(raw_idx, int):
                return arr[raw_idx] if 0 <= raw_idx < len(arr) else ""
            if isinstance(arr, list) and isinstance(raw_idx, int):
                return arr[raw_idx] if -len(arr) <= raw_idx < len(arr) else None
            if isinstance(arr, dict):
                return arr.get(raw_idx)
            return None

        if tokens[0][1] == "-" and len(tokens) >= 2:
            sub_v = self._unwrap_scalar(self._eval_expr(tokens[1:], env))
            if isinstance(sub_v, (int, float)):
                return -sub_v

        t0 = tokens[0]
        if t0[0] == "number":
            return float(t0[1]) if "." in t0[1] else int(t0[1])
        if t0[0] == "string":
            return t0[1][1:-1].replace("\\n", "\n")
        if t0[0] == "char":
            return t0[1][1:-1].replace('\\"', '"').replace("\\\\", "\\")
        if t0[1] == "true":
            return True
        if t0[1] == "false":
            return False

        if t0[0] == "word":
            w0 = t0[1]
            if w0 in env:
                cur_val = self._deref(env[w0])
            else:
                for emembers in self.enums.values():
                    if w0 in emembers:
                        return w0
                for cdef in self.callables.values():
                    if w0 in cdef.enum_values:
                        return w0
                cur_val = w0 if w0 in self.cpp_funcs else None
            idx = 1
            while idx + 1 < len(tokens) and tokens[idx][1] == ".":
                attr = tokens[idx + 1][1]
                if isinstance(cur_val, TInstance):
                    cur_val = self._deref(cur_val.get(attr))
                elif isinstance(cur_val, ParseNode):
                    cur_val = cur_val.fields.get(attr)
                idx += 2
            return cur_val

        return None

    def _split_args(self, tokens: List[tuple]) -> List[List[tuple]]:
        if not tokens:
            return []
        groups, cur, depth = [], [], 0
        for t in tokens:
            if t[1] in ("(", "[", "{"):
                depth += 1
            elif t[1] in (")", "]", "}"):
                depth -= 1
            if t[1] == "," and depth == 0:
                groups.append(cur)
                cur = []
            else:
                cur.append(t)
        groups.append(cur)
        return groups

    def _invoke_callable(self, name: str, arg_groups: List[List[tuple]], env: Dict[str, Any]) -> Any:
        self._op(f"call {name}(...)")
        if name in self.builtins:
            evaled_args = [self._eval_arg(g, env) for g in arg_groups]
            return self.builtins[name](*evaled_args)

        if name in self.cpp_funcs:
            ret_type, params, body_obj = self.cpp_funcs[name]
            return self._invoke_cpp_callable(name, params, body_obj, arg_groups, env)

        cdef = self.callables.get(name)
        if not cdef:
            return None

        local_env = dict(self.globals)
        for idx, (ptype, pname, is_out) in enumerate(cdef.params):
            if not pname:
                continue
            if idx < len(arg_groups):
                local_env[pname] = self._eval_arg(arg_groups[idx], env, as_ref=is_out)
            else:
                local_env[pname] = self._instantiate(ptype, pname)

        try:
            self._exec_block(cdef.body_tokens, local_env, cdef.scope)
        except ReturnSignal as ret:
            if cdef.kind == "info":
                if cdef.enum_values:
                    return ret.value == cdef.enum_values[0] or ret.value is True
                return bool(ret.value)
            return ret.value

        for triggered in self.causal_links.get(name, []):
            self._invoke_callable(triggered, [], env)

        return None


    def _scan_cpp_class_members(self, cname, bcur, fields, methods, ctor, dtor):
        while not bcur.at_end():
            if bcur.peek()[1] in ("public", "private", "protected") and bcur.peek(1)[1] == ":":
                bcur.eat(); bcur.eat(":"); continue
            if bcur.peek()[1] == "~":
                bcur.eat("~")
                if bcur.peek()[1] == cname:
                    bcur.eat()
                if bcur.peek()[1] == "(":
                    bcur.collect_balanced("(", ")")
                if bcur.peek()[1] == "{":
                    dtor = bcur.collect_balanced("{", "}")
                if bcur.peek()[1] == ";":
                    bcur.eat(";")
                continue
            if bcur.peek()[1] == cname and bcur.peek(1)[1] == "(":
                bcur.eat()
                ptoks = bcur.collect_balanced("(", ")")
                btoks = bcur.collect_balanced("{", "}") if bcur.peek()[1] == "{" else []
                if bcur.peek()[1] == ";":
                    bcur.eat(";")
                ctor = (self._parse_cpp_params(ptoks), btoks)
                continue
            if bcur.peek()[0] == "word" and bcur.peek(1)[1] == "operator":
                rtype = bcur.eat()[1]
                bcur.eat("operator")
                op_sym = bcur.eat()[1]
                ptoks = bcur.collect_balanced("(", ")") if bcur.peek()[1] == "(" else []
                btoks = bcur.collect_balanced("{", "}") if bcur.peek()[1] == "{" else []
                if bcur.peek()[1] == ";":
                    bcur.eat(";")
                methods[f"operator{op_sym}"] = (rtype, self._parse_cpp_params(ptoks), btoks)
                continue
            if bcur.peek()[0] == "word" and bcur.peek(1)[0] == "word" and bcur.peek(2)[1] == "(":
                rtype, mname = bcur.eat()[1], bcur.eat()[1]
                ptoks = bcur.collect_balanced("(", ")")
                if bcur.peek()[1] == "{":
                    btoks = bcur.collect_balanced("{", "}")
                    methods[mname] = (rtype, self._parse_cpp_params(ptoks), btoks)
                else:
                    bcur.collect_until((";",))
                if bcur.peek()[1] == ";":
                    bcur.eat(";")
                continue
            if bcur.peek()[0] == "word" and bcur.peek(1)[0] == "word":
                ftype, fname = bcur.eat()[1], bcur.eat()[1]
                fields.append((ftype, fname))
                while bcur.peek()[1] == ",":
                    bcur.eat(","); fields.append((ftype, bcur.eat()[1]))
                if bcur.peek()[1] == ";":
                    bcur.eat(";")
                continue
            bcur.eat()
        return fields, methods, ctor, dtor

    def _parse_cpp_params(self, ptoks):
        out = []
        raw_p = " ".join(t[1] for t in ptoks)
        if "(*" in raw_p or "( *" in raw_p:
            # Split top-level commas while keeping `(*cb)(int, int)` intact
            parts, cur_p, depth = [], [], 0
            for ch in raw_p:
                if ch == "(": depth += 1
                elif ch == ")": depth -= 1
                if ch == "," and depth == 0:
                    parts.append("".join(cur_p).strip()); cur_p = []
                else:
                    cur_p.append(ch)
            if cur_p: parts.append("".join(cur_p).strip())
            for p in parts:
                m_fp = re.search(r"\(\s*\*\s*([A-Za-z_]\w*)\s*\)", p)
                if m_fp:
                    out.append(("func_ptr", m_fp.group(1), False, None))
                else:
                    out.extend(self._parse_cpp_params(lex(p)))
            return out
        for grp in self._split_args(ptoks):
            if not grp: continue
            is_ref = any(t[1] == "&" for t in grp)
            eq_i = next((i for i, t in enumerate(grp) if t[1] == "="), -1)
            head = grp[:eq_i] if eq_i != -1 else grp
            def_toks = grp[eq_i + 1:] if eq_i != -1 else None
            words = [t[1] for t in head if t[0] == "word"]
            if len(words) >= 2:
                out.append((words[0], words[-1], is_ref, def_toks))
        return out

    def _invoke_cpp_callable(self, name, params, body_obj, arg_groups, env, this_inst=None):
        local_env = dict(self.globals)
        if this_inst is not None:
            local_env["this"] = this_inst
            for k, v in this_inst.fields.items():
                if not k.startswith("_") and k not in ("addr", "size"):
                    local_env[k] = v
        for idx, p in enumerate(params):
            ptype, pname = p[0], p[1]
            is_ref = p[2] if len(p) > 2 else False
            def_toks = p[3] if len(p) > 3 else None
            if idx < len(arg_groups) and arg_groups[idx]:
                clean_arg = [t for t in arg_groups[idx] if t[1] and t[1].strip()]
                if is_ref and len(clean_arg) == 1 and clean_arg[0][1] in env:
                    local_env[pname] = env[clean_arg[0][1]]; continue
                val = self._unwrap_scalar(self._eval_expr(arg_groups[idx], env))
            elif def_toks:
                val = self._unwrap_scalar(self._eval_expr(def_toks, env))
            else:
                val = 0
            if ptype in self.cpp_classes:
                arg_obj = self._deref(self._eval_expr(arg_groups[idx], env)) if idx < len(arg_groups) else None
                local_env[pname] = arg_obj
                continue
            if ptype == "func_ptr":
                fn_target = val if isinstance(val, str) else ""
                if idx < len(arg_groups):
                    awords = [t[1] for t in arg_groups[idx] if t[0] == "word"]
                    if awords:
                        av = self._deref(env.get(awords[-1]))
                        fn_target = av.fields.get("val") if isinstance(av, TInstance) and av.type_name == "func_ptr" else awords[-1]
                local_env[pname] = TInstance(type_name="func_ptr", fields={"_name": pname, "val": fn_target})
            else:
                local_env[pname] = self._alloc_storage(ptype, pname, val)
        try:
            if isinstance(body_obj, ParseNode):
                raw_body = (body_obj.text or "").strip()
                if raw_body.startswith("{") and raw_body.endswith("}"):
                    raw_body = raw_body[1:-1].strip()
                if raw_body:
                    self._exec_block(lex(raw_body), local_env, self.project.scope)
                else:
                    self._execute_innate_node("block", body_obj, local_env, self.project.scope)
            else:
                body = body_obj
                if body and body[0][1] == "{" and body[-1][1] == "}":
                    body = body[1:-1]
                self._exec_block(body, local_env, self.project.scope)
        except ReturnSignal as ret:
            rval = self._deref(ret.value)
            if isinstance(rval, TInstance) and rval.type_name in self.cpp_classes:
                return rval
            return self._unwrap_scalar(rval)
        return None

    def _eval_arg(self, arg_toks: List[tuple], env: Dict[str, Any], as_ref: bool = False) -> Any:
        if as_ref and len(arg_toks) == 1 and arg_toks[0][0] == "word" and arg_toks[0][1] in env:
            return TRef(env, arg_toks[0][1])
        if as_ref and len(arg_toks) >= 3 and all(t[0] == "word" or t[1] == "." for t in arg_toks):
            names = [t[1] for t in arg_toks if t[0] == "word"]
            obj = self._deref(env.get(names[0]))
            for attr in names[1:-1]:
                if isinstance(obj, TInstance):
                    obj = self._deref(obj.get(attr))
            if isinstance(obj, TInstance):
                return TRef(obj, names[-1])
        return self._eval_expr(arg_toks, env)
