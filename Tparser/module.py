from scopes import Scope
from types_ import compatible, FUNDAMENTAL
from grammar import GrammarParser, GrammarEngine, LEXICAL_KEYWORDS

MAX_ITER = 100000

BUILTIN_KEYWORDS = {
    'if', 'else', 'while', 'for', 'do', 'switch', 'case', 'break',
    'return', 'continue', 'goto', 'class', 'struct', 'union', 'proc',
    'func', 'event', 'rule', 'enum', 'info', 'heap', 'text', 'extern',
    'namespace', 'communicator', 'cfunc', 'carray', 'out', 'local',
    'public', 'private', 'protected', 'typename', 'true', 'false',
    '_reader', '_writer', '_read', '_write', '_r', '_noun', '_v',
    'it', 'that', 'you', 'I', 'entity', 'object', 'instance', 'type'
}
class ASTNode:
    def __init__(self, kind, name=None, line=None, col=None, **attrs):
        self.kind = kind
        self.name = name
        self.line = line
        self.col = col
        self.attrs = attrs

    def to_dict(self):
        out = {'kind': self.kind}
        if self.name is not None:
            out['name'] = self.name
        if self.line is not None:
            out['line'] = self.line
            out['col'] = self.col
        for k, v in self.attrs.items():
            if isinstance(v, ASTNode):
                out[k] = v.to_dict()
            elif isinstance(v, list):
                out[k] = [x.to_dict() if isinstance(x, ASTNode) else x for x in v]
            else:
                out[k] = v
        return out


