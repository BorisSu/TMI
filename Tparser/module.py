from scopes import Scope
from types_ import compatible, FUNDAMENTAL
from grammar import GrammarParser, GrammarEngine, LEXICAL_KEYWORDS
from lexer import normalize_lexical_stream
from lexer import lex as tokenize_t, normalize_lexical_stream

MAX_ITER = 100000

OPERATOR_PROC_NAMES = {
    "+",
    "-",
    "*",
    "/",
    "=",
    "<",
    ">",
    "&",
    "|",
    "!",
    "~",
    "%",
    "^"}

BUILTIN_KEYWORDS = {
    "if",
    "else",
    "while",
    "for",
    "do",
    "switch",
    "case",
    "break",
    "return",
    "continue",
    "goto",
    "class",
    "struct",
    "union",
    "proc",
    "func",
    "event",
    "rule",
    "enum",
    "info",
    "heap",
    "text",
    "extern",
    "namespace",
    "communicator",
    "cfunc",
    "carray",
    "out",
    "local",
    "public",
    "private",
    "protected",
    "typename",
    "true",
    "false",
    "app",
    "array",
    "this",
    "new",
    "_reader",
    "_writer",
    "_read",
    "_write",
    "_r",
    "_noun",
    "_v",
    "_w",
    "_wi",
    "_p",
    "it",
    "that",
    "you",
    "I",
    "entity",
    "object",
    "instance",
    "type",
    "character",
}
BUILTIN_T_LEXERS = {
    "if", "while", "for", "do", "switch", "return", "break", "continue", "goto",
    "sentence", "lexphrase", "lexunion", "lexer", "typedef",
    "class", "struct", "union", "enum", "proc", "func", "event", "rule",
    "info", "communicator", "namespace", "extern", "array", "text",
}


class ASTNode:
    def __init__(self, kind, name=None, line=None, col=None, **attrs):
        self.kind = kind
        self.name = name
        self.line = line
        self.col = col
        self.attrs = attrs

    def to_dict(self):
        out = {"kind": self.kind}
        if self.name is not None:
            out["name"] = self.name
        if self.line is not None:
            out["line"] = self.line
            out["col"] = self.col
        for k, v in self.attrs.items():
            if isinstance(v, ASTNode):
                out[k] = v.to_dict()
            elif isinstance(v, list):
                out[k] = [
                    x.to_dict() if isinstance(
                        x, ASTNode) else x for x in v]
            else:
                out[k] = v
        return out


