from scopes import Scope
from types_ import compatible, FUNDAMENTAL
from grammar import GrammarParser
from module_constants import OPERATOR_PROC_NAMES, BUILTIN_KEYWORDS, BUILTIN_T_LEXERS, ASTNode
from verifier import VerifierMixin

MAX_ITER = 100000


class ModuleParser(VerifierMixin):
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
        self.pending_usings = []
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
                    if isinstance(entry, tuple) and entry[0] == "lexical-rule" and entry[1].kind == "lexer":
                        lex_scope.members[name] = ("lex-proc", entry[1])
            s = s.parent

    # ---------- Helpers ----------
    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if 0 <= j < len(self.t) else (None, None, None, None, None)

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

    def read_dot_path(self):
        """Consume a.b.c (including hyphenated names like indie-language) and return list of segment names."""
        head = self.eat()[1]
        while self.peek()[1] == "-" and self.peek(1)[0] == "word":
            self.eat("-")
            head += "-" + self.eat()[1]
        parts = [head]
        while self.peek()[1] == "." and self.peek(1)[0] == "word":
            self.eat(".")
            seg = self.eat()[1]
            while self.peek()[1] == "-" and self.peek(1)[0] == "word":
                self.eat("-")
                seg += "-" + self.eat()[1]
            parts.append(seg)
        return parts

    def is_word_like(self, tok):
        return tok[0] in ("word", "opword")

    def is_proc_name(self, tok):
        if tok[0] in ("word", "opword") or tok[1] in OPERATOR_PROC_NAMES:
            return True
        return tok[1] == "[" and self.peek(1)[1] == "]"

    def read_proc_name(self):
        if self.peek()[1] == "[" and self.peek(1)[1] == "]":
            self.eat("[")
            self.eat("]")
            return "[]"
        if self.is_proc_name(self.peek()):
            return self.eat()[1]
        return None

    def read_commented_name(self):
        if self.peek()[1] != "<<":
            return None
        self.eat("<<")
        inner = []
        while not self.at_end() and self.peek()[1] != ">>":
            inner.append(self.eat()[1])
        if self.peek()[1] == ">>":
            self.eat(">>")
        return inner[-1] if inner else None

    def is_type_name(self, name, scope):
        if name in FUNDAMENTAL or name in ("Object", "Place", "Time", "Ptime", "Ctime", "character"):
            return True
        _, entry = scope.resolve(name)
        return entry is not None and entry[0] in (
            "class", "struct", "union", "enum", "callable-enum", "event", "lexical-rule",
        )

    def has_postfix_op(self, type_name, op, scope):
        _, entry = scope.resolve(type_name)
        if entry and isinstance(entry[1], Scope):
            _, op_entry = entry[1].resolve(op)
            return op_entry is not None and op_entry[0] in ("proc", "lexical-rule")
        return False

    def _get_event_scope(self):
        _, ev_entry = self.cur_scope.resolve("event")
        if not ev_entry:
            return None
        if ev_entry[0] == "proc" and isinstance(ev_entry[1], tuple):
            return ev_entry[1][1]
        return ev_entry[1] if isinstance(ev_entry[1], Scope) else None

    def is_compatible_type(self, actual, formal):
        if compatible(actual, formal):
            return True
        if not actual or not formal:
            return False
        _, actual_entry = self.cur_scope.resolve(actual)
        _, formal_entry = self.cur_scope.resolve(formal)
        if not (actual_entry and formal_entry and isinstance(actual_entry[1], Scope)):
            return False
        # Walk the inheritance chain of the actual type
        seen = set()
        def inherits(scope, depth=0):
            if scope is None or depth > 20 or id(scope) in seen:
                return False
            seen.add(id(scope))
            if scope is formal_entry[1]:
                return True
            for base in getattr(scope, "visible_scopes", []):
                if isinstance(base, Scope) and inherits(base, depth + 1):
                    return True
            return False
        return inherits(actual_entry[1])

    def infer_type(self, value):
        if value is None:
            return None
        if "." in value and not value.replace(".", "", 1).isdigit() and not value.startswith(('"', "'", "“", "‘")):
            parts = value.split(".")
            hs, hentry = self.cur_scope.resolve(parts[0])
            if hs and hentry and hentry[0] in ("instance", "field", "anon-param"):
                _, cls_entry = self.cur_scope.resolve(hentry[1])
                if cls_entry and isinstance(cls_entry[1], Scope):
                    cur_cls = cls_entry[1]
                    leaf_type = None
                    for p in parts[1:]:
                        fs, fentry = cur_cls.resolve(p)
                        if not fs:
                            return None
                        leaf_type = fentry[1] if fentry[0] in ("instance", "field") else None
                        if leaf_type:
                            _, sub_cls = self.cur_scope.resolve(leaf_type)
                            if sub_cls and isinstance(sub_cls[1], Scope):
                                cur_cls = sub_cls[1]
                    if leaf_type:
                        return leaf_type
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

            # Reject bare name[ ... ] (must be name@[ ... ] for use) in Language T mode
            if tok[0] == "word" and self.peek(1)[1] == "[" and getattr(self.file, "reader", None) != "Cpp_processor":
                self.err(f'{kw}[ ... ] is declaration syntax; use {kw}@[ ... ] for associations', tok)
                self.skip_to((";",))
                if self.peek()[1] == ";":
                    self.eat(";")
                continue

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
                            self.info.append(("reader", v[1], "known communicator"))
                        else:
                            self.warn(f"_reader := {v[1]}: unknown communicator", v)
                if self.peek()[1] == ";":
                    self.eat(";")

            elif kw == "using":
                self.parse_using(scope)

            elif self.grammar.can_handle(kw):
                if kw == "lexer" and (self.peek(1)[1] in ("*", "**") or self.peek(1)[0] == "opword"):
                    self.parse_operator_lexer(scope)
                else:
                    self.grammar.parse(scope)
                    if self.peek()[1] == "{":
                        self.skip_balanced("{", "}")
                        if self.peek()[1] == ";":
                            self.eat(";")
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
            elif kw in ("app", "extern") and self.peek(1)[1] in ("proc", "func", "event", "rule"):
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
                    elem_type = self.eat()[1] if self.peek()[0] == "word" else "array"
                    scope.members[arr_name] = ("instance", elem_type)
                self.skip_to((";",))
                if self.peek()[1] == ";":
                    self.eat(";")
            elif self.peek(0)[0] == "word" and self.peek(1)[1] == "::" and self.peek(2)[1] == "{":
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
                        raw_body = self._extract_embedded_text(self.eat()[1])
                    scope.members[name] = ("text-const", raw_body)
                if self.peek()[1] == ";":
                    self.eat(";")
            else:
                # Imperative statements (#...) are not declarations
                if self.peek()[1] == "#":
                    self.i += 1
                    continue
                if self.peek(0)[0] == "word":
                    tname = self.peek()[1]
                    offset = 1
                    if self.peek(offset)[1] in ("&", "*", "**") and self.peek(offset + 1)[0] == "word":
                        offset += 1
                    if self.peek(offset)[0] == "word" and self.is_type_name(tname, scope):
                        self.eat()
                        if self.peek()[1] in ("&", "*", "**"):
                            self.eat()
                        iname = self.eat()[1]
                        scope.members[iname] = ("instance", tname)
                        while self.peek()[1] == ",":
                            self.eat(",")
                            if self.peek()[1] == "&" or (
                                self.peek()[1] in ("*", "**") and self.has_postfix_op(tname, self.peek()[1], scope)
                            ):
                                self.eat()
                            if self.peek()[0] == "word":
                                scope.members[self.eat()[1]] = ("instance", tname)
                        if self.peek()[1] == ":=":
                            self.eat(":=")
                            if self.is_proc_name(self.peek()):
                                target_tok = self.peek()
                                target_name = self.read_proc_name()
                                _, t_entry = scope.resolve(tname)
                                if t_entry and t_entry[0] == "callable-enum" and target_name not in t_entry[1][2]:
                                    self.err(f'"{iname}": "{target_name}" is not a member of enum "{tname}"', target_tok)
                        if self.peek()[1] == "{":
                            self.skip_balanced("{", "}")
                        if self.peek()[1] == "[":
                            self.parse_attribute_block(scope)
                        if self.peek()[1] == ";":
                            self.eat(";")
                        continue

                if kw in ("if", "else", "while", "for", "do", "switch"):
                    self.eat()
                    if self.peek()[1] == "(":
                        self.skip_balanced("(", ")")
                    if self.peek()[1] == "{":
                        self.skip_balanced("{", "}")
                else:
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
                kw == "event" and self.peek(1)[1] != "&" and self.peek(2)[1] in ("(", "{", "[", "=>", ":")
            ):
                self.parse_proc(kw, owner_scope, in_attr_block=True)
                continue
            if self.peek(0)[0] == "word":
                tname = self.peek()[1]
                if tname not in BUILTIN_KEYWORDS or self.is_type_name(tname, owner_scope):
                    if self.peek(1)[1] in ("&", "*") and self.peek(2)[0] in ("word", "opword"):
                        self.eat()
                        self.eat()
                        owner_scope.members[self.eat()[1]] = ("field", tname)
                        if self.peek()[1] == ";":
                            self.eat(";")
                        continue
                    if self.peek(1)[0] in ("word", "opword") and self.peek(1)[1] not in ("&", "*"):
                        self.eat()
                        owner_scope.members[self.eat()[1]] = ("field", tname)
                        if self.peek()[1] == ";":
                            self.eat(";")
                        continue
            self.i += 1
        if self.peek()[1] == "]":
            self.eat("]")

    def register_info_globally(self, src_scope):
        for k, v in src_scope.members.items():
            if isinstance(v, tuple) and (v[0] == "info-value" or src_scope.name == "event"):
                self.file.scope.members.setdefault(k, v)

    def parse_namespace(self, parent_scope):
        self.eat("namespace")
        ns_name = self.eat()[1] if self.peek()[0] == "word" else "<anon_ns>"
        ns_scope = Scope(ns_name, "namespace", parent_scope)
        parent_scope.members[ns_name] = ("namespace", ns_scope)
        # Make namespace members visible to the parent scope
        if ns_scope not in parent_scope.visible_scopes:
            parent_scope.visible_scopes.append(ns_scope)
        if self.peek()[1] == "{":
            self.eat("{")
            self.parse_decls(ns_scope, stop_tok="}")
            if self.peek()[1] == "}":
                self.eat("}")
        if self.peek()[1] == ";":
            self.eat(";")

    def parse_using(self, parent_scope):
        self.eat("using")
        if self.peek()[0] != "word":
            self.err('expected file or namespace path after "using"')
            self.skip_to((";",))
            if self.peek()[1] == ";":
                self.eat(";")
            return
        tok = self.peek()
        path = self.read_dot_path()
        s, entry = parent_scope.resolve_path(path)
        if s and entry[0] in ("file", "namespace", "communicator") and isinstance(entry[1], Scope):
            if entry[1] not in parent_scope.visible_scopes:
                parent_scope.visible_scopes.append(entry[1])
            self._sync_lex_module(parent_scope)
            self.info.append(("using", f"{'.'.join(path)} ({entry[0]})", "OK"))
        else:
            self.pending_usings.append((parent_scope, path, tok))
        if self.peek()[1] == ";":
            self.eat(";")

    def parse_operator_lexer(self, parent_scope):
        self.eat("lexer")
        op_name = self.eat()[1]
        if self.peek()[1] == "(":
            self.skip_balanced("(", ")")
        if self.peek()[1] == "{":
            self.skip_balanced("{", "}")
        if self.peek()[1] == ";":
            self.eat(";")

        class _OpLexerRule:
            def __init__(self, name):
                self.name = name
                self.kind = "lexer"
                self.implicit = False
                self.params = []
                self.items = []

        parent_scope.members[op_name] = ("lexical-rule", _OpLexerRule(op_name))

    def parse_class_like(self, kw, parent_scope):
        self.eat(kw)
        cname = self.read_commented_name() if self.peek()[1] == "<<" else (self.eat()[1] if self.peek()[0] == "word" else None)
        if not cname:
            return
        existing = parent_scope.members.get(cname)
        cls_scope = existing[1] if (existing and existing[0] == "class" and isinstance(existing[1], Scope)) else Scope(cname, "class", parent_scope)
        parent_scope.members[cname] = ("class", cls_scope)

        if self.peek()[1] == "<":
            self.parse_template_params(cls_scope)
        if self.peek()[1] == ":":
            self.eat(":")
            if self.peek()[0] == "word":
                _, base_entry = parent_scope.resolve(self.eat()[1])
                if base_entry and isinstance(base_entry[1], Scope):
                    cls_scope.visible_scopes.append(base_entry[1])
        elif self.peek()[0] == "word":
            _, target_entry = parent_scope.resolve(self.eat()[1])
            if target_entry and isinstance(target_entry[1], Scope):
                cls_scope.visible_scopes.append(target_entry[1])
            while self.peek()[1] == ".":
                self.eat(".")
                if self.peek()[0] == "word":
                    self.eat()

        # Reject @[...] in class declaration header
        if self.peek()[1] == "@":
            self.err('@ not allowed in class declaration header (use [ ... ] for restrictions)', self.peek())
            self.skip_to((";",))
            if self.peek()[1] == ";":
                self.eat(";")
            return

        if self.peek()[1] == "{":
            self.eat("{")
            while not self.at_end() and self.peek()[1] != "}":
                sub_kw = self.peek()[1]
                if sub_kw in ("public", "private", "protected") and self.peek(1)[1] == ":":
                    self.i += 2
                elif sub_kw in ("class", "struct", "union"):
                    self.parse_class_like(sub_kw, cls_scope)
                elif sub_kw == "enum":
                    self.parse_enum(cls_scope)
                elif self.grammar.can_handle(sub_kw):
                    self.grammar.parse(cls_scope)
                    if sub_kw == "lexer":
                        self._sync_lex_module(cls_scope)
                elif sub_kw in ("app", "extern") and self.peek(1)[1] in ("proc", "func", "event"):
                    self.eat()
                    self.parse_proc(self.peek()[1], cls_scope)
                elif sub_kw in ("proc", "func", "event"):
                    self.parse_proc(sub_kw, cls_scope)
                elif sub_kw == "array":
                    self.eat("array")
                    if self.peek()[0] == "word":
                        cls_scope.members[self.eat()[1]] = ("field", "array")
                    self.skip_to((";",))
                    if self.peek()[1] == ";":
                        self.eat(";")
                elif self.peek(0)[0] == "word":
                    tname = self.peek()[1]
                    has_mod = self.peek(1)[1] == "&" or (self.peek(1)[1] == "*" and self.has_postfix_op(tname, "*", cls_scope))
                    if self.peek(2 if has_mod else 1)[0] == "word":
                        self.eat()
                        if has_mod:
                            self.eat()
                        cls_scope.members[self.eat()[1]] = ("field", tname)
                        while self.peek()[1] == ",":
                            self.eat(",")
                            if self.peek()[1] == "&" or (self.peek()[1] == "*" and self.has_postfix_op(tname, "*", cls_scope)):
                                self.eat()
                            if self.peek()[0] == "word":
                                cls_scope.members[self.eat()[1]] = ("field", tname)
                        if self.peek()[1] == ";":
                            self.eat(";")
                    else:
                        self.i += 1
                else:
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
        callable_kind, callable_params = None, None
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
                self.i -= 1
                self.skip_balanced("(", ")")
        vals = []
        if self.peek()[1] == "{":
            self.eat("{")
            while not self.at_end() and self.peek()[1] != "}":
                tok = self.peek()
                if tok[1] not in (",", ";") and (tok[0] in ("word", "opword", "number") or tok[1] in OPERATOR_PROC_NAMES):
                    m = tok[1]
                    vals.append(m)
                    if callable_kind:
                        s, existing = parent_scope.resolve(m)
                        if not s:
                            self.err(f'enum "{ename}": "{m}" is not declared', tok)
                    else:
                        parent_scope.members[m] = ("enum-val", ename)
                self.i += 1
            if self.peek()[1] == "}":
                self.eat("}")
        if self.peek()[1] == ";":
            self.eat(";")
        parent_scope.members[ename] = ("callable-enum", (callable_kind, callable_params, vals)) if callable_kind else ("enum", vals)

    def parse_info(self, parent_scope):
        self.eat("info")
        info_name = self.read_commented_name()
        vals = []
        if self.peek()[1] == "{":
            self.eat("{")
            while not self.at_end() and self.peek()[1] != "}":
                tok = self.peek()
                if tok[0] in ("word", "opword") or tok[1] in OPERATOR_PROC_NAMES:
                    vals.append(tok[1])
                self.i += 1
            if self.peek()[1] == "}":
                self.eat("}")
        elif self.peek()[0] == "word":
            _, entry = parent_scope.resolve(self.eat()[1])
            if entry and entry[0] == "enum":
                vals = entry[1]
        if self.peek()[1] == "<":
            self.skip_balanced("<", ">")
        params = self.parse_params()
        if self.peek()[1] == "/" and self.peek(1)[1] == "priority":
            self.eat("/")
            self.eat("priority")
            if self.peek()[1] == "(":
                self.skip_balanced("(", ")")
        if parent_scope.kind == "class":
            params = [(parent_scope.name, "this", "in")] + params
        if info_name:
            parent_scope.members[info_name] = ("info-group", (vals, params))
        for v in vals:
            parent_scope.members[v] = ("info-value", (vals, params))
        if parent_scope.kind == "class":
            self.register_info_globally(parent_scope)
        if self.peek()[1] == "{":
            self.skip_balanced("{", "}")
        elif self.peek()[1] == ";":
            self.eat(";")
    def parse_proc(self, kw, parent_scope, in_attr_block=False):
        self.eat(kw)
        if self.peek()[1] == "<" and self.peek(1)[1] != "(":
            self.skip_balanced("<", ">")
        if self.peek()[1] == "(":
            params = self.parse_params()
            self.unnamed_procs.append(params)
            for ftype, pname, _ in params:
                if pname:
                    parent_scope.members[pname] = ("anon-param", ftype)
            if self.peek()[1] == "[":
                self.parse_attribute_block(parent_scope)
            if self.peek()[1] == "{":
                self.skip_balanced("{", "}")
            elif self.peek()[1] == ";":
                self.eat(";")
            return
        if self.peek()[0] == "word" and self.peek(1)[1] == "[":
            ev_name = self.eat()[1]
            _, existing_ev = parent_scope.resolve(ev_name)
            ev_scope = existing_ev[1] if (existing_ev and isinstance(existing_ev[1], Scope)) else Scope(ev_name, "class", parent_scope)
            parent_scope.members[ev_name] = ("class", ev_scope)
            self.parse_attribute_block(ev_scope)
            if self.peek()[1] == ";":
                self.eat(";")
            return
        if self.peek()[1] == "<<":
            cname = self.read_commented_name()
            params = self.parse_params()
            self.unnamed_procs.append(params)
            pscope = Scope(cname or "<anon_proc>", "proc", parent_scope)
            for ftype, pname, _ in params:
                if pname:
                    parent_scope.members[pname] = ("anon-param", ftype)
                    pscope.members[pname] = ("field", ftype)
            if cname:
                parent_scope.members[cname] = ("proc", (params, pscope))
            if self.peek()[1] == "{":
                self.skip_balanced("{", "}")
            elif self.peek()[1] == ";":
                self.eat(";")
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
        proc_scope = existing_ev[1] if (existing_ev and isinstance(existing_ev[1], Scope)) else Scope(pname, "proc", target_scope)
        if self.peek()[1] == "<":
            self.parse_template_params(proc_scope)
        params = self.parse_params()
        for ftype, param_name, _ in params:
            if param_name:
                proc_scope.members[param_name] = ("field", ftype)
        if self.peek()[1] == "/" and self.peek(1)[1] == "priority":
            self.eat("/")
            self.eat("priority")
            if self.peek()[1] == "(":
                self.skip_balanced("(", ")")
        causal_tokens = []
        if self.peek()[1] == "=>":
            self.eat("=>")
            while not self.at_end() and self.peek()[1] not in (";", "{"):
                causal_tokens.append(self.eat())

        prev_member = target_scope.members.get(pname)
        entry_kind = "class" if kw == "event" else "proc"
        payload = proc_scope if kw == "event" else (params, proc_scope, causal_tokens, in_attr_block)
        target_scope.members[pname] = (entry_kind, payload)
        if target_scope.kind == "class":
            self.file.scope.members.setdefault(pname, ("proc", (params, proc_scope, causal_tokens, in_attr_block)))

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
                        target_scope.members[pname] = ("proc", (aliased_params, proc_scope, causal_tokens, in_attr_block))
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
        leading_empty = self.peek()[1] == ","
        if leading_empty:
            self.eat(",")
        while not self.at_end() and self.peek()[1] != ")":
            is_out = False
            if self.peek()[1] in ("out", "local"):
                is_out = True
                self.eat()
            tname = self.eat()[1] if self.peek()[0] == "word" else None
            if tname and (
                self.peek()[1] == "&"
                or (self.peek()[1] in ("*", "**") and self.has_postfix_op(tname, self.peek()[1], self.cur_scope))
            ):
                self.eat()
            pname = self.eat()[1] if (self.peek()[0] == "word" and self.peek()[1] not in (",", ")")) else None
            if tname in ("sentence", "lexphrase", "lexunion") and self.peek()[0] == "word" and self.peek()[1] not in (",", ")"):
                tname = pname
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
            params[0] = (params[0][0], params[0][1], "postfix")
        return params

    def parse_template_params(self, target_scope):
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
