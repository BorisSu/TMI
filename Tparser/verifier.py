from scopes import Scope
from grammar import GrammarEngine, LEXICAL_KEYWORDS
from lexer import lex as tokenize_t, normalize_lexical_stream
from module_constants import OPERATOR_PROC_NAMES, BUILTIN_KEYWORDS, ASTNode


class VerifierMixin:
    """Pass 2: Semantic verification, reference resolution, associations, and lexer execution."""

    def expect_sentence_separator(self, context_tok):
        if self.at_end():
            return
        nxt = self.peek()[1]
        valid_next = {
            ",", ";", "(", ")", "[", "]", "{", "}", "=>", "+", "-", "*", "/", "==", "!=",
            "<", ">", "<=", ">=", "&&", "||", "=", ":=", "=:", ".", "::", "@", "@@", "..",
        }
        if nxt not in valid_next and self.peek()[0] != "opword":
            # C++ array indexing (name[...]) and unary minus are valid
            if self.peek(1)[1] == "[" or nxt == "-":
                return
            self.err(f'missing "," or ";" before "{nxt}" in sentence (expected "action, association, ...")', self.peek())

    def invoke_direct_lexer(self, name, name_tok, lexer_rule):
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
        start_tok = last_tok = self.peek()
        while not self.at_end() and self.peek()[1] != ";":
            last_tok = self.eat()
        raw_slice = self._source_span(start_tok, last_tok) or last_tok[1]
        norm_slice, _ = normalize_lexical_stream(raw_slice)
        if not self.at_end() and self.peek()[1] == ";":
            self.eat(";")
        ok, res = GrammarEngine(self.cur_scope).parse_with_lexer(lexer_rule, norm_slice, require_full_match=True)
        if ok:
            self.info.append(("lexer-exec", f"{name} {norm_slice}", "OK"))
            self.ast.append(ASTNode("LexerExec", name=name, line=name_tok[3], col=name_tok[4], input=norm_slice, tree=res.to_dict()))
        else:
            self.err(f"{res} (input: {norm_slice!r})", start_tok)

    def _consume_lex_call_input(self, full_name, name_tok):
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
        start_tok = last_tok = self.peek()
        depth = 1
        while not self.at_end():
            t = self.peek()[1]
            if t == "(":
                depth += 1
            elif t == ")":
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
        raw_input, start_tok = self._consume_lex_call_input(full_name, name_tok)
        if raw_input is None:
            return
        norm_input, _ = normalize_lexical_stream(raw_input)
        ok, res = GrammarEngine(self.cur_scope).parse_with_lexer(lexer_rule, norm_input, require_full_match=True)
        if ok:
            display = self._source_span(stmt_tok or name_tok) or f"{full_name}({norm_input})"
            self.info.append(("call", display, "OK"))
            self.ast.append(ASTNode("Call", name=full_name, line=name_tok[3], col=name_tok[4], input=norm_input, tree=res.to_dict()))
        else:
            self.err(f"{res} (input: {norm_input!r})", start_tok)
        self.expect_sentence_separator(name_tok)

    def invoke_builtin_lex_proc(self, full_name, name_tok, syntax_kw, stmt_tok=None):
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
            self.err(f"{full_name}: empty lexical input", start_tok)
            self.expect_sentence_separator(name_tok)
            return
        if inner_tokens[0][1] != syntax_kw:
            self.err(f'{full_name}: expected "{syntax_kw}" structure, got {inner_tokens[0][1]!r}', start_tok)
            self.expect_sentence_separator(name_tok)
            return
        display = self._source_span(stmt_tok or name_tok) or f"{full_name}({raw_input!r})"
        self.info.append(("call", display, "OK"))
        self.ast.append(ASTNode("Call", name=full_name, line=name_tok[3], col=name_tok[4], syntax=syntax_kw, input=raw_input))
        self.expect_sentence_separator(name_tok)

    def _resolve_deferred_headers(self):
        for parent_scope, path, tok in self.pending_usings:
            s, entry = parent_scope.resolve_path(path)
            if s and entry[0] in ("file", "namespace", "communicator") and isinstance(entry[1], Scope):
                if entry[1] not in parent_scope.visible_scopes:
                    parent_scope.visible_scopes.append(entry[1])
                self._sync_lex_module(parent_scope)
                self.info.append(("using", f"{'.'.join(path)} ({entry[0]})", "OK"))
            elif s:
                self.err(f'using "{".".join(path)}": target is a {entry[0]}, expected a file or namespace', tok)
            else:
                self.err(f'using "{".".join(path)}": container not found', tok)
        self.pending_usings.clear()

        if self.file.reader and not self.file.reader_scope:
            comm = self.file.project.communicators.get(self.file.reader)
            if comm:
                self.file.reader_scope = comm
                self.warnings = [
                    w for w in self.warnings
                    if not w[2].startswith(f"_reader := {self.file.reader}: unknown communicator")
                ]
                self.info.append(("reader", self.file.reader, "known communicator"))


    def _try_reader_lexer(self):
        """Offer the next statement to the active reader's lexers.

        A statement is that reader's language only when one of its lexers
        matches the whole statement. There is no keyword list and no
        shape fallback. A bare call is left to the T name check: the call
        sentence and T calls are the same syntax, and "not declared" is a
        name error, not a parse error.
        """
        if not getattr(self, "active_reader", None) or not self.file.reader_scope:
            return False
        from grammar import GrammarEngine, collect_statement
        toks, end = collect_statement(self.t, self.i)
        if not toks:
            return False
        text = " ".join(t[1] for t in toks).strip()
        eng = GrammarEngine(self.file.reader_scope)
        name, _node = eng.match_reader_statement(text)
        if not name:
            return False
        if name in ("call", "expr") and self._statement_is_bare_call(toks):
            callee = toks[0][1]
            if callee not in getattr(self, "cpp_funcs", ()):
                return False
            name = "call"
        if name == "func_def":
            self._note_cpp_function(toks)
        self.info.append(("reader-lexer", f"{self.active_reader}::{name}", "OK"))
        self.i = end
        return True


    def _skip_innate_cpp(self):
        """C++ text when Cpp_processor is named but its grammar is not loaded."""
        if not getattr(self, "reader_explicit", False):
            return False
        if getattr(self, "active_reader", None) != "Cpp_processor" or self.file.reader_scope:
            return False
        tok = self.peek()
        w = tok[1]
        if w in ("if", "else", "while", "for", "switch", "do", "return", "break", "continue", "try", "catch", "throw"):
            self.eat()
            if self.peek()[1] == "(":
                self.skip_balanced("(", ")")
            if self.peek()[1] == "{":
                self.skip_balanced("{", "}")
            else:
                self.skip_to((";", "{"))
                if self.peek()[1] == "{":
                    self.skip_balanced("{", "}")
            if self.peek()[1] == ";":
                self.eat(";")
            return True
        if tok[0] != "word":
            return False
        name_at = 1
        if self.peek(name_at)[1] in ("*", "&", "**"):
            name_at += 1
        name_tok = self.peek(name_at)
        if name_tok[0] != "word":
            return False
        nxt = self.peek(name_at + 1)[1]
        if nxt == "(":
            self.cur_scope.members[name_tok[1]] = ("proc", ([], None, None, False))
            self.eat()
            while self.peek()[1] in ("*", "&", "**"):
                self.eat()
            self.eat()
            if self.peek()[1] == "(":
                self.skip_balanced("(", ")")
            if self.peek()[1] == "{":
                self.skip_balanced("{", "}")
            if self.peek()[1] == ";":
                self.eat(";")
            return True
        if nxt in ("=", ";", ",", "[", "."):
            self.cur_scope.members.setdefault(name_tok[1], ("instance", w))
            self.skip_to((";",))
            if self.peek()[1] == ";":
                self.eat(";")
            return True
        return False

    def _statement_is_bare_call(self, toks):
        if len(toks) < 4 or toks[0][0] != "word" or toks[1][1] != "(":
            return False
        depth = 0
        for i, t in enumerate(toks):
            if t[1] == "(":
                depth += 1
            elif t[1] == ")":
                depth -= 1
                if depth == 0:
                    rest = toks[i + 1:]
                    return len(rest) == 1 and rest[0][1] == ";"
        return False

    def _note_cpp_function(self, toks):
        if not hasattr(self, "cpp_funcs"):
            self.cpp_funcs = set()
        i = 0
        if i < len(toks) and toks[i][0] == "word":
            i += 1
        while i < len(toks) and toks[i][1] in ("*", "&", "**"):
            i += 1
        if i < len(toks) and toks[i][0] == "word":
            self.cpp_funcs.add(toks[i][1])

    def verify(self):
        self._resolve_deferred_headers()
        self.i = 0
        self.cur_scope = self.file.scope
        self.active_reader = self.file.reader
        self.reader_explicit = False
        if self.file.reader:
            self.file.reader_scope = self.file.project.communicators.get(self.file.reader)
        else:
            self.file.reader_scope = None
        self.scope_stack = []
        self._sync_lex_module(self.file.scope)
        self.grammar.verify_scope(self.file.scope)

        while not self.at_end():
            tok = self.peek()
            w = tok[1]

            if w == "}" and self.scope_stack:
                self.eat("}")
                self.cur_scope = self.scope_stack.pop()
                if self.peek()[1] == ";":
                    self.eat(";")
                continue
            if w == "<<":
                self.skip_balanced("<<", ">>")
                continue

            if w not in ("#", "^") and self._try_reader_lexer():
                continue
            if self._skip_innate_cpp():
                continue

            is_imperative = False
            if w in ("#", "^"):
                is_imperative = w == "#"
                self.eat()
                tok = self.peek()
                w = tok[1]
                if is_imperative and w in ("if", "while", "for", "switch", "try", "do"):
                    self.eat()
                    if self.peek()[1] == "(":
                        self.skip_balanced("(", ")")
                    if self.peek()[1] == "{":
                        self.skip_balanced("{", "}")
                    if self.peek()[1] == "else":
                        self.eat("else")
                        if self.peek()[1] == "if":
                            self.eat("if")
                            if self.peek()[1] == "(":
                                self.skip_balanced("(", ")")
                        if self.peek()[1] == "{":
                            self.skip_balanced("{", "}")
                    if w == "do" and self.peek()[1] == "while":
                        self.eat("while")
                        if self.peek()[1] == "(":
                            self.skip_balanced("(", ")")
                    if self.peek()[1] == ";":
                        self.eat(";")
                    continue
                type_words = ("string", "void", "auto", "list", "dict")
                if is_imperative and tok[0] == "word" and (self.is_type_name(w, self.cur_scope) or w in type_words):
                    nxt, nxt2 = self.peek(1), self.peek(2)
                    declares = (nxt[0] == "word" and nxt2[1] in ("=", ";", ",", "[", "*")) or nxt[1] in ("*", "&")
                    if declares:
                        tname = self.eat()[1]
                        if self.peek()[1] in ("*", "&"):
                            self.eat()
                        if self.peek()[0] == "word":
                            self.cur_scope.members.setdefault(self.eat()[1], ("instance", tname))
                        while self.peek()[1] == ",":
                            self.eat(",")
                            if self.peek()[1] in ("*", "&"):
                                self.eat()
                            if self.peek()[0] == "word":
                                self.cur_scope.members.setdefault(self.eat()[1], ("instance", tname))
                        self.skip_to((";",))
                        if self.peek()[1] == ";":
                            self.eat(";")
                        continue
                if is_imperative and tok[0] == "word" and self.cur_scope.resolve(w)[0] is not None and self.peek(1)[1] in ("=", "+=", "-=", "*=", "/=", "%="):
                    self.skip_to((";",))
                    if self.peek()[1] == ";":
                        self.eat(";")
                    continue

            if not self.is_word_like(tok):
                if w == "}" and self.peek(1)[1] == "@":
                    self.eat("}")
                    self.verify_association_chain(head_scope=self._get_event_scope())
                    continue
                self.eat()
                continue
            if w == "namespace":
                self.eat("namespace")
                ns_name = self.eat()[1] if self.peek()[0] == "word" else "<anon_ns>"
                if self.peek()[1] == "{":
                    self.eat("{")
                    _, ns_entry = self.cur_scope.resolve(ns_name)
                    if ns_entry and isinstance(ns_entry[1], Scope):
                        self.scope_stack.append(self.cur_scope)
                        self.cur_scope = ns_entry[1]
                continue
            if w == "using":
                self.eat("using")
                if self.peek()[0] == "word":
                    path = self.read_dot_path()
                    # hyphenated container names (indie-language)
                    while self.peek()[1] == "-" and self.peek(1)[0] == "word":
                        self.eat("-")
                        path[-1] = path[-1] + "-" + self.eat()[1]
                    s, entry = self.cur_scope.resolve_path(path)
                    if s and entry[0] in ("file", "namespace", "communicator") and isinstance(entry[1], Scope):
                        if entry[1] not in self.cur_scope.visible_scopes:
                            self.cur_scope.visible_scopes.append(entry[1])
                        self._sync_lex_module(self.cur_scope)
                if self.peek()[1] == ";":
                    self.eat(";")
                continue
            if w == "_asm":
                self.eat("_asm")
                if self.peek()[1] == "{":
                    self.skip_balanced("{", "}")
                continue
            if w in ("class", "struct", "union", "enum", "info", "proc", "func", "event", "rule", "communicator", "extern", "text", "app", "array") or w in LEXICAL_KEYWORDS:
                self.verify_declaration_causal_returns()
                self.skip_declaration()
                continue
            if w in ("_reader", "_writer") and self.peek(1)[1] == ":=":
                which = self.eat()[1]
                self.eat(":=")
                name = self.eat()[1] if self.peek()[0] == "word" else None
                if which == "_reader" and name:
                    self.active_reader = name
                    self.reader_explicit = True
                    self.file.reader_scope = self.file.project.communicators.get(name)
                if self.peek()[1] == ";":
                    self.eat(";")
                continue

            if w in ("string", "void", "auto", "list", "dict") and self.peek(1)[0] == "word" and self.peek(2)[1] in ("=", ";", ",", "["):
                tname = self.eat()[1]
                self.cur_scope.members.setdefault(self.eat()[1], ("instance", tname))
                while self.peek()[1] == ",":
                    self.eat(",")
                    if self.peek()[0] == "word":
                        self.cur_scope.members.setdefault(self.eat()[1], ("instance", tname))
                self.skip_to((";",))
                if self.peek()[1] == ";":
                    self.eat(";")
                continue

            path = self.read_dot_path()
            full_name = ".".join(path)
            s, entry = self.cur_scope.resolve_path(path)

            if s is not None and entry[0] == "builtin-lex-proc":
                self.invoke_builtin_lex_proc(full_name, tok, entry[1], stmt_tok=tok)
                continue
            if s is not None and entry[0] == "lex-proc":
                self.invoke_lex_module_proc(full_name, tok, entry[1], stmt_tok=tok)
                continue
            if s is not None and entry[0] == "lexical-rule" and entry[1].kind == "lexer":
                self.invoke_direct_lexer(full_name, tok, entry[1])
                continue

            if (self.peek()[1] == "<" and self.peek(1)[0] == "word"
                    and s is not None and entry[0] in ("class", "struct", "union", "proc")):
                self.skip_balanced("<", ">")
            if self.peek()[1] == "..":
                self.eat("..")

            if s is not None and entry[0] in ("class", "struct", "union", "enum", "callable-enum"):
                if self.peek()[1] == "@":
                    head_scope = entry[1] if isinstance(entry[1], Scope) else None
                    self.verify_association_chain(head_scope=head_scope)
                    continue
                tname = path[-1]
                if (self.peek()[1] == "&" or (self.peek()[1] in ("*", "**") and self.has_postfix_op(tname, self.peek()[1], self.cur_scope))) and self.peek(1)[0] == "word":
                    self.eat()
                if self.peek()[0] == "word":
                    self.eat()
                while self.peek()[1] == ",":
                    self.eat(",")
                    if (self.peek()[1] == "&" or (self.peek()[1] in ("*", "**") and self.has_postfix_op(tname, self.peek()[1], self.cur_scope))) and self.peek(1)[0] == "word":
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

            if len(path) >= 2 and self.peek()[1] == "(":
                head_s, head_entry = self.cur_scope.resolve(path[0])
                recv_type = head_entry[1] if (head_s is not None and head_entry[0] in ("instance", "field", "anon-param")) else False
                self.verify_call(full_name, tok, s, entry, is_imperative=is_imperative, stmt_tok=tok, receiver_bound=recv_type)
                continue

            if self.peek()[1] == "." and self.peek(1)[1] == "{":
                self.eat(".")
                self.eat("{")
                if s is None:
                    # declared in another file of the same project
                    for fc in getattr(self.file.project, "file_list", []) or []:
                        r = fc.scope.resolve(full_name) if hasattr(fc, "scope") else (None, None)
                        if r[0] is not None:
                            s, entry = r
                            break
                if s is None:
                    self.err(f'"{full_name}" not declared before application', tok)
                    self.skip_balanced_inner("{", "}")
                elif entry[0] in ("instance", "class"):
                    cls_name = entry[1] if entry[0] == "instance" else path[-1]
                    _, cls_entry = self.cur_scope.resolve(cls_name)
                    cls_scope = cls_entry[1] if (cls_entry and isinstance(cls_entry[1], Scope)) else None
                    self.verify_block(cls_scope) if cls_scope else self.skip_balanced_inner("{", "}")
                else:
                    self.skip_balanced_inner("{", "}")
                continue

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
                    target_scope = entry[1] if (s and isinstance(entry[1], Scope)) else None
                    if target_scope is None and s and entry[0] == "instance":
                        _, cls_entry = self.cur_scope.resolve(entry[1])
                        if cls_entry and isinstance(cls_entry[1], Scope):
                            target_scope = cls_entry[1]
                    m_s, m_entry = target_scope.resolve(m_name) if target_scope else (None, None)
                    if m_s is None:
                        m_s, m_entry = self.cur_scope.resolve(m_name)
                    if self.peek()[1] == "@" and m_s is None:
                        self.verify_association_chain(head_scope=self._get_event_scope())
                        continue
                    self.verify_call(
                        f"{full_name}::{m_name}", m_tok, m_s, m_entry,
                        is_imperative=is_imperative, stmt_tok=tok,
                        receiver_bound=(entry[1] if (s is not None and entry and entry[0] == "instance") else False),
                    )
                continue

            is_passive = self.peek()[1] == "+" and self.peek(1)[0] == "word" and self.peek(2)[1] in ("::", "(")
            if not is_passive and s is not None and entry[0] in ("instance", "class") and self.is_proc_name(self.peek()):
                m_tok = self.peek()
                m_name = self.read_proc_name()
                if self.peek()[1] == "..":
                    self.eat("..")
                target_scope = entry[1] if isinstance(entry[1], Scope) else None
                if target_scope is None and entry[0] == "instance":
                    _, cls_entry = self.cur_scope.resolve(entry[1])
                    if cls_entry and isinstance(cls_entry[1], Scope):
                        target_scope = cls_entry[1]
                m_s, m_entry = target_scope.resolve(m_name) if target_scope else (None, None)
                in_owner_scope = m_s is not None
                if not in_owner_scope:
                    m_s, m_entry = self.cur_scope.resolve(m_name)

                if m_s is not None and m_entry[0] == "info-value" and self.peek()[1] != "(":
                    info_params = m_entry[1][1] if isinstance(m_entry[1], tuple) else []
                    if len(info_params) < 2:
                        self.err(f'info "{m_name}" is prefix-only and cannot be used in postfix position after "{full_name}"', m_tok)
                    elif info_params[1][2] != "out" and not self.at_end() and self.peek()[1] not in (";", ",", ")", "]", "}", "@"):
                        arg2_tok = self.eat()
                        a2_type, f2_type = self.infer_type(arg2_tok[1]), info_params[1][0]
                        if not self.is_compatible_type(a2_type, f2_type):
                            self.err(f"{m_name}: operand 2 type {a2_type} vs formal {f2_type}", arg2_tok)
                    self.info.append(("info", f"{full_name} {m_name}", "OK"))
                    self.expect_sentence_separator(m_tok)
                    continue

                if not in_owner_scope and m_s is not None and m_entry[0] == "proc" and self.peek()[1] != "(":
                    formals = m_entry[1][0] if isinstance(m_entry[1], tuple) else (m_entry[1] or [])
                    if not (len(formals) == 1 and formals[0][2] == "postfix"):
                        self.err(f'"{m_name}" is not declared as a postfix operator (expected "(, {entry[1]} ...)")', m_tok)
                    else:
                        ftype, atype = formals[0][0], self.infer_type(full_name)
                        if not self.is_compatible_type(atype, ftype):
                            self.err(f"{m_name}: operand type {atype} vs formal {ftype}", tok)
                        self.info.append(("call", f"{full_name} {m_name}", "OK"))
                        self.ast.append(ASTNode("Call", name=m_name, line=m_tok[3], col=m_tok[4], args=[full_name]))
                        self.expect_sentence_separator(m_tok)
                    continue

                self.verify_call(
                    f"{full_name} {m_name}", m_tok, m_s, m_entry,
                    is_imperative=is_imperative, stmt_tok=tok,
                    receiver_bound=(entry[1] if entry[0] == "instance" else False),
                )
                continue

            if self.peek()[1] == "@@":
                self.eat("@@")
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'"{full_name}" qualifier not declared', tok)
                continue

            if self.peek()[1] == "(" and self.is_followed_by_at():
                self.verify_typed_association(full_name, tok, s, entry)
                continue

            if self.is_followed_by_causal():
                if self.peek()[1] == "(":
                    self.eat("(")
                    self.collect_call_args()
                self.eat("=>")
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'causal initiator "{full_name}" not declared', tok)
                eff_tok = self.peek()
                if not self.is_word_like(eff_tok):
                    self.err('expected effect event/procedure after "=>"', eff_tok)
                    continue
                eff_path = self.read_dot_path()
                eff_name = ".".join(eff_path)
                eff_s, eff_entry = self.cur_scope.resolve_path(eff_path)
                if self.peek()[1] == "::":
                    self.eat("::")
                    if self.is_proc_name(self.peek()):
                        m_name = self.read_proc_name()
                        eff_name = f"{eff_name}::{m_name}"
                        if eff_s and isinstance(eff_entry[1], Scope):
                            eff_s, _ = eff_entry[1].resolve(m_name)
                if eff_s is None and eff_name not in BUILTIN_KEYWORDS:
                    self.warn(f'causal effect "{eff_name}" not declared', eff_tok)
                if self.peek()[1] == "(":
                    self.eat("(")
                    self.collect_call_args()
                self.info.append(("causal", f"{full_name} => {eff_name}", "OK"))
                self.ast.append(ASTNode("CausalRelation", line=tok[3], col=tok[4], cause=full_name, effect=eff_name))
                self.expect_sentence_separator(eff_tok)
                continue

            if self.peek()[1] == "(":
                if s is None:
                    _, ev_entry = self.cur_scope.resolve("event")
                    if ev_entry and isinstance(ev_entry[1], Scope):
                        s, entry = ev_entry[1].resolve(full_name)
                self.verify_call(full_name, tok, s, entry, is_imperative=is_imperative)
                while self.peek()[1] == "." and self.peek(1)[0] == "word":
                    self.eat(".")
                    self.eat()
                continue

            if s and entry[0] == "info-value":
                if self.peek()[0] == "word":
                    self.info.append(("info", f"{full_name} {self.peek()[1]}", "OK"))
                continue

            if self.peek()[1] == "+" and self.peek(1)[0] == "word" and self.peek(2)[1] in ("::", "("):
                self.eat("+")
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'passive subject "{full_name}" not declared', tok)
                agent_tok = self.eat()
                agent_name = verb_name = agent_tok[1]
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
                    save_i, depth = self.i, 1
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
                    self.warn(f'passive construction "{full_name} + {agent_name}::{verb_name}(...)" is missing "@" back-reference', agent_tok)
                self.info.append(("passive", f"{full_name} + {agent_name}::{verb_name}", "OK"))
                self.ast.append(ASTNode("PassiveSentence", line=tok[3], col=tok[4], patient=full_name, agent=agent_name, verb=verb_name, has_at_ref=has_at_ref))
                if self.peek()[1] == "@":
                    self.verify_association_chain()
                else:
                    self.expect_sentence_separator(agent_tok)
                continue

            if self.peek()[1] == "@":
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'"{full_name}" used in association but not declared', tok)
                head_scope = entry[1] if (s and isinstance(entry[1], Scope)) else (s if (s and s.kind == "class") else None)
                if head_scope is None and s and entry[0] == "instance":
                    _, cls_entry = self.cur_scope.resolve(entry[1])
                    if cls_entry and isinstance(cls_entry[1], Scope):
                        head_scope = cls_entry[1]
                self.verify_association_chain(head_scope=head_scope)
                continue

            if s is None and full_name not in BUILTIN_KEYWORDS:
                _, ev_entry = self.cur_scope.resolve("event")
                if ev_entry and isinstance(ev_entry[1], Scope):
                    s, entry = ev_entry[1].resolve(full_name)
            # imperative / bare call: proc followed by an argument word, no parentheses
            if s is not None and entry[0] in ("proc", "func") and self.peek()[0] == "word" and self.peek()[1] not in (";", ",", ")", "]", "}"):
                self.verify_call(full_name, tok, s, entry, is_imperative=is_imperative)
                continue
            # postfix operator: name followed by ++ or -- 
            if s is None and self.peek()[1] in ("++", "--"):
                self.warn(f'"{full_name}" used but not declared', tok)
                self.eat()
                continue
            if s is None and full_name not in BUILTIN_KEYWORDS and self.file.reader != "Cpp_processor":
                self.warn(f'"{full_name}" used but not declared', tok)

        engine = GrammarEngine(self.file.scope)
        for name, entry in list(self.file.scope.members.items()):
            if isinstance(entry, tuple) and entry[0] == "text-const" and name not in self.explicitly_lexed_texts:
                lexer_name, parse_node = engine.try_implicit_lexers(entry[1])
                if lexer_name and parse_node:
                    self.info.append(("implicit-lexer", f"{lexer_name}({name})", "OK"))
                    self.ast.append(ASTNode("ImplicitLexerMatch", name=name, lexer=lexer_name, tree=parse_node.to_dict()))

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
        if not scope_found or entry[0] not in ("class", "proc", "info-value", "field"):
            self.warn(f'"{type_name}" is not a declared class/event in association', tok)
        self.eat("(")
        for arg_val, arg_tok in self.collect_call_args():
            atype = self.infer_type(arg_val)
            if scope_found and entry[0] == "class" and not self.is_compatible_type(atype, type_name):
                self.err(f"{type_name}({arg_val}): expected {type_name}, got {atype}", arg_tok)
        head_scope = (entry[1] if isinstance(entry[1], Scope) else (entry[1][1] if entry[0] == "proc" and isinstance(entry[1], tuple) else None)) if scope_found else None
        self.verify_association_chain(head_scope=head_scope or self._get_event_scope())

    def verify_association_chain(self, head_scope=None):
        last_tok = self.peek()
        while self.peek()[1] == "@":
            last_tok = self.eat("@")
            if self.peek()[1] == "[":
                self.eat("[")
                while not self.at_end() and self.peek()[1] != "]":
                    self.verify_assoc_item(head_scope=head_scope) if self.peek()[0] == "word" else self.eat()
                if self.peek()[1] == "]":
                    last_tok = self.eat("]")
            elif self.peek()[0] == "word":
                self.verify_assoc_item(head_scope=head_scope)
        while self.peek()[1] == "." and self.peek(1)[0] == "word":
            self.eat(".")
            m_tok = self.eat()
            m_name = m_tok[1]
            m_s, m_entry = head_scope.resolve(m_name) if head_scope else (None, None)
            if m_s is None:
                m_s, m_entry = self.cur_scope.resolve(m_name)
            if self.peek()[1] == "(":
                self.verify_call(m_name, m_tok, m_s, m_entry)
                return
            if m_s is None:
                self.warn(f'"{m_name}" not declared', m_tok)
            last_tok = m_tok
        self.info.append(("assoc", "OK", "OK"))
        self.expect_sentence_separator(last_tok)

    def verify_assoc_item(self, head_scope=None):
        item_tok = self.eat()
        iname = item_tok[1]
        if iname in BUILTIN_KEYWORDS:
            return
        s, entry = head_scope.resolve(iname) if head_scope else (None, None)
        if not s:
            s, entry = self.cur_scope.resolve(iname)
        if not s and self._get_event_scope():
            s, entry = self._get_event_scope().resolve(iname)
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
                for arg_val, arg_tok in args:
                    atype = self.infer_type(arg_val)
                    if not self.is_compatible_type(atype, entry[1]):
                        self.err(f'assoc "{iname}({arg_val})": type {atype} incompatible with {entry[1]}', arg_tok)
            while self.peek()[1] == "." and self.peek(1)[0] == "word":
                self.eat(".")
                member_tok = self.eat()
                pscope = entry[1][1] if (s and entry[0] == "proc" and isinstance(entry[1], tuple)) else None
                if pscope and member_tok[1] not in pscope.members:
                    self.warn(f'"{member_tok[1]}" is not a parameter/member of "{iname}"', member_tok)
        elif not s:
            self.warn(f'"{iname}" used in association but not declared', item_tok)

    def collect_call_args(self):
        args, depth, brace, got_arg = [], 1, 0, False
        while not self.at_end() and depth > 0:
            tok = self.peek()
            if tok[1] == "(":
                depth += 1
            elif tok[1] == ")":
                depth -= 1
                if depth == 0:
                    self.eat(")")
                    break
            elif tok[1] == "{":
                brace += 1
            elif tok[1] == "}":
                brace = max(0, brace - 1)
            elif tok[1] == "<" and depth == 1 and brace == 0 and self.peek(1)[0] == "word":
                self.skip_balanced("<", ">")
                continue
            elif tok[1] == "[" and depth == 1 and brace == 0:
                self.skip_balanced("[", "]")
                continue
            elif tok[1] == "," and depth == 1 and brace == 0:
                if not got_arg:
                    args.append((None, tok))
                got_arg = False
            elif (tok[0] in ("word", "number", "string", "char") or tok[1] == "@") and depth == 1 and brace == 0 and not got_arg:
                val = tok[1]
                self.eat()
                while self.peek()[1] == "." and self.peek(1)[0] == "word":
                    self.eat(".")
                    val = val + "." + self.eat()[1]
                args.append((val, tok))
                got_arg = True
                continue
            self.eat()
        return args

    def verify_call(self, name, name_tok, s, entry, is_imperative=False, stmt_tok=None, receiver_bound=False):
        if self.peek()[1] == "(":
            self.eat("(")
            actuals = self.collect_call_args()
        else:
            actuals = [(self.eat()[1], self.t[self.i - 1])] if (not self.at_end() and self.peek()[1] not in (";", ",", ")", "]", "}", "@")) else []

        if not s:
            if name not in ("say", "print", "file_read", "file_write", "file_append", "file_delete", "file_exists", "has_arg", "append", "false", "true"):
                self.warn(f"{name}: called but not declared", name_tok)
            self.verify_association_chain(head_scope=self._get_event_scope()) if self.peek()[1] == "@" else self.expect_sentence_separator(name_tok)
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
        if kind in ("class", "info-value", "info-group", "field", "anon-param"):
            self.info.append((kind, f"{name}({len(actuals)})", "OK"))
            self.verify_association_chain(head_scope=self._get_event_scope()) if self.peek()[1] == "@" else self.expect_sentence_separator(name_tok)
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
                if not formals and c_members:
                    _, first_m = self.cur_scope.resolve(c_members[0])
                    if first_m and first_m[0] == "proc":
                        formals = first_m[1][0] if isinstance(first_m[1], tuple) else (first_m[1] or [])
                if is_imperative and any(v is None for v, _ in actuals):
                    self.err(f"#{name}: imperative call cannot omit parameters", name_tok)
                if formals and len(actuals) > len(formals):
                    self.err(f"{name}: {len(actuals)} actuals > {len(formals)} formals", name_tok)
                    return
                if is_imperative and formals and len(actuals) < len(formals):
                    self.err(f"#{name}: imperative call requires all {len(formals)} parameters", name_tok)
                    return
                for idx, (val, tok) in enumerate(actuals):
                    if name == "neg":
                        self.warn(f"NEG-ARG val={val} ident={val.isidentifier() if val else None} resolved={self.cur_scope.resolve(val)[0] is not None if val else None}", tok)
                    if val is not None and val.isidentifier() and self.cur_scope.resolve(val)[0] is None and val not in ("true", "false"):
                        self.warn(f'"{val}" used but not declared', tok)
                    if val is not None and idx < len(formals) and not self.is_compatible_type(self.infer_type(val), formals[idx][0]):
                        self.err(f"{name}: arg {idx + 1} type {self.infer_type(val)} vs formal {formals[idx][0]}", tok)
                self.info.append(("call", f"{name}({', '.join(v or '' for v, _ in actuals)})", "OK"))
                self.ast.append(ASTNode("Call", name=name, line=name_tok[3], col=name_tok[4], args=[v for v, _ in actuals]))
                self.expect_sentence_separator(name_tok)
                return
        if kind not in ("proc", "func"):
            if " " not in name:
                self.warn(f"{name}: called but not a procedure", name_tok)
            return

        for _v, _t in actuals:
            if _v is not None and _v.isidentifier() and self.cur_scope.resolve(_v)[0] is None and _v not in ("true", "false"):
                self.warn(f'"{_v}" used but not declared', _t)
        formals = entry[1][0] if isinstance(entry[1], tuple) else (entry[1] or [])
        in_attr_block = entry[1][3] if (isinstance(entry[1], tuple) and len(entry[1]) > 3) else False
        if in_attr_block and receiver_bound and formals and isinstance(receiver_bound, str) and self.is_compatible_type(receiver_bound, formals[0][0]):
            formals = formals[1:]
        if is_imperative and any(v is None for v, _ in actuals):
            self.err(f"#{name}: imperative call cannot omit parameters", name_tok)
        if len(actuals) > len(formals):
            self.err(f"{name}: {len(actuals)} actuals > {len(formals)} formals", name_tok)
            return
        if is_imperative and len(actuals) < len(formals):
            self.err(f"#{name}: imperative call requires all {len(formals)} parameters", name_tok)
            return
        for idx, (val, tok) in enumerate(actuals):
            if val == "a":
                r = self.cur_scope.resolve(val)
                self.info.append(("DBG", f"call={name} arg={val} found={r[0] is not None} scope={self.cur_scope.name}", ""))
            if val is not None and val.isidentifier() and self.cur_scope.resolve(val)[0] is None and val not in ("true", "false"):
                self.warn(f'"{val}" used but not declared', tok)
            if val is not None and idx < len(formals) and not self.is_compatible_type(self.infer_type(val), formals[idx][0]):
                self.err(f"{name}: arg {idx + 1} type {self.infer_type(val)} vs formal {formals[idx][0]}", tok)

        display = self._source_span(stmt_tok or name_tok) or f"{name}({', '.join(v or '' for v, _ in actuals)})"
        self.info.append(("call", display, "OK"))
        self.ast.append(ASTNode("Call", name=name, line=name_tok[3], col=name_tok[4], args=[v for v, _ in actuals]))
        self.verify_association_chain(head_scope=self._get_event_scope()) if self.peek()[1] == "@" else self.expect_sentence_separator(name_tok)

    def verify_block(self, cls_scope):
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
            elif tok[0] == "word" and depth == 1 and self.peek(1)[1] in ("=", ":=") and self.peek(2)[0] in ("word", "number", "string", "char"):
                s, kind = cls_scope.resolve(tok[1])
                val = self.peek(2)[1]
                if s and kind[0] == "field":
                    rhs_tok = self.peek(2)
                    if rhs_tok[0] == "word" and val not in ("true", "false") and self.cur_scope.resolve(val)[0] is None:
                        self.err(f'"{val}" used in field assignment but not declared', rhs_tok)
                    elif not self.is_compatible_type(self.infer_type(val), kind[1]):
                        self.err(f"{tok[1]}: value type {self.infer_type(val)} vs field type {kind[1]}", tok)
                    else:
                        self.info.append(("app-set", f"{tok[1]} = {val}", "OK"))
                else:
                    self.warn(f"{tok[1]}: not a member of {cls_scope.name}", tok)
                self.i += 3
                continue
            self.eat()

    def skip_balanced_inner(self, open_tok, close_tok):
        depth = 1
        while not self.at_end() and depth > 0:
            v = self.peek()[1]
            depth += 1 if v == open_tok else (-1 if v == close_tok else 0)
            self.eat()

    def verify_declaration_causal_returns(self):
        save_i = self.i
        kw = self.eat()[1]
        if kw in ("app", "extern") and self.peek()[1] in ("proc", "func", "event", "rule"):
            kw = self.eat()[1]
        if kw in ("class", "struct", "union"):
            cname = self.read_commented_name() if self.peek()[1] == "<<" else (self.eat()[1] if self.peek()[0] == "word" else None)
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
                prev_scope, self.cur_scope = self.cur_scope, cls_scope
                while not self.at_end() and self.peek()[1] != "}":
                    if self.peek()[1] in ("app", "extern", "proc", "func", "event", "rule"):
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
        if not expr_tokens:
            self.err(f'"{proc_name}": empty causal return expression after "=>"', arrow_tok)
            return
        prev_scope, self.cur_scope = self.cur_scope, scope
        try:
            idx = 0
            while idx < len(expr_tokens):
                tok = expr_tokens[idx]
                val = tok[1]
                if val == "new":
                    if idx + 1 >= len(expr_tokens):
                        self.err(f'"{proc_name}": "new" in causal return missing target', tok)
                        return
                    nxt = expr_tokens[idx + 1]
                    if nxt[1] in OPERATOR_PROC_NAMES or nxt[0] == "word":
                        s, _ = scope.resolve(nxt[1])
                        if not s and nxt[1] not in BUILTIN_KEYWORDS:
                            self.warn(f'"{proc_name}": "{nxt[1]}" in causal return not declared', nxt)
                        idx += 2
                        continue
                if val == "@":
                    if idx + 1 >= len(expr_tokens):
                        self.err(f'"{proc_name}": dangling "@"', tok)
                        return
                    nxt = expr_tokens[idx + 1]
                    if nxt[1] == "{":
                        idx += 2
                        while idx < len(expr_tokens) and expr_tokens[idx][1] != "}":
                            it = expr_tokens[idx]
                            if it[0] == "word" and it[1] not in BUILTIN_KEYWORDS and not scope.resolve(it[1])[0]:
                                self.warn(f'"{proc_name}": "{it[1]}" in "@{{...}}" not declared', it)
                            idx += 1
                        idx += 1
                        continue
                    if nxt[0] == "word" and nxt[1] not in BUILTIN_KEYWORDS and not scope.resolve(nxt[1])[0]:
                        self.warn(f'"{proc_name}": "{nxt[1]}" after "@" not declared', nxt)
                    idx += 2
                    continue
                if tok[0] == "word" and val not in BUILTIN_KEYWORDS and not scope.resolve(val)[0]:
                    self.warn(f'"{proc_name}": causal return target "{val}" not declared', tok)
                idx += 1
            self.info.append(("causal-return", f"{proc_name} => {''.join(t[1] for t in expr_tokens)}", "OK"))
        finally:
            self.cur_scope = prev_scope

    def skip_declaration(self):
        kw = self.eat()[1]
        if kw in ("app", "extern") and self.peek()[1] in ("proc", "func", "event", "rule"):
            kw = self.eat()[1]
        if kw == "array":
            self.skip_to((";",))
            if self.peek()[1] == ";":
                self.eat(";")
            return
        if kw == "lexer" and self.peek()[1] == "implicit":
            self.eat("implicit")
        if self.peek()[1] == "<" and self.peek(1)[1] != "(":
            self.skip_balanced("<", ">")
        if self.peek()[1] == "<<":
            self.skip_balanced("<<", ">>")
        if kw == "info" and self.peek()[1] == "{":
            self.skip_balanced("{", "}")
        elif kw in ("proc", "func", "event", "rule", "cfunc") and self.is_proc_name(self.peek()):
            self.read_proc_name()
            if self.peek()[1] == "::":
                self.eat("::")
                if self.is_proc_name(self.peek()):
                    self.read_proc_name()
        elif kw == "lexer" and (self.peek()[1] in ("*", "**") or self.peek()[0] == "opword"):
            self.eat()
        elif self.peek()[0] == "word":
            self.eat()
            if self.peek()[1] == "::":
                self.eat("::")
                if self.peek()[0] == "word":
                    self.eat()
        if self.peek()[1] == "<":
            self.skip_balanced("<", ">")
        if self.peek()[1] == ":":
            self.eat(":")
            if self.peek()[0] == "word":
                self.eat()
                if self.peek()[1] == "<":
                    self.skip_balanced("<", ">")
                while self.peek()[1] == ".":
                    self.eat(".")
                    if self.peek()[0] == "word":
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
    