class ModuleParser:
    def __init__(self, tokens, file_container):
        self.t = tokens
        self.i = 0
        self.file = file_container
        self.cur_scope = file_container.scope
        self.scope_stack = []
        self.errors = []
        self.warnings = []
        self.info = []
        self.unnamed_procs = []
        self.ast = []
        self.explicitly_lexed_texts = set()
        self.grammar = GrammarParser(self)
        self._ensure_lex_module(file_container.scope)

    def _ensure_lex_module(self, root_scope):
        """Ensure virtual `lex` module exists and contains built-in T lexical structures."""
        entry = root_scope.members.get("lex")
        if entry and entry[0] == "namespace" and isinstance(entry[1], Scope):
            lex_scope = entry[1]
        else:
            lex_scope = Scope("lex", "namespace", root_scope)
            root_scope.members["lex"] = ("namespace", lex_scope)
        for name in BUILTIN_T_LEXERS:
            lex_scope.members.setdefault(name, ("builtin-lex-proc", name))
        return lex_scope

    def _sync_lex_module(self, scope):
        """Mirror all declared `lexer` rules visible in `scope` into virtual module `lex`."""
        lex_scope = self._ensure_lex_module(self.file.scope)
        seen = set()
        s = scope
        while s:
            for sc in [s] + list(s.visible_scopes):
                if id(sc) in seen:
                    continue
                seen.add(id(sc))
                for name, entry in sc.members.items():
                    if (
                        isinstance(entry, tuple)
                        and entry[0] == "lexical-rule"
                        and entry[1].kind == "lexer"
                    ):
                        lex_scope.members[name] = ("lex-proc", entry[1])
            s = s.parent


    # ---------- Helpers ----------
    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if 0 <= j < len(
            self.t) else (
            None, None, None, None, None)

    def _source_span(self, start_tok, end_tok=None):
        end_tok = end_tok or self.t[self.i - 1]
        if self.file.source and start_tok and end_tok and start_tok[2] is not None and end_tok[2] is not None:
            return self.file.source[start_tok[2]:end_tok[2] + len(end_tok[1])]
        return None

    def at_end(self):
        return self.i >= len(self.t)

    def eat(self, val=None, kind=None):
        if self.at_end():
            self.err(f"unexpected end (expected {val or kind})")
            return None
        tok = self.peek()
        if val is not None and tok[1] != val:
            self.err(f"expected {val!r}, got {tok[1]!r}", tok)
            return None
        if kind is not None and tok[0] != kind:
            self.err(f"expected {kind}, got {tok[1]!r}", tok)
            return None
        self.i += 1
        return tok

    def skip_to(self, stops):
        while self.i < len(self.t) and self.peek()[1] not in stops:
            self.i += 1

    def skip_balanced(self, open_tok, close_tok):
        if self.peek()[1] != open_tok:
            return
        depth = 0
        while self.i < len(self.t):
            v = self.peek()[1]
            if v == open_tok:
                depth += 1
            elif v == close_tok:
                depth -= 1
                if depth == 0:
                    self.i += 1
                    return
            self.i += 1
        self.err(f"unbalanced {open_tok}...{close_tok}")

    def is_word_like(self, tok):
        return tok[0] in ("word", "opword")

    def is_proc_name(self, tok):
        if tok[0] in ("word", "opword"):
            return True
        if tok[1] in OPERATOR_PROC_NAMES:
            return True
        if tok[1] == "[" and self.peek(1)[1] == "]":
            return True
        return False

    def read_proc_name(self):
        if self.peek()[1] == "[" and self.peek(1)[1] == "]":
            self.eat("[")
            self.eat("]")
            return "[]"
        if self.is_proc_name(self.peek()):
            return self.eat()[1]
        return None

    def is_type_name(self, name, scope):
        if name in FUNDAMENTAL or name in (
            "Object",
            "Place",
            "Time",
            "Ptime",
            "Ctime",
            "character",
        ):
            return True
        _, entry = scope.resolve(name)
        return entry is not None and entry[0] in (
            "class",
            "struct",
            "union",
            "enum",
            "callable-enum",
            "proc",
            "event",
            "lexical-rule",
        )

    
    def has_postfix_op(self, type_name, op, scope):
        _, entry = scope.resolve(type_name)
        if entry and isinstance(entry[1], Scope):
            _, op_entry = entry[1].resolve(op)
            return op_entry is not None and op_entry[0] == "proc"
        return False

    def _get_event_scope(self):
        _, ev_entry = self.cur_scope.resolve("event")
        if not ev_entry:
            return None
        if ev_entry[0] == "proc" and isinstance(ev_entry[1], tuple):
            return ev_entry[1][1]
        if isinstance(ev_entry[1], Scope):
            return ev_entry[1]
        return None

    def is_compatible_type(self, actual, formal):
        if compatible(actual, formal):
            return True
        if actual and formal:
            _, entry = self.cur_scope.resolve(actual)
            if entry and isinstance(entry[1], Scope):
                _, formal_entry = self.cur_scope.resolve(formal)
                if formal_entry and formal_entry[1] in entry[1].visible_scopes:
                    return True
        return False

    # ---------- Main Entry ----------
    def parse(self):
        self.parse_decls(self.file.scope)
        self.verify()

    # ---------- Pass 1: Declarations & Container Hierarchy ----------
    def parse_decls(self, scope, stop_tok=None):
        prev_scope = self.cur_scope
        self.cur_scope = scope
        iterations = 0

        while not self.at_end():
            iterations += 1
            if iterations > MAX_ITER:
                self.err("parse_decls loop limit exceeded")
                break

            tok = self.peek()
            kw = tok[1]
            if stop_tok and kw == stop_tok:
                break

            # _reader := ... / _writer := ...
            if kw in ("_reader", "_writer") and self.peek(1)[1] == ":=":
                self.eat()
                self.eat(":=")
                v = self.eat(kind="word")
                if v:
                    setattr(self.file, kw.lstrip("_"), v[1])
                    if kw == "_reader":
                        comm = self.file.project.communicators.get(v[1])
                        if comm:
                            self.file.reader_scope = comm
                            self.info.append(
                                ("reader", v[1], "known communicator"))
                        else:
                            self.warn(
                                f"_reader := {v[1]}: unknown communicator", v)
                if self.peek()[1] == ";":
                    self.eat(";")

            elif self.grammar.can_handle(kw):
                self.grammar.parse(scope)
                if kw == "lexer":
                    self._sync_lex_module(scope)

            elif kw == "namespace":
                self.parse_namespace(scope)

            elif kw in ("class", "struct", "union"):
                self.parse_class_like(kw, scope)

            elif kw == "enum":
                self.parse_enum(scope)

            elif kw == "info":
                self.parse_info(scope)

            elif kw in ("app", "extern") and self.peek(1)[1] in (
                "proc",
                "func",
                "event",
                "rule",
            ):
                self.eat()
                self.parse_proc(self.peek()[1], scope)

            elif kw in ("proc", "func", "event", "rule", "cfunc"):
                self.parse_proc(kw, scope)

            elif kw == "communicator":
                self.parse_communicator(scope)

            elif kw == "array":
                self.eat("array")
                if self.peek()[0] == "word":
                    arr_name = self.eat()[1]
                    elem_type = self.eat()[1] if self.peek()[
                        0] == "word" else "array"
                    scope.members[arr_name] = ("instance", elem_type)
                self.skip_to((";",))
                if self.peek()[1] == ";":
                    self.eat(";")

            # Usespaces: int::{ proc compare(...); ... };
            elif (
                self.peek(0)[0] == "word"
                and self.peek(1)[1] == "::"
                and self.peek(2)[1] == "{"
            ):
                owner_name = self.eat()[1]
                self.eat("::")
                self.eat("{")
                _, owner_entry = scope.resolve(owner_name)
                if owner_entry and isinstance(owner_entry[1], Scope):
                    target_scope = owner_entry[1]
                else:
                    target_scope = Scope(owner_name, "class", scope)
                    scope.members[owner_name] = ("class", target_scope)
                self.parse_decls(target_scope, stop_tok="}")
                if self.peek()[1] == "}":
                    self.eat("}")
                if self.peek()[1] == ";":
                    self.eat(";")

            elif kw == "extern":
                self.eat("extern")
                if self.peek()[0] == "word":
                    tname = self.eat()[1]
                    if self.peek()[1] == "&" or (self.peek()[1] == "*" and self.has_postfix_op(tname, "*", scope)):
                        self.eat()
                    if self.peek()[0] == "word":
                        iname = self.eat()[1]
                        scope.members[iname] = ("instance", tname)
                if self.peek()[1] == ";":
                    self.eat(";")

            elif kw == "text":
                self.eat("text")
                if self.peek()[0] == "word":
                    name = self.eat()[1]
                    raw_body = ""
                    if self.peek()[1] == "=" and self.peek(1)[0] == "text":
                        self.eat("=")
                        raw_tok = self.eat()[1]
                        raw_body = self._extract_embedded_text(raw_tok)
                    scope.members[name] = ("text-const", raw_body)
                if self.peek()[1] == ";":
                    self.eat(";")

            else:
                # Instance or pointer/reference declaration: Type [*|&] Name [,
                # Name2];
                if self.peek(0)[0] == "word":
                    tname = self.peek()[1]
                    offset = 1
                    if self.peek(offset)[1] == "&" or (self.peek(offset)[1] == "*" and self.has_postfix_op(tname, "*", scope)):
                        offset += 1
                    if self.peek(offset)[0] == "word" and self.is_type_name(
                        tname, scope
                    ):
                        self.eat()
                        if self.peek()[1] in ("&", "*"):
                            self.eat()
                        iname = self.eat()[1]
                        scope.members[iname] = ("instance", tname)
                        while self.peek()[1] == ",":
                            self.eat(",")
                            if self.peek()[1] == "&" or (self.peek()[1] == "*" and self.has_postfix_op(tname, "*", scope)):
                                self.eat()
                            if self.peek()[0] == "word":
                                scope.members[self.eat()[1]] = (
                                    "instance", tname)
                        if self.peek()[1] == ":=":
                            self.eat(":=")
                            if self.is_proc_name(self.peek()):
                                target_tok = self.peek()
                                target_name = self.read_proc_name()
                                _, t_entry = scope.resolve(tname)
                                if t_entry and t_entry[0] == "callable-enum":
                                    allowed = t_entry[1][2]
                                    if target_name not in allowed:
                                        self.err(
                                            f'"{iname}": "{target_name}" is not a member of enum "{tname}" ({", ".join(allowed)})',
                                            target_tok,
                                        )
                        if self.peek()[1] == "{":
                            self.skip_balanced("{", "}")
                        if self.peek()[1] == "[":
                            self.parse_attribute_block(scope)
                        if self.peek()[1] == ";":
                            self.eat(";")
                        continue

                self.i += 1

        self.cur_scope = prev_scope

    def _extract_embedded_text(self, raw_tok):
        if raw_tok.startswith("<<<") and raw_tok.endswith(">>>"):
            return raw_tok[3:-3].strip("\r\n")
        nl = raw_tok.find("\n")
        if nl != -1:
            body = raw_tok[nl + 1:]
            last_nl = body.rfind("\n")
            return body[:last_nl] if last_nl != -1 else ""
        return raw_tok

    def parse_attribute_block(self, owner_scope):
        """Parse [ ... ] attribute blocks attached to classes, procs, events, or instances."""
        if self.peek()[1] != "[":
            return
        self.eat("[")
        while not self.at_end() and self.peek()[1] != "]":
            kw = self.peek()[1]
            if kw == "[":
                self.skip_balanced("[", "]")
                continue
            if kw == "info":
                self.parse_info(owner_scope)
                self.register_info_globally(owner_scope)
                continue
            if kw in ("proc", "func", "rule") or (
                kw == "event"
                and self.peek(1)[1] != "&"
                and self.peek(2)[1] in ("(", "{", "[", "=>", ":")
            ):
                self.parse_proc(kw, owner_scope, in_attr_block=True)
                continue
            if self.peek(0)[0] == "word":
                tname = self.peek()[1]
                if tname not in BUILTIN_KEYWORDS or self.is_type_name(tname, owner_scope):
                    if self.peek(1)[1] in ("&", "*") and self.peek(2)[0] in ("word", "opword"):
                        self.eat()
                        self.eat()
                        aname = self.eat()[1]
                        owner_scope.members[aname] = ("field", tname)
                        if self.peek()[1] == ";":
                            self.eat(";")
                        continue
                    if self.peek(1)[0] in ("word", "opword") and self.peek(1)[1] not in ("&", "*"):
                        self.eat()
                        aname = self.eat()[1]
                        owner_scope.members[aname] = ("field", tname)
                        if self.peek()[1] == ";":
                            self.eat(";")
                        continue

            self.i += 1
        if self.peek()[1] == "]":
            self.eat("]")

    def register_info_globally(self, src_scope):
     """Ensure info-values and event attributes declared inside [ ... ] are visible file-wide."""
     for k, v in src_scope.members.items():
         if isinstance(v, tuple) and (v[0] == "info-value" or src_scope.name == "event"):
             self.file.scope.members.setdefault(k, v)

    def parse_namespace(self, parent_scope):
        self.eat("namespace")
        ns_name = self.eat()[1] if self.peek()[0] == "word" else "<anon_ns>"
        ns_scope = Scope(ns_name, "namespace", parent_scope)
        parent_scope.members[ns_name] = ("namespace", ns_scope)
        if self.peek()[1] == "{":
            self.eat("{")
            self.parse_decls(ns_scope, stop_tok="}")
            if self.peek()[1] == "}":
                self.eat("}")
        if self.peek()[1] == ";":
            self.eat(";")

    def parse_class_like(self, kw, parent_scope):
        self.eat(kw)
        cname = None
        if self.peek()[1] == "<<":
            self.eat("<<")
            inner = []
            while not self.at_end() and self.peek()[1] != ">>":
                inner.append(self.eat()[1])
            if self.peek()[1] == ">>":
                self.eat(">>")
            if self.peek()[0] == "word":
                cname = self.eat()[1]
            elif inner:
                cname = inner[-1]
        elif self.peek()[0] == "word":
            cname = self.eat()[1]

        if not cname:
            return
        existing = parent_scope.members.get(cname)
        if existing and existing[0] == "class" and isinstance(existing[1], Scope):
            cls_scope = existing[1]
        else:
            cls_scope = Scope(cname, "class", parent_scope)
            parent_scope.members[cname] = ("class", cls_scope)

        # Template parameters <typename T>
        if self.peek()[1] == "<":
            self.parse_template_params(cls_scope)

        # Base class or typedef alias (e.g., class human : object; or class age
        # Time.years;)
        if self.peek()[1] == ":":
            self.eat(":")
            if self.peek()[0] == "word":
                base = self.eat()[1]
                _, base_entry = parent_scope.resolve(base)
                if base_entry and isinstance(base_entry[1], Scope):
                    cls_scope.visible_scopes.append(base_entry[1])
        elif self.peek()[0] == "word":
            alias_target = self.eat()[1]
            _, target_entry = parent_scope.resolve(alias_target)
            if target_entry and isinstance(target_entry[1], Scope):
                cls_scope.visible_scopes.append(target_entry[1])
            while self.peek()[1] == ".":
                self.eat(".")
                if self.peek()[0] == "word":
                    self.eat()

        if self.peek()[1] == "{":
            self.eat("{")
            while not self.at_end() and self.peek()[1] != "}":
                sub_kw = self.peek()[1]
                if (
                    sub_kw in ("public", "private", "protected")
                    and self.peek(1)[1] == ":"
                ):
                    self.i += 2
                    continue
                if sub_kw in ("class", "struct", "union"):
                    self.parse_class_like(sub_kw, cls_scope)
                    continue
                if sub_kw == "enum":
                    self.parse_enum(cls_scope)
                    continue
                if self.grammar.can_handle(sub_kw):
                    self.grammar.parse(cls_scope)
                    if sub_kw == "lexer":
                        self._sync_lex_module(cls_scope)
                    continue
                if sub_kw in ("app", "extern") and self.peek(1)[1] in (
                    "proc",
                    "func",
                    "event",
                ):
                    self.eat()
                    self.parse_proc(self.peek()[1], cls_scope)
                    continue
                if sub_kw in ("proc", "func", "event"):
                    self.parse_proc(sub_kw, cls_scope)
                    continue
                if sub_kw == "array":
                    self.eat("array")
                    if self.peek()[0] == "word":
                        cls_scope.members[self.eat()[1]] = ("field", "array")
                    self.skip_to((";",))
                    if self.peek()[1] == ";":
                        self.eat(";")
                    continue
                # Member fields: Type [*|&] name [, name2];
                # Member fields: Type [*|&] name [, name2];
                if self.peek(0)[0] == "word":
                    tname = self.peek()[1]
                    has_mod = self.peek(1)[1] == "&" or (self.peek(1)[1] == "*" and self.has_postfix_op(tname, "*", cls_scope))
                    offset = 2 if has_mod else 1
                    if self.peek(offset)[0] == "word":
                        self.eat()
                        if has_mod:
                            self.eat()
                        mname = self.eat()[1]
                        cls_scope.members[mname] = ("field", tname)
                        while self.peek()[1] == ",":
                            self.eat(",")
                            if self.peek()[1] == "&" or (self.peek()[1] == "*" and self.has_postfix_op(tname, "*", cls_scope)):
                                self.eat()
                            if self.peek()[0] == "word":
                                extra = self.eat()[1]
                                cls_scope.members[extra] = ("field", tname)
                        if self.peek()[1] == ";":
                            self.eat(";")
                        continue
                self.i += 1
            if self.peek()[1] == "}":
                self.eat("}")

        if self.peek()[1] == "[":
            self.parse_attribute_block(cls_scope)

        if self.peek()[1] == "::" and self.peek(1)[1] == "{":
            self.eat("::")
            self.eat("{")
            self.parse_decls(cls_scope, stop_tok="}")
            if self.peek()[1] == "}":
                self.eat("}")

        if self.peek()[1] == ";":
            self.eat(";")

    def parse_enum(self, parent_scope):
        self.eat("enum")
        name_tok = self.eat(kind="word")
        if not name_tok:
            return
        ename = name_tok[1]

        callable_kind = None
        callable_params = None
        if self.peek()[1] == "(":
            self.eat("(")
            if self.peek()[1] in ("proc", "func", "rule", "lexer"):
                callable_kind = self.eat()[1]
                if self.peek()[1] == "(":
                    callable_params = self.parse_params()
                while not self.at_end() and self.peek()[1] != ")":
                    self.eat()
                if self.peek()[1] == ")":
                    self.eat(")")
            else:
                # Rewind and skip standard data base type like (int) or (int number, string name)
                self.i -= 1
                self.skip_balanced("(", ")")

        vals = []
        if self.peek()[1] == "{":
            self.eat("{")
            while not self.at_end() and self.peek()[1] != "}":
                tok = self.peek()
                if tok[1] not in (",", ";") and (
                    tok[0] in ("word", "opword", "number") or tok[1] in OPERATOR_PROC_NAMES
                ):
                    member_name = tok[1]
                    vals.append(member_name)
                    if callable_kind:
                        s, existing = parent_scope.resolve(member_name)
                        if not s:
                            self.err(f'enum "{ename}": "{member_name}" is not declared', tok)
                        elif callable_kind == "lexer":
                            if existing[0] != "lexical-rule" or existing[1].kind != "lexer":
                                self.err(f'enum "{ename}": "{member_name}" is not a lexer', tok)
                        else:
                            if existing[0] != "proc":
                                self.err(f'enum "{ename}": "{member_name}" is not a procedure', tok)
                            elif callable_params is not None:
                                formals = existing[1][0] if isinstance(existing[1], tuple) else (existing[1] or [])
                                if len(formals) != len(callable_params):
                                    self.err(
                                        f'enum "{ename}": "{member_name}" parameter count ({len(formals)}) does not match ({len(callable_params)})',
                                        tok,
                                    )
                    else:
                        parent_scope.members[member_name] = ("enum-val", ename)
                self.i += 1
            if self.peek()[1] == "}":
                self.eat("}")

        if self.peek()[1] == ";":
            self.eat(";")

        if callable_kind:
            parent_scope.members[ename] = ("callable-enum", (callable_kind, callable_params, vals))
        else:
            parent_scope.members[ename] = ("enum", vals)

    def parse_info(self, parent_scope):
        self.eat('info')
        info_name = self.read_commented_name()
        vals = []
        if self.peek()[1] == '{':
            self.eat('{')
            while not self.at_end() and self.peek()[1] != '}':
                tok = self.peek()
                if tok[0] in ('word', 'opword') or tok[1] in OPERATOR_PROC_NAMES:
                    vals.append(tok[1])
                self.i += 1
            if self.peek()[1] == '}':
                self.eat('}')
        elif self.peek()[0] == 'word':
            ename = self.eat()[1]
            _, entry = parent_scope.resolve(ename)
            if entry and entry[0] == 'enum':
                vals = entry[1]

        if self.peek()[1] == '<':
            self.skip_balanced('<', '>')
        params = self.parse_params()
        if self.peek()[1] == '/' and self.peek(1)[1] == 'priority':
            self.eat('/')
            self.eat('priority')
            if self.peek()[1] == '(':
                self.skip_balanced('(', ')')

        if parent_scope.kind == 'class':
            params = [(parent_scope.name, 'this', 'in')] + params

        if info_name:
            parent_scope.members[info_name] = ('info-group', (vals, params))
        for v in vals:
            parent_scope.members[v] = ('info-value', (vals, params))
        if parent_scope.kind == 'class':
            self.register_info_globally(parent_scope)
        if self.peek()[1] == '{':
            self.skip_balanced('{', '}')
        elif self.peek()[1] == ';':
            self.eat(';')

    def parse_proc(self, kw, parent_scope, in_attr_block=False):
        self.eat(kw)
        if self.peek()[1] == "<" and self.peek(1)[1] != "(":
            self.skip_balanced("<", ">")

        # Unnamed procedure: proc (Person &person, Cloth &cloth, out char size);
        if self.peek()[1] == "(":
            params = self.parse_params()
            self.unnamed_procs.append(params)
            for ftype, pname, _ in params:
                if pname:
                    parent_scope.members[pname] = ("anon-param", ftype)
        if self.peek()[0] == "word" and self.peek(1)[1] == "[":
            ev_name = self.eat()[1]
            _, existing_ev = parent_scope.resolve(ev_name)
            ev_scope = (
                existing_ev[1]
                if (existing_ev and isinstance(existing_ev[1], Scope))
                else Scope(ev_name, "class", parent_scope)
            )
            parent_scope.members[ev_name] = ("class", ev_scope)
            self.parse_attribute_block(ev_scope)
            if self.peek()[1] == ";":
                self.eat(";")
            return

        if self.peek()[1] == "[":
            ev_scope = self._get_event_scope() or Scope(kw, "class", parent_scope)
            parent_scope.members.setdefault(kw, ("class", ev_scope))
            self.parse_attribute_block(ev_scope)
            if self.peek()[1] == ";":
                self.eat(";")
            return


        # Commented unnamed proc: proc <<prc>>(...)
        if self.peek()[1] == '<<':
            commented_name = self.read_commented_name()
            params = self.parse_params()
            self.unnamed_procs.append(params)
            proc_scope = Scope(commented_name or '<anon_proc>', 'proc', parent_scope)
            for ftype, pname, _ in params:
                if pname:
                    parent_scope.members[pname] = ('anon-param', ftype)
                    proc_scope.members[pname] = ('field', ftype)
            if commented_name:
                parent_scope.members[commented_name] = ('proc', (params, proc_scope))
            if self.peek()[1] == '[':
                self.parse_attribute_block(parent_scope)
            if self.peek()[1] == '{':
                self.skip_balanced('{', '}')
            elif self.peek()[1] == ';':
                self.eat(';')
            return

        if self.peek()[1] == "[":
            ev_scope = self._get_event_scope() or Scope(kw, "class", parent_scope)
            parent_scope.members.setdefault(kw, ("class", ev_scope))
            self.parse_attribute_block(ev_scope)
            if self.peek()[1] == ";":
                self.eat(";")
            return

        pname = self.read_proc_name()
        if not pname:
            return

        # Qualified proc definition: proc human::implant(plant what)
        target_scope = parent_scope
        if self.peek()[1] == "::":
            self.eat("::")
            _, owner_entry = parent_scope.resolve(pname)
            if owner_entry and isinstance(owner_entry[1], Scope):
                target_scope = owner_entry[1]
            elif owner_entry and owner_entry[0] == "instance":
                _, cls_entry = parent_scope.resolve(owner_entry[1])
                if cls_entry and isinstance(cls_entry[1], Scope):
                    target_scope = cls_entry[1]
            qname = self.read_proc_name()
            if qname:
                pname = qname

        existing_ev = target_scope.members.get(pname) if pname == "event" else None
        if existing_ev and isinstance(existing_ev[1], Scope):
            proc_scope = existing_ev[1]
        else:
            proc_scope = Scope(pname, "proc", target_scope)

        if self.peek()[1] == "<":
            self.parse_template_params(proc_scope)

        params = self.parse_params()
        for ftype, param_name, _ in params:
            if param_name:
                proc_scope.members[param_name] = ("field", ftype)

        # Optional /priority(+10) modifier
        if self.peek()[1] == "/" and self.peek(1)[1] == "priority":
            self.eat("/")
            self.eat("priority")
            if self.peek()[1] == "(":
                self.skip_balanced("(", ")")

        # Optional causal return signature: => effect() or => new *@{tp}
        causal_tokens = []
        if self.peek()[1] == "=>":
            self.eat("=>")
            while not self.at_end() and self.peek()[1] not in (";", "{"):
                causal_tokens.append(self.eat())

        prev_member = target_scope.members.get(pname)
        entry_kind = "class" if kw == "event" else "proc"
        payload = (
            proc_scope
            if kw == "event"
            else (params, proc_scope, causal_tokens, in_attr_block)
        )
        target_scope.members[pname] = (entry_kind, payload)
        if target_scope.kind == "class":
            self.file.scope.members.setdefault(
                pname, ("proc", (params, proc_scope, causal_tokens, in_attr_block))
            )

        if self.peek()[1] == "[":
            self.parse_attribute_block(proc_scope)

        if self.peek()[1] == ":=":
            self.eat(":=")
            if self.peek()[1] == "it" and self.peek(1)[1] in ("::", "@"):
                self.eat("it")
                sep = self.eat()[1]

                if self.is_proc_name(self.peek()):
                    alias_target = self.read_proc_name()
                    t_entry = prev_member if alias_target == pname else None
                    if not t_entry or not (t_entry[0] == "proc" and isinstance(t_entry[1], tuple) and t_entry[1][0]):
                        _, t_entry = target_scope.resolve(alias_target)
                    if not t_entry or not (t_entry[0] == "proc" and isinstance(t_entry[1], tuple) and t_entry[1][0]):
                        _, t_entry = self.file.scope.resolve(alias_target)
                    if t_entry and t_entry[0] == "proc" and isinstance(t_entry[1], tuple):
                        aliased_params = t_entry[1][0]
                        if sep == "@" and aliased_params and self.is_compatible_type(target_scope.name, aliased_params[0][0]):
                            aliased_params = aliased_params[1:]
                        target_scope.members[pname] = ("proc", (aliased_params, proc_scope, causal_tokens))
            self.skip_to((";",))
            if self.peek()[1] == ";":
                self.eat(";")

        elif self.peek()[1] == "{":
            self.eat("{")
            self.parse_decls(proc_scope, stop_tok="}")
            if self.peek()[1] == "}":
                self.eat("}")
        elif self.peek()[1] == ";":
            self.eat(";")

    def parse_communicator(self, parent_scope):
        self.eat("communicator")
        name_tok = self.eat(kind="word")
        if not name_tok:
            return
        sc = Scope(name_tok[1], "communication", parent_scope)
        self.file.project.communicators[name_tok[1]] = sc
        parent_scope.members[name_tok[1]] = ("communicator", sc)
        if self.peek()[1] == "{":
            self.eat("{")
            self.parse_decls(sc, stop_tok="}")
            if self.peek()[1] == "}":
                self.eat("}")
        if self.peek()[1] == ";":
            self.eat(";")

    def parse_params(self):
        params = []
        if self.peek()[1] != "(":
            return params
        self.eat("(")
        leading_empty = (self.peek()[1] == ",")
        if leading_empty:
            self.eat(",")
        while not self.at_end() and self.peek()[1] != ")":
            is_out = False
            if self.peek()[1] in ("out", "local"):
                is_out = True
                self.eat()

            tname = None
            if self.peek()[0] == "word":
                tname = self.eat()[1]

            if tname and (self.peek()[1] == "&" or (self.peek()[1] == "*" and self.has_postfix_op(tname, "*", self.cur_scope))):
                self.eat()

            pname = None
            if self.peek()[0] == "word" and self.peek()[1] not in (",", ")"):
                pname = self.eat()[1]

            if self.peek()[1] in ("...", ".."):
                self.eat()

            if tname:
                params.append((tname, pname, is_out))

            if self.peek()[1] == ",":
                self.eat(",")
            elif self.peek()[1] != ")":
                self.i += 1

        if self.peek()[1] == ")":
            self.eat(")")
        if leading_empty and len(params) == 1:
            tname, pname, _ = params[0]
            params[0] = (tname, pname, "postfix")
        return params

    def parse_template_params(self, target_scope):
        """Parse <typename tp, class T> and register template type parameters in target_scope."""
        if self.peek()[1] != "<":
            return
        self.eat("<")
        while not self.at_end() and self.peek()[1] != ">":
            if self.peek()[1] in ("typename", "class"):
                self.eat()
                if self.peek()[0] == "word":
                    tparam = self.eat()[1]
                    target_scope.members[tparam] = ("class", Scope(tparam, "class", target_scope))
            else:
                self.eat()
        if self.peek()[1] == ">":
            self.eat(">")

    # ---------- Pass 2: Semantic Verification & Reference Checking ----------
    def read_dot_path(self):
        """Consume a.b.c and return list of segment names."""
        parts = [self.eat()[1]]
        while self.peek()[1] == "." and self.peek(1)[0] == "word":
            self.eat(".")
            parts.append(self.eat()[1])
        return parts

    def expect_sentence_separator(self, context_tok):
        """Enforce Section 2.16: 'action, association, association..;' requires ',' or ';' between clauses."""
        if self.at_end():
            return
        nxt = self.peek()
        valid_next = {
            ",",
            ";",
            ")",
            "]",
            "}",
            "=>",
            "+",
            "-",
            "*",
            "/",
            "==",
            "!=",
            "<",
            ">",
            "<=",
            ">=",
            "&&",
            "||",
            "=",
            ":=",
            "=:",
            ".",
            "::",
            "@",
            "@@",
            "..",
        }
        if nxt[1] not in valid_next and nxt[0] != "opword":
            self.err(
                f'missing "," or ";" before "{nxt[1]}" in sentence (expected "action, association, ...")',
                nxt,
            )

    def invoke_direct_lexer(self, name, name_tok, lexer_rule):
        """
        Invoke a non-implicit `lexer` directly as a text phrase interpreter:
          - `lit0_int 32;`  -> OK
          - `lit0_int xxx;` -> Error
          - `lit0_int(32);` -> Error ('(' is part of the raw stream "(32)")
          - `lit_int 32;`   -> Error (`lit_int` is `implicit` and cannot be invoked directly)
        """
        if lexer_rule.implicit:
            self.err(
                f'implicit lexer "{name}" cannot be invoked directly (use "lex.{name}(...)" or an implicit text phrase)',
                name_tok,
            )
            self.skip_to((";",))
            if not self.at_end() and self.peek()[1] == ";":
                self.eat(";")
            return

        if self.at_end() or self.peek()[1] == ";":
            self.err(f'lexer "{name}" expected lexical input before ";"', name_tok)
            if not self.at_end() and self.peek()[1] == ";":
                self.eat(";")
            return

        start_tok = self.peek()
        last_tok = start_tok
        while not self.at_end() and self.peek()[1] != ";":
            last_tok = self.eat()

        raw_slice = self._source_span(start_tok, last_tok) or last_tok[1]
        norm_slice, _ = normalize_lexical_stream(raw_slice)

        if not self.at_end() and self.peek()[1] == ";":
            self.eat(";")

        engine = GrammarEngine(self.cur_scope)
        ok, res = engine.parse_with_lexer(lexer_rule, norm_slice, require_full_match=True)
        if ok:
            self.info.append(("lexer-exec", f"{name} {norm_slice}", "OK"))
            self.ast.append(
                ASTNode(
                    "LexerExec",
                    name=name,
                    line=name_tok[3],
                    col=name_tok[4],
                    input=norm_slice,
                    tree=res.to_dict(),
                )
            )
        else:
            self.err(f"{res} (input: {norm_slice!r})", start_tok)

    def _consume_lex_call_input(self, full_name, name_tok):
        """Consume `(...)` in `lex.<name>(...)` and return (raw_input, start_tok) or (None, None)."""
        if self.peek()[1] != "(":
            self.err(f'{full_name}: procedure call requires "(...)"', name_tok)
            return None, None

        self.eat("(")
        if self.at_end() or self.peek()[1] == ")":
            if not self.at_end() and self.peek()[1] == ")":
                self.eat(")")
            self.err(f'{full_name}: expected argument inside "(...)"', name_tok)
            self.expect_sentence_separator(name_tok)
            return None, None

        start_tok = self.peek()
        last_tok = start_tok
        depth = 1
        while not self.at_end():
            t = self.peek()
            if t[1] == "(":
                depth += 1
            elif t[1] == ")":
                depth -= 1
                if depth == 0:
                    self.eat(")")
                    break
            last_tok = self.eat()

        if start_tok == last_tok and start_tok[0] == "word":
            arg_name = start_tok[1]
            _, arg_entry = self.cur_scope.resolve(arg_name)
            if arg_entry and arg_entry[0] == "text-const":
                self.explicitly_lexed_texts.add(arg_name)
                return arg_entry[1], start_tok
            self.err(f'{full_name}: "{arg_name}" is not a valid lexical/text constant', start_tok)
            self.expect_sentence_separator(name_tok)
            return None, None

        if start_tok == last_tok and start_tok[0] in ("string", "char"):
            return start_tok[1][1:-1], start_tok

        if start_tok == last_tok and start_tok[0] == "text":
            return self._extract_embedded_text(start_tok[1]), start_tok

        return self._source_span(start_tok, last_tok) or last_tok[1], start_tok

    def invoke_lex_module_proc(self, full_name, name_tok, lexer_rule, stmt_tok=None):
        """Invoke a user-declared lexer through virtual module `lex` (`lex.lit_int(...)`)."""
        raw_input, start_tok = self._consume_lex_call_input(full_name, name_tok)
        if raw_input is None:
            return
        norm_input, _ = normalize_lexical_stream(raw_input)
        engine = GrammarEngine(self.cur_scope)
        ok, res = engine.parse_with_lexer(lexer_rule, norm_input, require_full_match=True)
        if ok:
            display_call = self._source_span(stmt_tok or name_tok) or f"{full_name}({norm_input})"
            self.info.append(("call", display_call, "OK"))
            self.ast.append(ASTNode("Call", name=full_name, line=name_tok[3], col=name_tok[4], input=norm_input, tree=res.to_dict()))
        else:
            self.err(f"{res} (input: {norm_input!r})", start_tok)
        self.expect_sentence_separator(name_tok)

    def invoke_builtin_lex_proc(self, full_name, name_tok, syntax_kw, stmt_tok=None):
        """Invoke a built-in Language T lexical structure through `lex` (e.g. `lex.if("if (a < b) a = b;");`)."""
        raw_input, start_tok = self._consume_lex_call_input(full_name, name_tok)
        if raw_input is None:
            return
        try:
            inner_tokens = tokenize_t(raw_input)
        except SyntaxError as exc:
            self.err(f"{full_name}: lexical error in input ({exc})", start_tok)
            self.expect_sentence_separator(name_tok)
            return
        if not inner_tokens:
            self.err(f'{full_name}: empty lexical input', start_tok)
            self.expect_sentence_separator(name_tok)
            return
        if inner_tokens[0][1] != syntax_kw:
            self.err(f'{full_name}: expected "{syntax_kw}" structure, got {inner_tokens[0][1]!r}', start_tok)
            self.expect_sentence_separator(name_tok)
            return
        if syntax_kw in ("if", "while", "for", "switch") and (len(inner_tokens) < 2 or inner_tokens[1][1] != "("):
            self.err(f'{full_name}: expected "(" after "{syntax_kw}"', start_tok)
            self.expect_sentence_separator(name_tok)
            return
        display_call = self._source_span(stmt_tok or name_tok) or f"{full_name}({raw_input!r})"
        self.info.append(("call", display_call, "OK"))
        self.ast.append(ASTNode("Call", name=full_name, line=name_tok[3], col=name_tok[4], syntax=syntax_kw, input=raw_input))
        self.expect_sentence_separator(name_tok)


    def verify(self):
        self.i = 0
        self.cur_scope = self.file.scope
        self.scope_stack = []
        self._sync_lex_module(self.file.scope)
        self.grammar.verify_scope(self.file.scope)

        while not self.at_end():
            tok = self.peek()
            w = tok[1]

            # Exit namespace block when hitting matching '}'
            if w == '}' and self.scope_stack:
                self.eat('}')
                self.cur_scope = self.scope_stack.pop()
                if self.peek()[1] == ';':
                    self.eat(';')
                continue

            if w == '<<':
                self.skip_balanced('<<', '>>')
                continue

            # Imperative (#) or Indicative (^) mood prefix
            is_imperative = False
            if w in ('#', '^'):
                is_imperative = (w == '#')
                self.eat()
                tok = self.peek()
                w = tok[1]

            if not self.is_word_like(tok):
                if w == "}" and self.peek(1)[1] == "@":
                    self.eat("}")
                    self.verify_association_chain(head_scope=self._get_event_scope())
                    continue
                self.eat()
                continue

            # Enter namespace blocks so statements inside are verified
            if w == "namespace":
                self.eat("namespace")
                ns_name = self.eat()[1] if self.peek()[
                    0] == "word" else "<anon_ns>"
                if self.peek()[1] == "{":
                    self.eat("{")
                    _, ns_entry = self.cur_scope.resolve(ns_name)
                    if ns_entry and isinstance(ns_entry[1], Scope):
                        self.scope_stack.append(self.cur_scope)
                        self.cur_scope = ns_entry[1]
                continue

            # Verify causal return expressions (=> ...) on procedure declarations, then skip declaration body
            if w in ("class", "struct", "union", "enum", "info", "proc", "func", "event", "rule", "communicator", "extern", "text", "app", "array") or w in LEXICAL_KEYWORDS:
                self.verify_declaration_causal_returns()
                self.skip_declaration()
                continue

            # Skip _reader := ... / _writer := ... header assignments
            if w in ("_reader", "_writer") and self.peek(1)[1] == ":=":
                self.eat()
                self.eat(":=")
                if self.peek()[0] == "word":
                    self.eat()
                if self.peek()[1] == ";":
                    self.eat(";")
                continue

            # Resolve potentially dot-qualified path
            path = self.read_dot_path()
            full_name = ".".join(path)
            s, entry = self.cur_scope.resolve_path(path)

            # Virtual module procedure call: `lex.lit_int(32);`, `lex.lit0_int(32);`
            if s is not None and entry[0] == "builtin-lex-proc":
                self.invoke_builtin_lex_proc(full_name, tok, entry[1], stmt_tok=tok)
                continue

            if s is not None and entry[0] == "builtin-lex-proc":
                self.invoke_builtin_lex_proc(full_name, tok, entry[1], stmt_tok=tok)
                continue

            if s is not None and entry[0] == "lex-proc":
                self.invoke_lex_module_proc(full_name, tok, entry[1], stmt_tok=tok)
                continue

            # Direct lexer interpreter invocation: `lit0_int 32;`, `lit0_int xxx;`
            if (
                s is not None
                and entry[0] == "lexical-rule"
                and entry[1].kind == "lexer"
            ):
                self.invoke_direct_lexer(full_name, tok, entry[1])
                continue

            # Skip template argument lists like row<tree> (but NOT comparisons like a < b)
            if self.peek()[1] == '<' and s is not None and entry[0] in ('class', 'struct', 'union', 'proc'):
                self.skip_balanced('<', '>')

            # Skip plurality suffix '..'
            if self.peek()[1] == "..":
                self.eat("..")

            # Skip instance declarations: TypeName [*|&] InstanceName [, InstanceName2] [ := init ] [ [...] ];
            if s is not None and entry[0] in (
                    "class", "struct", "union", "enum", "callable-enum"):
                tname = path[-1]
                if (self.peek()[1] == "&" or (self.peek()[1] == "*" and self.has_postfix_op(tname, "*", self.cur_scope))) and self.peek(1)[0] == "word":
                    self.eat()
                if self.peek()[0] == "word":
                    self.eat()
                    while self.peek()[1] == ",":
                        self.eat(",")
                        if (self.peek()[1] == "&" or (self.peek()[1] == "*" and self.has_postfix_op(tname, "*", self.cur_scope))) and self.peek(1)[0] == "word":
                            self.eat()
                        if self.peek()[0] == "word":
                            self.eat()
                    if self.peek()[1] == ":=":
                        self.skip_to((";",))
                    if self.peek()[1] == "{":
                        self.skip_balanced("{", "}")
                    if self.peek()[1] == "[":
                        self.skip_balanced("[", "]")
                    if self.peek()[1] == ";":
                        self.eat(";")
                    continue

            # 0. Dot-qualified member call: #ac.deposit(15.0);
            if len(path) >= 2 and self.peek()[1] == "(":
                head_s, head_entry = self.cur_scope.resolve(path[0])
                recv_type = head_entry[1] if (head_s is not None and head_entry[0] in ("instance", "field", "anon-param")) else False
                self.verify_call(
                    full_name,
                    tok,
                    s,
                    entry,
                    is_imperative=is_imperative,
                    stmt_tok=tok,
                    receiver_bound=recv_type,
                )
                continue
        
            # 1. Object/Instance constraint or application: Peter . { name = "Peter"; ... }
            if self.peek()[1] == "." and self.peek(1)[1] == "{":


                self.eat(".")
                self.eat("{")
                if s is None:
                    self.err(
                        f'"{full_name}" not declared before application', tok)
                    self.skip_balanced_inner("{", "}")
                elif entry[0] in ("instance", "class"):
                    cls_name = entry[1] if entry[0] == "instance" else path[-1]
                    _, cls_entry = self.cur_scope.resolve(cls_name)
                    cls_scope = (
                        cls_entry[1]
                        if cls_entry and isinstance(cls_entry[1], Scope)
                        else None
                    )
                    if cls_scope:
                        self.verify_block(cls_scope)
                    else:
                        self.skip_balanced_inner("{", "}")
                else:
                    self.skip_balanced_inner("{", "}")
                continue

            # 2. Application block or call via :: (e.g., obj::{ ii = 4; }, a::assign(3), b::=c)
            if self.peek()[1] == "::":
                self.eat("::")
                if s is None:
                    self.warn(f'"{full_name}" not declared before "::"', tok)
                if self.peek()[1] == "{":
                    self.eat("{")
                    self.skip_balanced_inner("{", "}")
                elif self.is_proc_name(self.peek()):
                    m_tok = self.peek()
                    m_name = self.read_proc_name()
                    if self.peek()[1] == "..":
                        self.eat("..")
                    target_scope = None
                    if s and isinstance(entry[1], Scope):
                        target_scope = entry[1]
                    elif s and entry[0] == "instance":
                        _, cls_entry = self.cur_scope.resolve(entry[1])
                        if cls_entry and isinstance(cls_entry[1], Scope):
                            target_scope = cls_entry[1]
                    m_s, m_entry = (
                        target_scope.resolve(m_name)
                        if target_scope
                        else (None, None)
                    )
                    if m_s is None:
                        m_s, m_entry = self.cur_scope.resolve(m_name)
                    if self.peek()[1] == "@" and m_s is None:
                        self.verify_association_chain(head_scope=self._get_event_scope())
                        continue
                    else:
                        self.verify_call(
                            f"{full_name}::{m_name}",
                            m_tok,
                            m_s,
                            m_entry,
                            is_imperative=is_imperative,
                            stmt_tok=tok,
                            receiver_bound=(entry[1] if (s is not None and entry and entry[0] == "instance") else False),
                        )
                        continue

            # 2b. Sentence-initial implicit application (:: omitted: x from_int(a), b = c, b=(4))
            is_passive = (
                self.peek()[1] == "+"
                and self.peek(1)[0] == "word"
                and self.peek(2)[1] in ("::", "(")
            )
            if (
                not is_passive
                and s is not None
                and entry[0] in ("instance", "class")
                and self.is_proc_name(self.peek())
            ):
                m_tok = self.peek()
                m_name = self.read_proc_name()
                if self.peek()[1] == "..":
                    self.eat("..")
                target_scope = None
                if isinstance(entry[1], Scope):
                    target_scope = entry[1]
                elif entry[0] == "instance":
                    _, cls_entry = self.cur_scope.resolve(entry[1])
                    if cls_entry and isinstance(cls_entry[1], Scope):
                        target_scope = cls_entry[1]
                m_s, m_entry = (
                    target_scope.resolve(m_name)
                    if target_scope
                    else (None, None)
                )
                in_owner_scope = False
                if m_s is not None:
                    in_owner_scope = True
                else:
                    m_s, m_entry = self.cur_scope.resolve(m_name)

                # Postfix / infix info statement: `grass green;` or `a < b;` (Spec 2.11)
                if m_s is not None and m_entry[0] == "info-value" and self.peek()[1] != "(":
                    info_params = m_entry[1][1] if isinstance(m_entry[1], tuple) else []
                    if len(info_params) < 2:
                        self.err(f'info "{m_name}" is prefix-only and cannot be used in postfix position after "{full_name}"', m_tok)
                    elif info_params[1][0] != "out":
                        if not self.at_end() and self.peek()[1] not in (";", ",", ")", "]", "}", "@"):
                            arg2_tok = self.eat()
                            a2_type = self.infer_type(arg2_tok[1])
                            f2_type = info_params[1][0]
                            if not self.is_compatible_type(a2_type, f2_type):
                                self.err(f"{m_name}: operand 2 type {a2_type} vs formal {f2_type}", arg2_tok)
                    self.info.append(("info", f"{full_name} {m_name}", "OK"))
                    self.expect_sentence_separator(m_tok)
                    continue

                # Top-level postfix unary operator: `a++;` where `proc ++(, int &x)`
                if not in_owner_scope and m_s is not None and m_entry[0] == "proc" and self.peek()[1] != "(":
                    formals = m_entry[1][0] if isinstance(m_entry[1], tuple) else (m_entry[1] or [])
                    if not (len(formals) == 1 and formals[0][2] == "postfix"):
                        self.err(f'"{m_name}" is not declared as a postfix operator (expected "(, {entry[1]} ...)")', m_tok)
                    else:
                        ftype = formals[0][0]
                        atype = self.infer_type(full_name)
                        if not self.is_compatible_type(atype, ftype):
                            self.err(f"{m_name}: operand type {atype} vs formal {ftype}", tok)
                        self.info.append(("call", f"{full_name} {m_name}", "OK"))
                        self.ast.append(ASTNode("Call", name=m_name, line=m_tok[3], col=m_tok[4], args=[full_name]))
                        self.expect_sentence_separator(m_tok)
                        continue

                self.verify_call(
                    f"{full_name} {m_name}",
                    m_tok,
                    m_s,
                    m_entry,
                    is_imperative=is_imperative,
                    stmt_tok=tok,
                    receiver_bound=(entry[1] if entry[0] == "instance" else False),
                )
                continue

            # 3. Parameter qualifier @@ (e.g., i@@p(13, 12.5) or object@@owner(State))
            if self.peek()[1] == "@@":
                self.eat("@@")
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'"{full_name}" qualifier not declared', tok)
                continue

            # 4. Type-qualified association: Person(Mike)@[cloth(Shirt), size('L')]
            if self.peek()[1] == "(" and self.is_followed_by_at():
                self.verify_typed_association(full_name, tok, s, entry)
                continue

            # 4b. Causal relation: cause() => effect(); (Spec 2.4, p. 9)
            if self.is_followed_by_causal():
                if self.peek()[1] == "(":
                    self.eat("(")
                    self.collect_call_args()
                self.eat("=>")
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(
                        f'causal initiator "{full_name}" not declared', tok)
                eff_tok = self.peek()
                if not self.is_word_like(eff_tok):
                    self.err(
                        'expected effect event/procedure after "=>"', eff_tok)
                    continue
                eff_path = self.read_dot_path()
                eff_name = ".".join(eff_path)
                eff_s, _ = self.cur_scope.resolve_path(eff_path)
                if eff_s is None and eff_name not in BUILTIN_KEYWORDS:
                    self.warn(
                        f'causal effect "{eff_name}" not declared', eff_tok)
                if self.peek()[1] == "(":
                    self.eat("(")
                    self.collect_call_args()
                self.info.append(
                    ("causal", f"{full_name} => {eff_name}", "OK"))
                self.ast.append(
                    ASTNode(
                        "CausalRelation",
                        line=tok[3],
                        col=tok[4],
                        cause=full_name,
                        effect=eff_name,
                    )
                )
                self.expect_sentence_separator(eff_tok)
                continue

            # 5. Procedure / Info / Attribute constraint call: p(3, 12.5), measureClothSize(...), during(...)
            if self.peek()[1] == "(":
                if s is None:
                    _, ev_entry = self.cur_scope.resolve("event")
                    if ev_entry and isinstance(ev_entry[1], Scope):
                        s, entry = ev_entry[1].resolve(full_name)
                self.verify_call(full_name, tok, s, entry,
                                 is_imperative=is_imperative)
                while self.peek()[1] == "." and self.peek(1)[0] == "word":
                    self.eat(".")
                    self.eat()
                continue

            # 6. Info adjective/adverb prefix: green grass / from row<tree>
            if s and entry[0] == "info-value":
                if self.peek()[0] == "word":
                    target = self.peek()[1]
                    self.info.append(("info", f"{full_name} {target}", "OK"))
                continue

            # 6c. Passive voice: cup + Bob::put(table, @);
            if (
                self.peek()[1] == "+"
                and self.peek(1)[0] == "word"
                and (self.peek(2)[1] == "::" or self.peek(2)[1] == "(")
            ):
                self.eat("+")
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(
                        f'passive subject "{full_name}" not declared', tok)
                agent_tok = self.eat()
                agent_name = agent_tok[1]
                verb_name = agent_name
                if self.peek()[1] == "::":
                    self.eat("::")
                    if self.is_word_like(self.peek()):
                        verb_name = self.eat()[1]
                while self.peek()[1] == "." and self.peek(1)[0] == "word":
                    self.eat(".")
                    self.eat()
                has_at_ref = False
                if self.peek()[1] == "(":
                    self.eat("(")
                    save_i = self.i
                    depth = 1
                    while not self.at_end() and depth > 0:
                        v = self.peek()[1]
                        if v == "(":
                            depth += 1
                        elif v == ")":
                            depth -= 1
                        elif v == "@" and depth == 1:
                            has_at_ref = True
                        self.eat()
                    self.i = save_i
                    self.collect_call_args()
                if not has_at_ref:
                    self.warn(
                        f'passive construction "{full_name} + {agent_name}::{verb_name}(...)" is missing "@" back-reference',
                        agent_tok,
                    )
                self.info.append(
                    ("passive", f"{full_name} + {agent_name}::{verb_name}", "OK"))
                self.ast.append(
                    ASTNode(
                        "PassiveSentence",
                        line=tok[3],
                        col=tok[4],
                        patient=full_name,
                        agent=agent_name,
                        verb=verb_name,
                        has_at_ref=has_at_ref,
                    )
                )
                if self.peek()[1] == "@":
                    self.verify_association_chain()
                else:
                    self.expect_sentence_separator(agent_tok)
                continue

            # 2b. Sentence-initial implicit application (:: omitted: x from_int(a), b = c, b=(4))
            if (
                s is not None
                and entry[0] in ("instance", "class")
                and self.is_proc_name(self.peek())
            ):
                ...


            # 7. Direct association chain: Peter @ Shirt; or Peter.name @ clothSize;
            if self.peek()[1] == "@":
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(
                        f'"{full_name}" used in association but not declared', tok)
                head_scope = None
                if s is not None:
                    if s.kind == "class":
                        head_scope = s
                    elif isinstance(entry[1], Scope):
                        head_scope = entry[1]
                    elif entry[0] == "instance":
                        _, cls_entry = self.cur_scope.resolve(entry[1])
                        if cls_entry and isinstance(cls_entry[1], Scope):
                            head_scope = cls_entry[1]
                self.verify_association_chain(head_scope=head_scope)
                continue

            # 8. General identifier usage check (also check stdlib `event` scope for event tenses/attributes like `was`)
            if s is None and full_name not in BUILTIN_KEYWORDS:
                _, ev_entry = self.cur_scope.resolve("event")
                if ev_entry and isinstance(ev_entry[1], Scope):
                    s, entry = ev_entry[1].resolve(full_name)
            if s is None and full_name not in BUILTIN_KEYWORDS:
                self.warn(f'"{full_name}" used but not declared', tok)

        # Run implicit lexers on any `text` constants not explicitly passed to `lex.*`
        engine = GrammarEngine(self.file.scope)
        for name, entry in list(self.file.scope.members.items()):
            if (
                isinstance(entry, tuple)
                and entry[0] == "text-const"
                and name not in self.explicitly_lexed_texts
            ):
                lexer_name, parse_node = engine.try_implicit_lexers(entry[1])
                if lexer_name and parse_node:
                    self.info.append(
                        (
                            "implicit-lexer",
                            f"{lexer_name}({name})",
                            "OK",
                        )
                    )
                    self.ast.append(

                        ASTNode(
                            "ImplicitLexerMatch",
                            name=name,
                            lexer=lexer_name,
                            tree=parse_node.to_dict(),
                        )
                    )

    def is_followed_by_at(self):
        save = self.i
        self.skip_balanced("(", ")")
        res = self.peek()[1] == "@"
        self.i = save
        return res

    def is_followed_by_causal(self):
        if self.peek()[1] == "=>":
            return True
        if self.peek()[1] == "(":
            save = self.i
            self.skip_balanced("(", ")")
            res = self.peek()[1] == "=>"
            self.i = save
            return res
        return False

    def verify_typed_association(self, type_name, tok, scope_found, entry):
        """Verify Person(Mike)@[cloth(Shirt), size('L')] or then(event@[...])."""
        if not scope_found or entry[0] not in (
                "class", "proc", "info-value", "field"):
            self.warn(
                f'"{type_name}" is not a declared class/event in association',
                tok)

        self.eat("(")
        args = self.collect_call_args()
        for arg_val, arg_tok in args:
            atype = self.infer_type(arg_val)
            if (
                scope_found
                and entry[0] == "class"
                and not self.is_compatible_type(atype, type_name)
            ):
                self.err(
                    f"{type_name}({arg_val}): expected {type_name}, got {atype}",
                    arg_tok,
                )

        head_scope = None
        if scope_found:
            if isinstance(entry[1], Scope):
                head_scope = entry[1]
            elif entry[0] == "proc" and isinstance(entry[1], tuple):
                head_scope = entry[1][1]
        if head_scope is None:
            head_scope = self._get_event_scope()
        self.verify_association_chain(head_scope=head_scope)


    def verify_association_chain(self, head_scope=None):
        """Verify @ target or @[ target1, target2 ] after an entity."""
        last_tok = self.peek()
        while self.peek()[1] == "@":
            last_tok = self.eat("@")
            if self.peek()[1] == "[":
                self.eat("[")
                while not self.at_end() and self.peek()[1] != "]":
                    if self.peek()[0] == "word":
                        self.verify_assoc_item(head_scope=head_scope)
                    else:
                        self.eat()
                if self.peek()[1] == "]":
                    last_tok = self.eat("]")
            elif self.peek()[0] == "word":
                self.verify_assoc_item(head_scope=head_scope)
        while self.peek()[1] == "." and self.peek(1)[0] == "word":
            self.eat(".")
            m_tok = self.eat()
            m_name = m_tok[1]
            m_s, m_entry = (head_scope.resolve(m_name) if head_scope else (None, None))
            if m_s is None:
                m_s, m_entry = self.cur_scope.resolve(m_name)
            if self.peek()[1] == "(":
                self.verify_call(m_name, m_tok, m_s, m_entry)
                return
            elif m_s is None:
                self.warn(f'"{m_name}" not declared', m_tok)
            last_tok = m_tok
        self.info.append(("assoc", "OK", "OK"))
        self.expect_sentence_separator(last_tok)

    def verify_assoc_item(self, head_scope=None):
        item_tok = self.eat()
        iname = item_tok[1]
        if iname in BUILTIN_KEYWORDS:
            return
        s, entry = (head_scope.resolve(iname) if head_scope else (None, None))
        if not s:
            s, entry = self.cur_scope.resolve(iname)
        if not s:
            ev_scope = self._get_event_scope()
            if ev_scope:
                s, entry = ev_scope.resolve(iname)
        if not s:
            _, obj_entry = self.cur_scope.resolve("object")
            if obj_entry and isinstance(obj_entry[1], Scope):
                s, entry = obj_entry[1].resolve(iname)

        if self.peek()[1] == "(":
            self.eat("(")
            args = self.collect_call_args()
            if not s:
                self.warn(f'"{iname}" in association not declared', item_tok)
            elif entry[0] == "anon-param":
                expected_type = entry[1]
                for arg_val, arg_tok in args:
                    atype = self.infer_type(arg_val)
                    if not self.is_compatible_type(atype, expected_type):
                        self.err(
                            f'assoc "{iname}({arg_val})": type {atype} incompatible with {expected_type}',
                            arg_tok,
                        )
            while self.peek()[1] == "." and self.peek(1)[0] == "word":
                self.eat(".")
                member_tok = self.eat()
                mname = member_tok[1]
                proc_scope = (
                    entry[1][1] if (
                        s and entry[0] == "proc" and isinstance(
                            entry[1],
                            tuple)) else None)
                if proc_scope and mname not in proc_scope.members:
                    self.warn(
                        f'"{mname}" is not a parameter/member of "{iname}"',
                        member_tok)
        else:
            if not s:
                self.warn(
                    f'"{iname}" used in association but not declared',
                    item_tok)

    def collect_call_args(self):
        """Assumes '(' was already eaten. Consumes until matching ')' and returns [(val, tok), ...]."""
        args = []
        depth = 1
        got_arg_for_slot = False
        while not self.at_end() and depth > 0:
            tok = self.peek()
            if tok[1] == "(":
                depth += 1
            elif tok[1] == ")":
                depth -= 1
                if depth == 0:
                    self.eat(")")
                    break
            elif tok[1] == "<" and depth == 1:
                self.skip_balanced("<", ">")
                continue
            elif tok[1] == "[" and depth == 1:
                self.skip_balanced("[", "]")
                continue
            elif tok[1] == "," and depth == 1:
                if not got_arg_for_slot:
                    args.append((None, tok))
                got_arg_for_slot = False
            elif (
                (tok[0] in ("word", "number", "string", "char") or tok[1] == "@")
                and depth == 1
                and not got_arg_for_slot
            ):
                args.append((tok[1], tok))
                got_arg_for_slot = True
            self.eat()
        return args

    def verify_call(self, name, name_tok, s, entry, is_imperative=False, stmt_tok=None, receiver_bound=False):
        if self.peek()[1] == "(":
            self.eat("(")
            actuals = self.collect_call_args()
        else:
            # Parentheses omitted (e.g., `b = c`, `b = 4`, `b::= c`)
            actuals = []
            if not self.at_end() and self.peek()[1] not in (";", ",", ")", "]", "}", "@"):
                arg_tok = self.eat()
                actuals.append((arg_tok[1], arg_tok))

        if not s:
            self.warn(f"{name}: called but not declared", name_tok)
            if self.peek()[1] == "@":
                _, ev_entry = self.cur_scope.resolve("event")
                ev_scope = ev_entry[1] if (ev_entry and isinstance(ev_entry[1], Scope)) else None
                self.verify_association_chain(head_scope=ev_scope)
            else:
                self.expect_sentence_separator(name_tok)
            return

        kind = entry[0]

        if kind == "builtin-lex-proc":
            self.invoke_builtin_lex_proc(name, name_tok, entry[1], stmt_tok=stmt_tok)
            return

        if kind == "lex-proc":
            self.invoke_lex_module_proc(name, name_tok, entry[1], stmt_tok=stmt_tok)
            return

        if kind == "lexical-rule" and entry[1].kind == "lexer":
            self.invoke_direct_lexer(name, name_tok, entry[1])
            return

        if kind in ('class', 'info-value', 'info-group', 'field', 'anon-param'):
            self.info.append((kind, f'{name}({len(actuals)})', 'OK'))
            if self.peek()[1] == '@':
                _, ev_entry = self.cur_scope.resolve("event")
                ev_scope = ev_entry[1] if (ev_entry and isinstance(ev_entry[1], Scope)) else None
                self.verify_association_chain(head_scope=ev_scope)
            else:
                self.expect_sentence_separator(name_tok)
            return

        if kind == "instance":
            _, t_entry = self.cur_scope.resolve(entry[1])
            if t_entry and t_entry[0] == "callable-enum":
                c_kind, c_params, c_members = t_entry[1]
                if c_kind == "lexer":
                    self.info.append(("lexer-enum-call", f"{name}({len(actuals)})", "OK"))
                    self.expect_sentence_separator(name_tok)
                    return
                formals = c_params or []
                if len(formals) == 0 and c_members:
                    _, first_m = self.cur_scope.resolve(c_members[0])
                    if first_m and first_m[0] == "proc":
                        formals = first_m[1][0] if isinstance(first_m[1], tuple) else (first_m[1] or [])
                if is_imperative and any(val is None for val, _ in actuals):
                    self.err(f"#{name}: imperative call cannot omit parameters", name_tok)
                if formals and len(actuals) > len(formals):
                    self.err(f"{name}: {len(actuals)} actuals > {len(formals)} formals", name_tok)
                    return
                if is_imperative and formals and len(actuals) < len(formals):
                    self.err(f"#{name}: imperative call requires all {len(formals)} parameters", name_tok)
                    return
                for idx, (value, tok) in enumerate(actuals):
                    if value is None or idx >= len(formals):
                        continue
                    ftype, _, _ = formals[idx]
                    atype = self.infer_type(value)
                    if not self.is_compatible_type(atype, ftype):
                        self.err(f"{name}: arg {idx + 1} type {atype} vs formal {ftype}", tok)
                args_str = ", ".join(v if v is not None else "" for v, _ in actuals)
                self.info.append(("call", f"{name}({args_str})", "OK"))
                self.ast.append(ASTNode("Call", name=name, line=name_tok[3], col=name_tok[4], args=[v for v, _ in actuals]))
                self.expect_sentence_separator(name_tok)
                return

        if kind != "proc":
            self.warn(f"{name}: called but not a procedure", name_tok)
            return

        formals = entry[1][0] if isinstance(
            entry[1], tuple) else (
            entry[1] or [])
        in_attr_block = (
            entry[1][3]
            if (isinstance(entry[1], tuple) and len(entry[1]) > 3)
            else False
        )
        if (
            in_attr_block
            and receiver_bound
            and formals
            and isinstance(receiver_bound, str)
            and self.is_compatible_type(receiver_bound, formals[0][0])
        ):
            formals = formals[1:]

        if is_imperative and any(val is None for val, _ in actuals):
            self.err(
                f"#{name}: imperative call cannot omit parameters",
                name_tok)

        if len(actuals) > len(formals):
            self.err(
                f"{name}: {len(actuals)} actuals > {len(formals)} formals",
                name_tok)
            return
        if is_imperative and len(actuals) < len(formals):
            self.err(
                f"#{name}: imperative call requires all {len(formals)} parameters",
                name_tok,
            )
            return

        for idx, (value, tok) in enumerate(actuals):
            if value is None:
                continue
            ftype, _, _ = formals[idx]
            atype = self.infer_type(value)
            if not self.is_compatible_type(atype, ftype):
                self.err(
                    f"{name}: arg {idx + 1} type {atype} vs formal {ftype}",
                    tok)

        args_str = ", ".join(v if v is not None else "" for v, _ in actuals)
        display_call = self._source_span(stmt_tok or name_tok) or f"{name}({args_str})"
        self.info.append(("call", display_call, "OK"))

        self.ast.append(
            ASTNode(
                "Call",
                name=name,
                line=name_tok[3],
                col=name_tok[4],
                args=[v for v, _ in actuals],
            )
        )
        if self.peek()[1] == "@":
            self.verify_association_chain(head_scope=self._get_event_scope())
        else:
            self.expect_sentence_separator(name_tok)


    def verify_block(self, cls_scope):
        """Assumes '.{' was already eaten. Validates field assignments inside Peter.{ ... }."""
        depth = 1
        while not self.at_end() and depth > 0:
            tok = self.peek()
            if tok[1] == "{":
                depth += 1
            elif tok[1] == "}":
                depth -= 1
                if depth == 0:
                    self.eat("}")
                    break
            elif tok[0] == "word" and depth == 1:
                mname = tok[1]
                if self.peek(1)[1] in ("=", ":=") and self.peek(2)[0] in (
                    "word",
                    "number",
                    "string",
                    "char",
                ):
                    s, kind = cls_scope.resolve(mname)
                    val = self.peek(2)[1]
                    if s and kind[0] == "field":
                        ftype = kind[1]
                        atype = self.infer_type(val)
                        if not self.is_compatible_type(atype, ftype):
                            self.err(
                                f"{mname}: value type {atype} vs field type {ftype}", tok, )
                        else:
                            self.info.append(
                                ("app-set", f"{mname} = {val}", "OK"))
                    else:
                        self.warn(
                            f"{mname}: not a member of {cls_scope.name}", tok)
                    self.i += 3
                    continue
            self.eat()

    def skip_balanced_inner(self, open_tok, close_tok):
        depth = 1
        while not self.at_end() and depth > 0:
            v = self.peek()[1]
            if v == open_tok:
                depth += 1
            elif v == close_tok:
                depth -= 1
            self.eat()

    def verify_declaration_causal_returns(self):
        """Inspect a declaration at self.i for any `=> <expr>` causal return signatures and verify them."""
        save_i = self.i
        kw = self.eat()[1]
        if kw in ("app", "extern") and self.peek()[1] in ("proc", "func", "event", "rule"):
            kw = self.eat()[1]

        # If this is a class/struct/union with a body `{ ... }`, enter its scope and check member procs
        if kw in ("class", "struct", "union"):
            cname = None
            if self.peek()[1] == "<<":
                cname = self.read_commented_name()
            elif self.peek()[0] == "word":
                cname = self.eat()[1]
            _, cls_entry = self.cur_scope.resolve(cname) if cname else (None, None)
            cls_scope = cls_entry[1] if (cls_entry and isinstance(cls_entry[1], Scope)) else self.cur_scope
            if self.peek()[1] == "<":
                self.skip_balanced("<", ">")
            if self.peek()[1] == ":":
                self.eat(":")
                if self.peek()[0] == "word":
                    self.eat()
            if self.peek()[1] == "[":
                self.skip_balanced("[", "]")
            if self.peek()[1] == "{":
                self.eat("{")
                prev_scope = self.cur_scope
                self.cur_scope = cls_scope
                while not self.at_end() and self.peek()[1] != "}":
                    sub_w = self.peek()[1]
                    if sub_w in ("app", "extern", "proc", "func", "event", "rule"):
                        self.verify_declaration_causal_returns()
                        self.skip_declaration()
                    else:
                        self.eat()
                self.cur_scope = prev_scope
            self.i = save_i
            return

        if kw in ("proc", "func", "event", "rule", "cfunc"):
            if self.peek()[1] == "<":
                self.skip_balanced("<", ">")
            pname = self.read_proc_name() if self.is_proc_name(self.peek()) else None
            target_scope = self.cur_scope
            if pname and self.peek()[1] == "::":
                self.eat("::")
                _, owner_entry = self.cur_scope.resolve(pname)
                if owner_entry and isinstance(owner_entry[1], Scope):
                    target_scope = owner_entry[1]
                qname = self.read_proc_name()
                if qname:
                    pname = qname
            if self.peek()[1] == "<":
                self.skip_balanced("<", ">")
            if self.peek()[1] == "(":
                self.skip_balanced("(", ")")
            if self.peek()[1] == "/" and self.peek(1)[1] == "priority":
                self.eat("/")
                self.eat("priority")
                if self.peek()[1] == "(":
                    self.skip_balanced("(", ")")
            if self.peek()[1] == "=>":
                arrow_tok = self.eat("=>")
                expr_tokens = []
                while not self.at_end() and self.peek()[1] != ";":
                    if self.peek()[1] == "{" and (not expr_tokens or expr_tokens[-1][1] != "@"):
                        break
                    if self.peek()[1] == "{":
                        while not self.at_end() and self.peek()[1] != "}":
                            expr_tokens.append(self.eat())
                        if not self.at_end() and self.peek()[1] == "}":
                            expr_tokens.append(self.eat())
                        continue
                    expr_tokens.append(self.eat())
                self.verify_causal_return_expr(pname or "<proc>", arrow_tok, expr_tokens, target_scope)


        self.i = save_i

    def verify_causal_return_expr(self, proc_name, arrow_tok, expr_tokens, scope):
        """Verify tokens after `=>` in a procedure signature (e.g. `=> new *@{tp};` or `=> effect();`)."""
        if not expr_tokens:
            self.err(f'"{proc_name}": empty causal return expression after "=>"', arrow_tok)
            return

        prev_scope = self.cur_scope
        self.cur_scope = scope
        try:
            idx = 0
            while idx < len(expr_tokens):
                tok = expr_tokens[idx]
                val = tok[1]

                # `new` constructor/allocator expression (e.g., `new *@{tp}`)
                if val == "new":
                    if idx + 1 >= len(expr_tokens):
                        self.err(f'"{proc_name}": "new" in causal return missing target type/operator', tok)
                        return
                    nxt = expr_tokens[idx + 1]
                    if nxt[1] in OPERATOR_PROC_NAMES:
                        s, entry = scope.resolve(nxt[1])
                        if not s:
                            self.warn(f'"{proc_name}": operator "{nxt[1]}" in causal return not declared in scope', nxt)
                        idx += 2
                        continue
                    elif nxt[0] == "word":
                        s, _ = scope.resolve(nxt[1])
                        if not s and nxt[1] not in BUILTIN_KEYWORDS:
                            self.warn(f'"{proc_name}": type "{nxt[1]}" after "new" in causal return not declared', nxt)
                        idx += 2
                        continue

                # Association qualifier `@` followed by `{tp}` or `target`
                if val == "@":
                    if idx + 1 >= len(expr_tokens):
                        self.err(f'"{proc_name}": dangling "@" in causal return expression', tok)
                        return
                    nxt = expr_tokens[idx + 1]
                    if nxt[1] == "{":
                        idx += 2
                        if idx >= len(expr_tokens) or expr_tokens[idx][1] == "}":
                            self.err(f'"{proc_name}": empty "@{{...}}" association in causal return', nxt)
                            return
                        while idx < len(expr_tokens) and expr_tokens[idx][1] != "}":
                            inner_tok = expr_tokens[idx]
                            if inner_tok[0] == "word" and inner_tok[1] not in BUILTIN_KEYWORDS:
                                s, _ = scope.resolve(inner_tok[1])
                                if not s:
                                    self.warn(f'"{proc_name}": "{inner_tok[1]}" in causal association "@{{...}}" not declared', inner_tok)
                            idx += 1
                        if idx >= len(expr_tokens) or expr_tokens[idx][1] != "}":
                            self.err(f'"{proc_name}": unclosed "@{{" in causal return expression', nxt)
                            return
                        idx += 1
                        continue
                    elif nxt[0] == "word" and nxt[1] not in BUILTIN_KEYWORDS:
                        s, _ = scope.resolve(nxt[1])
                        if not s:
                            self.warn(f'"{proc_name}": "{nxt[1]}" after "@" in causal return not declared', nxt)
                        idx += 2
                        continue

                # General identifier / event / procedure reference in causal return
                if tok[0] == "word" and val not in BUILTIN_KEYWORDS:
                    s, _ = scope.resolve(val)
                    if not s:
                        self.warn(f'"{proc_name}": causal return target "{val}" not declared', tok)

                idx += 1

            summary = "".join(t[1] for t in expr_tokens)
            self.info.append(("causal-return", f"{proc_name} => {summary}", "OK"))
        finally:
            self.cur_scope = prev_scope

    def skip_declaration(self):

        kw = self.eat()[1]
        if kw in ('app', 'extern') and self.peek()[1] in ('proc', 'func', 'event', 'rule'):
            kw = self.eat()[1]
        if kw == 'array':
            self.skip_to((';',))
            if self.peek()[1] == ';':
                self.eat(';')
            return
        if kw == 'lexer' and self.peek()[1] == 'implicit':
            self.eat('implicit')
        if self.peek()[1] == '<' and self.peek(1)[1] != '(':
            self.skip_balanced('<', '>')
        if self.peek()[1] == '<<':
            self.skip_balanced('<<', '>>')
        if kw == 'info' and self.peek()[1] == '{':
            self.skip_balanced('{', '}')
        elif kw in ('proc', 'func', 'event', 'rule', 'cfunc') and self.is_proc_name(self.peek()):
            self.read_proc_name()
            if self.peek()[1] == '::':
                self.eat('::')
                if self.is_proc_name(self.peek()):
                    self.read_proc_name()
        elif self.peek()[0] == 'word':
            self.eat()
            if self.peek()[1] == '::':
                self.eat('::')
                if self.peek()[0] == 'word':
                    self.eat()
        if self.peek()[1] == '<':
            self.skip_balanced('<', '>')
        if self.peek()[1] == ':':
            self.eat(':')
            if self.peek()[0] == 'word':
                self.eat()
                if self.peek()[1] == '<':
                    self.skip_balanced('<', '>')
                while self.peek()[1] == '.':
                    self.eat('.')
                    if self.peek()[0] == 'word':
                        self.eat()
        elif self.peek()[0] == "word" and kw == "class":
            self.eat()
            while self.peek()[1] == ".":
                self.eat(".")
                if self.peek()[0] == "word":
                    self.eat()
        if self.peek()[1] == "(":
            self.skip_balanced("(", ")")
        if self.peek()[1] == "/" and self.peek(1)[1] == "priority":
            self.eat("/")
            self.eat("priority")
            if self.peek()[1] == "(":
                self.skip_balanced("(", ")")
        if self.peek()[1] == "=>":
            self.skip_to((";", "{"))
        if self.peek()[1] == ":=":
            self.skip_to((";",))
            if self.peek()[1] == ";":
                self.eat(";")
            return
        if self.peek()[1] == "[":
            self.skip_balanced("[", "]")
        if self.peek()[1] == "{":
            self.skip_balanced("{", "}")
        if self.peek()[1] == "[":
            self.skip_balanced("[", "]")
        if self.peek()[1] == "::" and self.peek(1)[1] == "{":
            self.eat("::")
            self.skip_balanced("{", "}")
        if self.peek()[1] == ";":
            self.eat(";")

    def read_commented_name(self):
        """Consume <<name>> and return the identifier/operator inside without evaluating it directly."""
        if self.peek()[1] != '<<':
            return None
        self.eat('<<')
        inner = []
        while not self.at_end() and self.peek()[1] != '>>':
            inner.append(self.eat()[1])
        if self.peek()[1] == '>>':
            self.eat('>>')
        return inner[-1] if inner else None

    def infer_type(self, value):
        if value is None:
            return None
        s, kind = self.cur_scope.resolve(value)
        if s and kind[0] in ("instance", "anon-param"):
            return kind[1]
        if value.replace(".", "", 1).isdigit():
            return "float" if "." in value else "int"
        if value.startswith(('"', "“")):
            return "string"
        if value.startswith(("'", "‘")):
            return "char"
        return None

    def err(self, msg, tok=None):
        tok = tok or self.peek()
        self.errors.append((tok[3], tok[4], msg))

    def warn(self, msg, tok=None):
        tok = tok or self.peek()
        self.warnings.append((tok[3], tok[4], msg))