class ModuleParser:
    def __init__(self, tokens, file_container):
        self.t             = tokens
        self.i             = 0
        self.file          = file_container
        self.cur_scope     = file_container.scope
        self.errors        = []
        self.warnings      = []
        self.info          = []
        self.unnamed_procs = []
        self.scope_stack = []
        self.grammar = GrammarParser(self)
        self.ast = []
        self.explicitly_lexed_texts = set()

    # ---------- Helpers ----------
    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if 0 <= j < len(self.t) else (None, None, None, None, None)

    def at_end(self):
        return self.i >= len(self.t)

    def eat(self, val=None, kind=None):
        if self.at_end():
            self.err(f'unexpected end (expected {val or kind})')
            return None
        tok = self.peek()
        if val is not None and tok[1] != val:
            self.err(f'expected {val!r}, got {tok[1]!r}', tok)
            return None
        if kind is not None and tok[0] != kind:
            self.err(f'expected {kind}, got {tok[1]!r}', tok)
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
        self.err(f'unbalanced {open_tok}...{close_tok}')

    def is_word_like(self, tok):
        return tok[0] in ('word', 'opword')

    def is_type_name(self, name, scope):
        if name in FUNDAMENTAL or name in ('Object', 'Place', 'Time', 'Ptime', 'Ctime', 'character'):
            return True
        _, entry = scope.resolve(name)
        return entry is not None and entry[0] in ('class', 'struct', 'union', 'enum', 'proc', 'event', 'lexical-rule')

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
                self.err('parse_decls loop limit exceeded')
                break

            tok = self.peek()
            kw = tok[1]
            if stop_tok and kw == stop_tok:
                break

            # _reader := ... / _writer := ...
            if kw in ('_reader', '_writer') and self.peek(1)[1] == ':=':
                self.eat()
                self.eat(':=')
                v = self.eat(kind='word')
                if v:
                    setattr(self.file, kw.lstrip('_'), v[1])
                    if kw == '_reader':
                        comm = self.file.project.communicators.get(v[1])
                        if comm:
                            self.file.reader_scope = comm
                            self.info.append(('reader', v[1], 'known communicator'))
                        else:
                            self.warn(f'_reader := {v[1]}: unknown communicator', v)
                if self.peek()[1] == ';':
                    self.eat(';')
            
            elif self.grammar.can_handle(kw):
                self.grammar.parse(scope)
            
            elif kw == 'namespace':
                self.parse_namespace(scope)

            elif kw in ('class', 'struct', 'union'):
                self.parse_class_like(kw, scope)

            elif kw == 'enum':
                self.parse_enum(scope)

            elif kw == 'info':
                self.parse_info(scope)

            elif kw in ('proc', 'func', 'event', 'rule', 'cfunc'):
                self.parse_proc(kw, scope)

            elif kw == 'communicator':
                self.parse_communicator(scope)

            elif kw == 'extern':
                self.eat('extern')
                if self.peek()[0] == 'word':
                    tname = self.eat()[1]
                    if self.peek()[1] == '&':
                        self.eat('&')
                    if self.peek()[0] == 'word':
                        iname = self.eat()[1]
                        scope.members[iname] = ('instance', tname)
                if self.peek()[1] == ';':
                    self.eat(';')

            elif kw == 'text':
                self.eat('text')
                if self.peek()[0] == 'word':
                    name = self.eat()[1]
                    raw_body = ''
                    if self.peek()[1] == '=' and self.peek(1)[0] == 'text':
                        self.eat('=')
                        raw_tok = self.eat()[1]
                        raw_body = self._extract_embedded_text(raw_tok)
                    scope.members[name] = ('text-const', raw_body)
                self.skip_to((';',))
                if self.peek()[1] == ';':
                    self.eat(';')

            else:
                # Instance or reference declaration: Type [&] Name [, Name2];
                if self.peek(0)[0] == 'word':
                    tname = self.peek()[1]
                    offset = 1
                    if self.peek(offset)[1] == '&':
                        offset += 1
                    if self.peek(offset)[0] == 'word' and self.is_type_name(tname, scope):
                        self.eat()  # tname
                        if self.peek()[1] == '&':
                            self.eat('&')
                        iname = self.eat()[1]
                        scope.members[iname] = ('instance', tname)
                        while self.peek()[1] == ',':
                            self.eat(',')
                            if self.peek()[1] == '&':
                                self.eat('&')
                            if self.peek()[0] == 'word':
                                scope.members[self.eat()[1]] = ('instance', tname)
                        if self.peek()[1] == '[':
                            self.parse_attribute_block(scope)
                        if self.peek()[1] == ';':
                            self.eat(';')
                        continue
                self.i += 1

        self.cur_scope = prev_scope

    def parse_attribute_block(self, owner_scope):
        """Parse [ ... ] attribute blocks attached to classes, procs, events, or instances."""
        if self.peek()[1] != '[':
            return
        self.eat('[')
        while not self.at_end() and self.peek()[1] != ']':
            kw = self.peek()[1]
            if kw == '[':
                self.skip_balanced('[', ']')
                continue
            if kw == 'info':
                # Attributes defined inside [ ... ] are visible both on owner and as info predicates
                self.parse_info(owner_scope)
                self.register_info_globally(owner_scope)
                continue
            if self.peek(0)[0] == 'word':
                tname = self.peek()[1]
                offset = 1
                if self.peek(offset)[1] == '&':
                    offset += 1
                if self.peek(offset)[0] == 'word' and self.is_type_name(tname, owner_scope):
                    self.eat()  # tname
                    if self.peek()[1] == '&':
                        self.eat('&')
                    aname = self.eat()[1]
                    owner_scope.members[aname] = ('field', tname)
                    # Also register attribute in enclosing file scope for horizontal @ / constraint access
                    self.file.scope.members.setdefault(aname, ('field', tname))
                    if self.peek()[1] == '[':
                        self.parse_attribute_block(owner_scope)
                    if self.peek()[1] == ';':
                        self.eat(';')
                    continue
            self.i += 1
        if self.peek()[1] == ']':
            self.eat(']')

    def register_info_globally(self, src_scope):
        """Ensure info-values declared inside [ ... ] (like after, during, before) are visible file-wide."""
        for k, v in src_scope.members.items():
            if isinstance(v, tuple) and v[0] == 'info-value':
                self.file.scope.members.setdefault(k, v)

    def parse_namespace(self, parent_scope):
        self.eat('namespace')
        name_tok = self.eat(kind='word')
        if not name_tok:
            return
        ns_scope = Scope(name_tok[1], 'namespace', parent_scope)
        parent_scope.members[name_tok[1]] = ('namespace', ns_scope)
        if self.peek()[1] == '{':
            self.eat('{')
            self.parse_decls(ns_scope, stop_tok='}')
            if self.peek()[1] == '}':
                self.eat('}')
        if self.peek()[1] == ';':
            self.eat(';')

    def parse_class_like(self, kw, parent_scope):
        self.eat(kw)
        name_tok = self.eat(kind='word')
        if not name_tok:
            return
        cname = name_tok[1]
        cls_scope = Scope(cname, 'class', parent_scope)
        parent_scope.members[cname] = ('class', cls_scope)

        # Template parameters <typename T>
        if self.peek()[1] == '<':
            self.skip_balanced('<', '>')

        # Base class or typedef alias (e.g., class human : object; or class age Time.years;)
        if self.peek()[1] == ':':
            self.eat(':')
            if self.peek()[0] == 'word':
                base = self.eat()[1]
                _, base_entry = parent_scope.resolve(base)
                if base_entry and isinstance(base_entry[1], Scope):
                    cls_scope.visible_scopes.append(base_entry[1])
        elif self.peek()[0] == 'word':
            alias_target = self.eat()[1]
            _, target_entry = parent_scope.resolve(alias_target)
            if target_entry and isinstance(target_entry[1], Scope):
                cls_scope.visible_scopes.append(target_entry[1])
            while self.peek()[1] == '.':
                self.eat('.')
                if self.peek()[0] == 'word':
                    self.eat()

        if self.peek()[1] == '{':
            self.eat('{')
            while not self.at_end() and self.peek()[1] != '}':
                sub_kw = self.peek()[1]
                if sub_kw in ('public', 'private', 'protected') and self.peek(1)[1] == ':':
                    self.i += 2
                    continue
                if sub_kw in ('class', 'struct', 'union'):
                    self.parse_class_like(sub_kw, cls_scope)
                    continue
                if sub_kw in ('proc', 'func', 'event'):
                    self.parse_proc(sub_kw, cls_scope)
                    continue
                if self.peek(0)[0] == 'word' and self.peek(1)[0] == 'word':
                    tname = self.peek()[1]
                    mname = self.peek(1)[1]
                    cls_scope.members[mname] = ('field', tname)
                    self.file.scope.members.setdefault(mname, ('field', tname))
                    self.i += 2
                    while self.peek()[1] == ',':
                        self.eat(',')
                        if self.peek()[0] == 'word':
                            extra = self.eat()[1]
                            cls_scope.members[extra] = ('field', tname)
                            self.file.scope.members.setdefault(extra, ('field', tname))
                    if self.peek()[1] == ';':
                        self.eat(';')
                    continue
                self.i += 1
            if self.peek()[1] == '}':
                self.eat('}')

        if self.peek()[1] == '[':
            self.parse_attribute_block(cls_scope)

        if self.peek()[1] == ';':
            self.eat(';')

    def parse_enum(self, parent_scope):
        self.eat('enum')
        name_tok = self.eat(kind='word')
        if not name_tok:
            return
        ename = name_tok[1]
        if self.peek()[1] == '(':
            self.skip_balanced('(', ')')
        vals = []
        if self.peek()[1] == '{':
            self.eat('{')
            while not self.at_end() and self.peek()[1] != '}':
                tok = self.peek()
                if tok[0] in ('word', 'opword', 'number'):
                    vals.append(tok[1])
                self.i += 1
            if self.peek()[1] == '}':
                self.eat('}')
        if self.peek()[1] == ';':
            self.eat(';')
        parent_scope.members[ename] = ('enum', vals)

    def parse_info(self, parent_scope):
        self.eat('info')
        if self.peek()[1] == '<<':
            self.skip_balanced('<<', '>>')
        vals = []
        if self.peek()[1] == '{':
            self.eat('{')
            while not self.at_end() and self.peek()[1] != '}':
                tok = self.peek()
                if tok[0] in ('word', 'opword'):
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
        for v in vals:
            parent_scope.members[v] = ('info-value', (vals, params))
        if self.peek()[1] == '{':
            self.skip_balanced('{', '}')
        elif self.peek()[1] == ';':
            self.eat(';')

    def parse_proc(self, kw, parent_scope):
        self.eat(kw)
        if self.peek()[1] == '<':
            self.skip_balanced('<', '>')

        # Unnamed procedure: proc (Person &person, Cloth &cloth, out char size);
        if self.peek()[1] == '(':
            params = self.parse_params()
            self.unnamed_procs.append(params)
            for ftype, pname, _ in params:
                if pname:
                    parent_scope.members[pname] = ('anon-param', ftype)
            if self.peek()[1] == '[':
                self.parse_attribute_block(parent_scope)
            if self.peek()[1] == '{':
                self.skip_balanced('{', '}')
            elif self.peek()[1] == ';':
                self.eat(';')
            return

        # Commented unnamed proc: proc <<prc>>(...)
        if self.peek()[1] == '<<':
            self.skip_balanced('<<', '>>')
            params = self.parse_params()
            self.unnamed_procs.append(params)
            for ftype, pname, _ in params:
                if pname:
                    parent_scope.members[pname] = ('anon-param', ftype)
            if self.peek()[1] == '{':
                self.skip_balanced('{', '}')
            elif self.peek()[1] == ';':
                self.eat(';')
            return

        name_tok = self.eat() if self.is_word_like(self.peek()) else None
        if not name_tok:
            return
        pname = name_tok[1]

        # Qualified proc definition: proc human::implant(plant what)
        target_scope = parent_scope
        # In parse_proc() when handling '::':
        if self.peek()[1] == '::':
            self.eat('::')
            _, owner_entry = parent_scope.resolve(pname)
            if owner_entry and isinstance(owner_entry[1], Scope):
                target_scope = owner_entry[1]
            elif owner_entry and owner_entry[0] == 'instance':
                _, cls_entry = parent_scope.resolve(owner_entry[1])
                if cls_entry and isinstance(cls_entry[1], Scope):
                    target_scope = cls_entry[1]
            if self.is_word_like(self.peek()):
                pname = self.eat()[1]


        if self.peek()[1] == '<':
            self.skip_balanced('<', '>')

        proc_scope = Scope(pname, 'proc', target_scope)
        params = self.parse_params()
        for ftype, param_name, _ in params:
            if param_name:
                proc_scope.members[param_name] = ('field', ftype)

        entry_kind = 'class' if kw == 'event' else 'proc'
        target_scope.members[pname] = (entry_kind, proc_scope if kw == 'event' else (params, proc_scope))
        # Also expose class methods by name for dot/application lookup
        if target_scope.kind == 'class':
            self.file.scope.members.setdefault(pname, ('proc', (params, proc_scope)))

        if self.peek()[1] == '[':
            self.parse_attribute_block(proc_scope)

        if self.peek()[1] == '{':
            self.eat('{')
            self.parse_decls(proc_scope, stop_tok='}')
            if self.peek()[1] == '}':
                self.eat('}')
        elif self.peek()[1] == ';':
            self.eat(';')

    def parse_communicator(self, parent_scope):
        self.eat('communicator')
        name_tok = self.eat(kind='word')
        if not name_tok:
            return
        sc = Scope(name_tok[1], 'communication', parent_scope)
        self.file.project.communicators[name_tok[1]] = sc
        parent_scope.members[name_tok[1]] = ('communicator', sc)
        if self.peek()[1] == '{':
            self.eat('{')
            self.parse_decls(sc, stop_tok='}')
            if self.peek()[1] == '}':
                self.eat('}')
        if self.peek()[1] == ';':
            self.eat(';')

    def parse_params(self):
        params = []
        if self.peek()[1] != '(':
            return params
        self.eat('(')
        while not self.at_end() and self.peek()[1] != ')':
            is_out = False
            if self.peek()[1] in ('out', 'local'):
                is_out = True
                self.eat()

            tname = None
            if self.peek()[0] == 'word':
                tname = self.eat()[1]

            if self.peek()[1] == '&':
                self.eat('&')

            pname = None
            if self.peek()[0] == 'word' and self.peek()[1] not in (',', ')'):
                pname = self.eat()[1]

            if self.peek()[1] in ('...', '..'):
                self.eat()

            if tname:
                params.append((tname, pname, is_out))

            if self.peek()[1] == ',':
                self.eat(',')
            elif self.peek()[1] != ')':
                self.i += 1

        if self.peek()[1] == ')':
            self.eat(')')
        return params

    def expect_sentence_separator(self, context_tok):
        """Enforce Section 2.16: 'action, association, association..;' requires ',' or ';' between clauses."""
        if self.at_end():
            return
        nxt = self.peek()
        # Allowed tokens immediately following a complete action or association clause
        valid_next = {
            ',', ';', ')', ']', '}', '=>', '+', '-', '*', '/',
            '==', '!=', '<', '>', '<=', '>=', '&&', '||',
            '=', ':=', '=:', '.', '::', '@', '@@', '..'
        }
        if nxt[1] not in valid_next and nxt[0] not in ('opword',):
            self.err( f'missing "," or ";" before "{nxt[1]}" in sentence (expected "action, association, ...")',   nxt  )
     
    def _extract_embedded_text(self, raw_tok):
        if raw_tok.startswith('<<<') and raw_tok.endswith('>>>'):
            return raw_tok[3:-3].strip('\r\n')
        nl = raw_tok.find('\n')
        if nl != -1:
            body = raw_tok[nl + 1:]
            last_nl = body.rfind('\n')
            return body[:last_nl] if last_nl != -1 else ''
        return raw_tok



    # ---------- Pass 2: Semantic Verification & Reference Checking ----------
    def read_dot_path(self):
        """Consume a.b.c and return list of segment names."""
        parts = [self.eat()[1]]
        while self.peek()[1] == '.' and self.peek(1)[0] == 'word':
            self.eat('.')
            parts.append(self.eat()[1])
        return parts

    def _resolve_text_argument(self, val):
        if not val:
            return None
        if val.startswith(('"', '“')) and len(val) >= 2:
            return val[1:-1]
        _, entry = self.cur_scope.resolve(val)
        if entry and entry[0] == 'text-const':
            return entry[1]
        return None


    def verify(self):
        self.i = 0
        self.cur_scope = self.file.scope
        self.scope_stack = []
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

            # Imperative (#) or Indicative (^) mood prefix
            is_imperative = False
            if w in ('#', '^'):
                is_imperative = (w == '#')
                self.eat()
                tok = self.peek()
                w = tok[1]

            if not self.is_word_like(tok):
                self.eat()
                continue

            # Enter namespace blocks so statements inside are verified!
            if w == 'namespace':
                self.eat('namespace')
                ns_name = self.eat()[1] if self.peek()[0] == 'word' else '<anon_ns>'
                if self.peek()[1] == '{':
                    self.eat('{')
                    _, ns_entry = self.cur_scope.resolve(ns_name)
                    if ns_entry and isinstance(ns_entry[1], Scope):
                        self.scope_stack.append(self.cur_scope)
                        self.cur_scope = ns_entry[1]
                continue

            # Skip declarations (already processed in Pass 1) — NO 'namespace' here!
            if w in ('class', 'struct', 'union', 'enum', 'info', 'proc',
                'func', 'event', 'rule', 'communicator', 'extern', 'text') or w in LEXICAL_KEYWORDS:
                self.skip_declaration()
                continue

            # Skip _reader := ... / _writer := ... header assignments
            if w in ('_reader', '_writer') and self.peek(1)[1] == ':=':
                self.eat()
                self.eat(':=')
                if self.peek()[0] == 'word':
                    self.eat()
                if self.peek()[1] == ';':
                    self.eat(';')
                continue

            # Resolve potentially dot-qualified path (e.g., stdlib.Person, file.ns.proc)
            path = self.read_dot_path()
            full_name = '.'.join(path)
            s, entry = self.cur_scope.resolve_path(path)

            # Skip template argument lists like row<tree>
            if self.peek()[1] == '<':
                self.skip_balanced('<', '>')

            # Skip plurality suffix '..'
            if self.peek()[1] == '..':
                self.eat('..')

            # Skip instance declarations: TypeName [&] InstanceName [, InstanceName2] [ [...] ];
            if s is not None and entry[0] in ('class', 'struct', 'union', 'enum'):
                if self.peek()[1] == '&' and self.peek(1)[0] == 'word':
                    self.eat('&')
                if self.peek()[0] == 'word':
                    self.eat()  # InstanceName
                    while self.peek()[1] == ',':
                        self.eat(',')
                        if self.peek()[1] == '&':
                            self.eat('&')
                        if self.peek()[0] == 'word':
                            self.eat()
                    if self.peek()[1] == '[':
                        self.skip_balanced('[', ']')
                    if self.peek()[1] == ';':
                        self.eat(';')
                    continue

            # 1. Object/Instance constraint or application: Peter . { name = "Peter"; ... }
            if self.peek()[1] == '.' and self.peek(1)[1] == '{':
                self.eat('.')
                self.eat('{')
                if s is None:
                    self.err(f'"{full_name}" not declared before application', tok)
                    self.skip_balanced_inner('{', '}')
                elif entry[0] in ('instance', 'class'):
                    cls_name = entry[1] if entry[0] == 'instance' else path[-1]
                    _, cls_entry = self.cur_scope.resolve(cls_name)
                    cls_scope = cls_entry[1] if cls_entry and isinstance(cls_entry[1], Scope) else None
                    if cls_scope:
                        self.verify_block(cls_scope)
                    else:
                        self.skip_balanced_inner('{', '}')
                else:
                    self.skip_balanced_inner('{', '}')
                continue

                        # 2. Application block or call via :: (e.g., obj::{ ii = 4; } or I::work()@start, was;)
            if self.peek()[1] == '::':
                self.eat('::')
                if s is None:
                    self.warn(f'"{full_name}" not declared before "::"', tok)
                if self.peek()[1] == '{':
                    self.eat('{')
                    self.skip_balanced_inner('{', '}')
                elif self.is_word_like(self.peek()):
                    m_tok = self.eat()
                    if self.peek()[1] == '..':
                        self.eat('..')
                    if self.peek()[1] == '(':
                        self.eat('(')
                        self.collect_call_args()
                    if self.peek()[1] == '@':
                        self.verify_association_chain()
                    else:
                        self.expect_sentence_separator(m_tok)
                continue

            # 2b. Sentence-initial implicit application: I work()@start, was, during(rainfall);
            if s is not None and entry[0] in ('instance', 'class') and self.peek()[0] == 'word' and self.peek(1)[1] == '(':
                m_tok = self.eat()
                self.eat('(')
                self.collect_call_args()
                if self.peek()[1] == '@':
                    self.verify_association_chain()
                else:
                    self.expect_sentence_separator(m_tok)
                continue


            # 3. Parameter qualifier @@ (e.g., i@@p(13, 12.5) or object@@owner(State))
            if self.peek()[1] == '@@':
                self.eat('@@')
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'"{full_name}" qualifier not declared', tok)
                continue

            # 4. Type-qualified association: Person(Mike)@[cloth(Shirt), size('L')]
            if self.peek()[1] == '(' and self.is_followed_by_at():
                self.verify_typed_association(full_name, tok, s, entry)
                continue

            # 4b. Causal relation: cause() => effect(); (Spec 2.4, p. 9)
            if self.is_followed_by_causal():
                if self.peek()[1] == '(':
                    self.eat('(')
                    self.collect_call_args()
                    self.eat('=>')
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'causal initiator "{full_name}" not declared', tok)
                eff_tok = self.peek()
                if not self.is_word_like(eff_tok):
                    self.err('expected effect event/procedure after "=>"', eff_tok)
                    continue
                eff_path = self.read_dot_path()
                eff_name = '.'.join(eff_path)
                eff_s, _ = self.cur_scope.resolve_path(eff_path)
                if eff_s is None and eff_name not in BUILTIN_KEYWORDS:
                    self.warn(f'causal effect "{eff_name}" not declared', eff_tok)
                if self.peek()[1] == '(':
                    self.eat('(')
                    self.collect_call_args()
                self.info.append(('causal', f'{full_name} => {eff_name}', 'OK'))
                self.ast.append(ASTNode('CausalRelation', line=tok[3], col=tok[4], cause=full_name, effect=eff_name))
                self.expect_sentence_separator(eff_tok)
                continue
            
                # 5. Procedure / Info / Attribute constraint call: measureClothSize(...), during(...), owner(State)
                if self.peek()[1] == '(':
                    self.verify_call(full_name, tok, s, entry, is_imperative=is_imperative)
                # If followed by .member (e.g., beautify().beautification), skip member access on call result
                while self.peek()[1] == '.' and self.peek(1)[0] == 'word':
                     self.eat('.')
                     self.eat()
                continue
 
                # 6. Info adjective/adverb prefix: green grass / from row<tree>
                if s and entry[0] == 'info-value':
                    if self.peek()[0] == 'word':
                        target = self.peek()[1]
                        self.info.append(('info', f'{full_name} {target}', 'OK'))
                continue

            # 6b. Causal relation: cause() => effect(); (Spec 2.4, p. 9)
            if self.peek()[1] == '=>':
                self.eat('=>')
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'causal initiator "{full_name}" not declared', tok)
                eff_tok = self.peek()
                if not self.is_word_like(eff_tok):
                    self.err('expected effect event/procedure after "=>"', eff_tok)
                    continue
                eff_path = self.read_dot_path()
                eff_name = '.'.join(eff_path)
                eff_s, _ = self.cur_scope.resolve_path(eff_path)
                if eff_s is None and eff_name not in BUILTIN_KEYWORDS:
                    self.warn(f'causal effect "{eff_name}" not declared', eff_tok)
                if self.peek()[1] == '(':
                    self.eat('(')
                    self.collect_call_args()
                self.info.append(('causal', f'{full_name} => {eff_name}', 'OK'))
                self.ast.append(ASTNode('CausalRelation', line=tok[3], col=tok[4], cause=full_name, effect=eff_name))
                self.expect_sentence_separator(eff_tok)
                continue

            # 6c. Passive voice: cup + Bob::put(table, @); (Spec 2.13, p. 21 & 3.4, p. 32)
            if self.peek()[1] == '+' and self.peek(1)[0] == 'word' and (
                self.peek(2)[1] == '::' or self.peek(2)[1] == '('
            ):
                self.eat('+')
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'passive subject "{full_name}" not declared', tok)
                agent_tok = self.eat()
                agent_name = agent_tok[1]
                verb_name = agent_name
                if self.peek()[1] == '::':
                    self.eat('::')
                    if self.is_word_like(self.peek()):
                        verb_name = self.eat()[1]
                # Skip optional tense/member suffix like ._w
                while self.peek()[1] == '.' and self.peek(1)[0] == 'word':
                    self.eat('.')
                    self.eat()
                has_at_ref = False
                if self.peek()[1] == '(':
                    self.eat('(')
                    # Check if '@' appears inside the passive verb's parameter list
                    save_i = self.i
                    depth = 1
                    while not self.at_end() and depth > 0:
                        v = self.peek()[1]
                        if v == '(':
                            depth += 1
                        elif v == ')':
                            depth -= 1
                        elif v == '@' and depth == 1:
                            has_at_ref = True
                        self.eat()
                    self.i = save_i
                    self.collect_call_args()
                if not has_at_ref:
                    self.warn(
                        f'passive construction "{full_name} + {agent_name}::{verb_name}(...)" is missing "@" back-reference',
                        agent_tok
                    )
                self.info.append(('passive', f'{full_name} + {agent_name}::{verb_name}', 'OK'))
                self.ast.append(ASTNode(
                    'PassiveSentence', line=tok[3], col=tok[4],
                    patient=full_name, agent=agent_name, verb=verb_name, has_at_ref=has_at_ref
                ))
                if self.peek()[1] == '@':
                    self.verify_association_chain()
                else:
                    self.expect_sentence_separator(agent_tok)
                continue


            # 7. Direct association chain: Peter @ Shirt; or name @ clothSize;
            if self.peek()[1] == '@':
                if s is None and full_name not in BUILTIN_KEYWORDS:
                    self.warn(f'"{full_name}" used in association but not declared', tok)
                self.verify_association_chain()
                continue

            # 8. General identifier usage check
            if s is None and full_name not in BUILTIN_KEYWORDS:
                self.warn(f'"{full_name}" used but not declared', tok)

            # Run implicit lexers on any `text` constants not explicitly passed to a named lexer
            engine = GrammarEngine(self.file.scope)
            for name, entry in list(self.file.scope.members.items()):
                if isinstance(entry, tuple) and entry[0] == 'text-const' and name not in self.explicitly_lexed_texts:
                    lexer_name, parse_node = engine.try_implicit_lexers(entry[1])
                    if lexer_name and parse_node:
                        self.info.append(('implicit-lexer', f'{lexer_name}({name})', parse_node.to_dict()))
                        self.ast.append(ASTNode('ImplicitLexerMatch', name=name, lexer=lexer_name, tree=parse_node.to_dict()))


    def is_followed_by_at(self):
        save = self.i
        self.skip_balanced('(', ')')
        res = (self.peek()[1] == '@')
        self.i = save
        return res

    def is_followed_by_causal(self):        # <-- 4 spaces (same level as verify and is_followed_by_at)
        if self.peek()[1] == '=>':
            return True
        if self.peek()[1] == '(':
            save = self.i
            self.skip_balanced('(', ')')
            res = (self.peek()[1] == '=>')
            self.i = save
            return res
        return False    

    def verify_typed_association(self, type_name, tok, scope_found, entry):
        """Verify Person(Mike)@[cloth(Shirt), size('L')] or then(event@[...])."""
        if not scope_found or entry[0] not in ('class', 'proc', 'info-value', 'field'):
            self.warn(f'"{type_name}" is not a declared class/event in association', tok)

        self.eat('(')
        args = self.collect_call_args()
        for arg_val, arg_tok in args:
            atype = self.infer_type(arg_val)
            if scope_found and entry[0] == 'class' and not compatible(atype, type_name):
                self.err(f'{type_name}({arg_val}): expected {type_name}, got {atype}', arg_tok)

        self.verify_association_chain()
   
    def verify_association_chain(self):
        """Verify @ target or @[ target1, target2 ] after an entity."""
        last_tok = self.peek()  # <-- Add this line
        while self.peek()[1] == '@':
            self.eat('@')
            if self.peek()[1] == '[':
                self.eat('[')
                while not self.at_end() and self.peek()[1] != ']':
                    if self.peek()[0] == 'word':
                        self.verify_assoc_item()
                    else:
                        self.eat()
                if self.peek()[1] == ']':
                    self.eat(']')
            elif self.peek()[0] == 'word':
                self.verify_assoc_item()
        self.info.append(('assoc', 'OK', 'OK'))
        self.expect_sentence_separator(last_tok)

    def verify_assoc_item(self):
        item_tok = self.eat()
        iname = item_tok[1]
        if iname in BUILTIN_KEYWORDS:
            return
        s, entry = self.cur_scope.resolve(iname)

        if self.peek()[1] == '(':
            self.eat('(')
            args = self.collect_call_args()
            if not s:
                self.warn(f'"{iname}" in association not declared', item_tok)
            elif entry[0] == 'anon-param':
                expected_type = entry[1]
                for arg_val, arg_tok in args:
                    atype = self.infer_type(arg_val)
                    if not compatible(atype, expected_type):
                        self.err(
                            f'assoc "{iname}({arg_val})": type {atype} incompatible with {expected_type}',
                            arg_tok
                        )
            # Check chained dot member access on call result, e.g., beautify().beautification
            while self.peek()[1] == '.' and self.peek(1)[0] == 'word':
                self.eat('.')
                member_tok = self.eat()
                mname = member_tok[1]
                proc_scope = entry[1][1] if (s and entry[0] == 'proc' and isinstance(entry[1], tuple)) else None
                if proc_scope and mname not in proc_scope.members:
                    self.warn(f'"{mname}" is not a parameter/member of "{iname}"', member_tok)
        else:
            if not s:
                self.warn(f'"{iname}" used in association but not declared', item_tok)

    def collect_call_args(self):
        """Assumes '(' was already eaten. Consumes until matching ')' and returns [(val, tok), ...]."""
        args = []
        depth = 1
        got_arg_for_slot = False
        while not self.at_end() and depth > 0:
            tok = self.peek()
            if tok[1] == '(':
                depth += 1
            elif tok[1] == ')':
                depth -= 1
                if depth == 0:
                    self.eat(')')
                    break
            elif tok[1] == '<' and depth == 1:
                self.skip_balanced('<', '>')
                continue
            elif tok[1] == '[' and depth == 1:
                self.skip_balanced('[', ']')
                continue
            elif tok[1] == ',' and depth == 1:
                if not got_arg_for_slot:
                    args.append((None, tok))
                got_arg_for_slot = False
            elif (tok[0] in ('word', 'number', 'string', 'char') or tok[1] == '@') and depth == 1 and not got_arg_for_slot:
                args.append((tok[1], tok))
                got_arg_for_slot = True

            self.eat()
        return args

    def verify_call(self, name, name_tok, s, entry, is_imperative=False):
        self.eat('(')
        actuals = self.collect_call_args()

        if not s:
            self.warn(f'{name}: called but not declared', name_tok)
            return

        kind = entry[0]

        if kind == 'lexical-rule' and entry[1].kind == 'lexer':
            lexer_rule = entry[1]
        if not actuals:
             self.err(f'lexer "{name}" requires an input text argument', name_tok)
             return
        arg_val, arg_tok = actuals[0]
        input_text = self._resolve_text_argument(arg_val)
        if input_text is None:
             self.warn(f'lexer "{name}": argument "{arg_val}" is not a text constant or string', arg_tok)
             return
        engine = GrammarEngine(self.cur_scope)
        ok, res = engine.parse_with_lexer(lexer_rule, input_text)
        if ok:
             self.info.append(('lexer-exec', f'{name}({arg_val})', res.to_dict()))
        else:
             self.err(res, arg_tok)
        self.expect_sentence_separator(name_tok)
        return


        # Allow calls on procedures, info predicates (after, during), attributes/fields (owner(State)), and classes
        if kind in ('class', 'info-value', 'field', 'anon-param'):
            self.info.append((kind, f'{name}({len(actuals)})', 'OK'))
            return

        if kind != 'proc':
            self.warn(f'{name}: called but not a procedure', name_tok)
            return

        formals = entry[1][0] if isinstance(entry[1], tuple) else (entry[1] or [])

        if is_imperative and any(val is None for val, _ in actuals):
            self.err(f'#{name}: imperative call cannot omit parameters', name_tok)

        if len(actuals) > len(formals):
            self.err(f'{name}: {len(actuals)} actuals > {len(formals)} formals', name_tok)
            return
        if is_imperative and len(actuals) < len(formals):
            self.err(f'#{name}: imperative call requires all {len(formals)} parameters', name_tok)
            return

        for idx, (value, tok) in enumerate(actuals):
            if value is None:
                continue
            ftype, _, _ = formals[idx]
            atype = self.infer_type(value)
            if not compatible(atype, ftype):
                self.err(f'{name}: arg {idx+1} type {atype} vs formal {ftype}', tok)

        self.info.append(('call', f'{name}({len(actuals)})', 'OK'))
        self.expect_sentence_separator(name_tok)  # <-- Use name_tok instead of last_tok
        # At the end of verify_call() in module.py:
        self.info.append(('call', f'{name}({len(actuals)})', 'OK'))
        if self.peek()[1] == '@':
            self.verify_association_chain()
        else:
            self.expect_sentence_separator(name_tok)

    def verify_block(self, cls_scope):
        """Assumes '.{' was already eaten. Validates field assignments inside Peter.{ ... }."""
        depth = 1
        while not self.at_end() and depth > 0:
            tok = self.peek()
            if tok[1] == '{':
                depth += 1
            elif tok[1] == '}':
                depth -= 1
                if depth == 0:
                    self.eat('}')
                    break
            elif tok[0] == 'word' and depth == 1:
                mname = tok[1]
                if self.peek(1)[1] in ('=', ':=') and self.peek(2)[0] in ('word', 'number', 'string', 'char'):
                    s, kind = cls_scope.resolve(mname)
                    val = self.peek(2)[1]
                    if s and kind[0] == 'field':
                        ftype = kind[1]
                        atype = self.infer_type(val)
                        if not compatible(atype, ftype):
                            self.err(f'{mname}: value type {atype} vs field type {ftype}', tok)
                        else:
                            self.info.append(('app-set', f'{mname} = {val}', 'OK'))
                    else:
                        self.warn(f'{mname}: not a member of {cls_scope.name}', tok)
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

    def skip_declaration(self):
        kw = self.eat()[1]
        if kw == 'lexer' and self.peek()[1] == 'implicit':
            self.eat('implicit')
        if self.peek()[1] == '<':
            self.skip_balanced('<', '>')
        if self.peek()[1] == '<<':
            self.skip_balanced('<<', '>>')
        if kw == 'info' and self.peek()[1] == '{':
            self.skip_balanced('{', '}')
        elif self.is_word_like(self.peek()):
            self.eat()
            if self.peek()[1] == '::':
                self.eat('::')
                if self.is_word_like(self.peek()):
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
        elif self.peek()[0] == 'word' and kw == 'class':
            # Typedef style: class age Time.years;
            self.eat()
            while self.peek()[1] == '.':
                self.eat('.')
                if self.peek()[0] == 'word':
                    self.eat()
        if self.peek()[1] == '(':
            self.skip_balanced('(', ')')
        if self.peek()[1] == '[':
            self.skip_balanced('[', ']')
        if self.peek()[1] == '{':
            self.skip_balanced('{', '}')
        if self.peek()[1] == '[':
            self.skip_balanced('[', ']')
        if self.peek()[1] == ';':
            self.eat(';')

    def infer_type(self, value):
        if value is None:
            return None
        s, kind = self.cur_scope.resolve(value)
        if s and kind[0] in ('instance', 'anon-param'):
            return kind[1]
        if value.replace('.', '', 1).isdigit():
            return 'float' if '.' in value else 'int'
        if value.startswith(('"', '“')):
            return 'string'
        if value.startswith(("'", '‘')):
            return 'char'
        return None

    def err(self, msg, tok=None):
        tok = tok or self.peek()
        self.errors.append((tok[3], tok[4], msg))

    def warn(self, msg, tok=None):
        tok = tok or self.peek()
        self.warnings.append((tok[3], tok[4], msg))
