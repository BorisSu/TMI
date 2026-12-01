from scopes import Scope
from types_ import compatible


class Module:
    def __init__(self, name, library):
        self.name         = name
        self.library      = library
        self.reader       = self.writer = None
        self.scope        = Scope(name, 'module', library.scope)
        self.reader_scope = None


class ModuleParser:
    def __init__(self, tokens, module):
        self.t        = tokens
        self.i        = 0
        self.mod      = module
        self.errors   = []
        self.warnings = []
        self.info     = []

    # ---------- базовые ----------
    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if 0 <= j < len(self.t) else (None, None, None)

    def at_end(self):
        return self.i >= len(self.t)

    def eat(self, val=None, kind=None):
        if self.at_end():
            self.err(f'unexpected end (expected {val or kind})')
            return None
        tok = self.peek()
        if val is not None and tok[1] != val:
            self.err(f'expected {val!r}, got {tok[1]!r}')
            return None
        if kind is not None and tok[0] != kind:
            self.err(f'expected {kind}, got {tok[1]!r}')
            return None
        self.i += 1
        return tok

    def skip_to(self, stops):
        while self.i < len(self.t) and self.peek()[1] not in stops:
            self.i += 1

    # ---------- главное ----------
    def parse(self):
        while self.i < len(self.t) and self.peek()[1] in ('_reader', '_writer'):
            n = self.eat()[1]; self.eat(':=')
            v = self.eat(kind='word')
            if v:
                setattr(self.mod, n, v[1])
                if n == '_reader':
                    comm = self.mod.library.communicators.get(v[1])
                    if comm:
                        self.mod.reader_scope = comm
                        self.info.append(('reader', v[1], 'known communicator'))
                    else:
                        self.warn(f'_reader := {v[1]}: unknown communicator')
        self.parse_decls()
        self.verify()
    def parse_decls(self):
        while self.i < len(self.t):
            kw = self.peek()[1]

            if kw == 'class':
                self.eat('class')
                name_tok = self.eat(kind='word')
                if not name_tok:
                    continue
                self.mod.scope.members[name_tok[1]] = ('class', None)
                if self.peek()[1] == '{':
                    self.skip_to(('}'))
                    if self.peek()[1] == '}':
                        self.eat('}')

            elif kw == 'enum':
                self.eat('enum')
                name_tok = self.eat(kind='word')
                if not name_tok:
                    continue
                self.mod.scope.members[name_tok[1]] = ('enum', None)
                if self.peek()[1] == '{':
                    self.skip_to(('}'))
                    if self.peek()[1] == '}':
                        self.eat('}')

            elif kw == 'info':
                self.eat('info')
                self.skip_to(('('))
                if self.peek()[1] == '(':
                    self.skip_to((')'))
                    if self.peek()[1] == ')':
                        self.eat(')')

            elif kw in ('proc', 'func', 'event'):
                self.eat(kw)
                if self.peek()[1] == '(':
                    # безымянная процедура — пропустить до ;
                    self.skip_to((';',))
                    if self.peek()[1] == ';':
                        self.eat(';')
                    continue
                if self.peek()[1] == '<<':
                    self.skip_to(('>>',))
                    if self.peek()[1] == '>>':
                        self.eat()
                name_tok = self.eat(kind='word')
                if not name_tok:
                    continue
                self.mod.scope.members[name_tok[1]] = ('proc', None)
                if self.peek()[1] == '(':
                    self.skip_to((')'))
                    if self.peek()[1] == ')':
                        self.eat(')')

            elif kw == 'extern':
                self.eat('extern')
                if self.peek()[0] == 'word':
                    self.eat()      # тип
                if self.peek()[0] == 'word':
                    self.eat()      # имя
                if self.peek()[1] == ';':
                    self.eat(';')

            else:
                if self.peek(0)[0] == 'word' and self.peek(1)[0] == 'word':
                    tname = self.peek()[1]
                    iname = self.peek(1)[1]
                    if self.mod.scope.resolve(tname)[0]:
                        self.mod.scope.members[iname] = ('instance', tname)
                    self.i += 2
                    if self.peek()[1] == ';':
                        self.eat(';')
                    continue
                self.eat()

    def verify(self):
        self.i = 0
        while self.i < len(self.t):
            tok = self.peek()
            if tok[0] != 'word':
                self.eat(); continue
            w = tok[1]

            # --- пропустить объявления, их тела не проверяем как использования ---
            if w in ('class', 'enum', 'info', 'proc', 'func', 'event',
                     'communicator', 'extern'):
                self.eat()                                # ключевое слово
                if self.peek()[0] == 'word':
                    self.eat()                            # имя
                if self.peek()[1] == ':':                 # базовый класс
                    self.eat(':')
                    if self.peek()[0] == 'word':
                        self.eat()
                if self.peek()[1] == '(':                 # параметры
                    self.skip_to((')'))
                    if self.peek()[1] == ')':
                        self.eat(')')
                if self.peek()[1] == '{':                 # тело
                    self.skip_to(('}'))
                    if self.peek()[1] == '}':
                        self.eat('}')
                if self.peek()[1] in (';', '};'):         # завершение
                    self.eat()
                continue

            # --- application: name . { ... } ---
            if self.peek(1)[1] == '.' and self.peek(2)[1] == '{':
                s, kind = self.mod.scope.resolve(w)
                if s is None:
                    self.err(f'"{w}" not declared before application', tok)
                elif isinstance(kind, tuple) and kind[0] == 'instance':
                    cls_entry = self.mod.library.scope.members.get(kind[1], (None, None))
                    cls_scope = cls_entry[1] if isinstance(cls_entry, tuple) else None
                    if cls_scope:
                        app = Scope(w, 'application', cls_scope)
                        self.mod.scope.members[w] = ('application', app)
                        self.eat(); self.eat('.'); self.eat('{')
                        self.verify_block(app)
                        continue
                self.eat(); continue

                            # --- вызов или ассоциация с параметром: word(…)@ ---
            if self.peek(1)[1] == '(':
                save = self.i
                self.eat()
                self.eat('(')
                self.skip_to((')'))
                if self.peek()[1] == ')':
                    self.eat(')')
                is_assoc = self.peek()[1] == '@'
                self.i = save

                if is_assoc:
                    self.eat()
                    self.eat('(')
                    self.skip_to((')'))
                    if self.peek()[1] == ')':
                        self.eat(')')
                    self.eat('@')
                    if self.peek()[1] == '[':
                        self.eat('[')
                        depth = 1
                        while self.i < len(self.t) and depth > 0:
                            t = self.peek()
                            if t[1] == '[': depth += 1
                            elif t[1] == ']': depth -= 1
                            elif t[0] == 'word' and depth == 1:
                                self.eat()
                                if self.peek()[1] == '(':
                                    self.skip_to((')'))
                                    if self.peek()[1] == ')':
                                        self.eat(')')
                                continue
                            self.eat()
                        if self.peek()[1] == ']':
                            self.eat(']')
                    else:
                        if self.peek()[0] == 'word':
                            self.eat()
                            if self.peek()[1] == '(':
                                self.skip_to((')'))
                                if self.peek()[1] == ')':
                                    self.eat(')')
                    self.info.append(('assoc', 'OK', 'OK'))
                    continue
                else:
                    self.verify_call(w)
                    continue

            # --- info: green grass ---
            s, kind = self.mod.scope.resolve(w)
            if s and isinstance(kind, tuple) and kind[0] == 'info-value' and self.peek(1)[0] == 'word':
                target = self.peek(1)[1]
                self.info.append(('info', f'{w} {target}', 'OK'))
                self.eat(); self.eat(); continue

            # --- association: a @ b  или  a @ b(c)  или  a @[ b(c), d(e) ] ---

####
            if self.peek(1)[1] == '@':
                self.eat()                       # левое имя
                while self.peek()[1] == '@':
                    self.eat('@')
                    if self.peek()[1] == '[':
                        self.eat('[')
                        depth = 1
                        while self.i < len(self.t) and depth > 0:
                            t = self.peek()
                            if t[1] == '[': depth += 1
                            elif t[1] == ']': depth -= 1
                            elif t[0] == 'word' and depth == 1:
                                self.eat()
                                if self.peek()[1] == '(':
                                    self.skip_to((')'))
                                    if self.peek()[1] == ')':
                                        self.eat(')')
                                continue
                            self.eat()
                        if self.peek()[1] == ']':
                            self.eat(']')
                    else:
                        if self.peek()[0] == 'word':
                            self.eat()
                            if self.peek()[1] == '(':
                                self.skip_to((')'))
                                if self.peek()[1] == ')':
                                    self.eat(')')
                self.info.append(('assoc', 'OK', 'OK'))
                continue
##


            # --- необъявленное имя ---
            if s is None and w not in ('if', 'else', 'while', 'for', 'switch', 'return',
                                       'class', 'proc', 'func', 'enum', 'info', 'heap',
                                       'rule', 'text', 'extern', 'true', 'false',
                                       '_reader', '_writer', '_read', '_write'):
                self.warn(f'"{w}" used but not declared', tok)
            self.eat()

    def verify_call(self, name):
        name_tok = self.peek()
        self.eat()
        self.eat('(')
        actuals = []
        depth = 1
        iterations = 0
        while self.i < len(self.t) and depth > 0 and iterations < 100000:
            iterations += 1
            tok = self.peek()
            if tok[1] == '(':
                depth += 1
            elif tok[1] == ')':
                depth -= 1
            elif tok[0] in ('word', 'number', 'string', 'char') and depth == 1:
                actuals.append((tok[1], tok))
            self.eat()

        entry = self.mod.scope.resolve(name)
        if not entry[0]:
            self.warn(f'{name}: called but not declared', name_tok)
            return
        s, kind = entry
        if not (isinstance(kind, tuple) and kind[0] == 'proc'):
            self.warn(f'{name}: called but not a procedure', name_tok)
            return
        formals = kind[1] or []
        if len(actuals) < len(formals):
            self.warn(f'{name}: {len(actuals)} actuals < {len(formals)} formals', name_tok)
            return
        if len(actuals) > len(formals):
            self.err(f'{name}: {len(actuals)} actuals > {len(formals)} formals', name_tok)
            return
        for i, (ftype, fname, is_out) in enumerate(formals):
            value, tok = actuals[i]
            atype = self.infer_type(value)
            if not compatible(atype, ftype):
                self.err(f'{name}: arg {i+1} type {atype} vs formal {ftype}', tok)
        self.info.append(('call', f'{name}({len(actuals)})', 'OK'))

    def infer_type(self, value):
        s, kind = self.mod.scope.resolve(value)
        if s and isinstance(kind, tuple) and kind[0] == 'instance':
            return kind[1]
        if value.isdigit():
            return 'int'
        if value.startswith('"'):
            return 'string'
        if value.startswith("'"):
            return 'char'
        return None

    def verify_block(self, app_scope):
        depth = 1
        while self.i < len(self.t) and depth > 0:
            tok = self.peek()
            if tok[1] == '{':
                depth += 1
            elif tok[1] == '}':
                depth -= 1
            elif tok[0] == 'word' and depth == 1:
                if self.peek(1)[1] == '=' and self.peek(2)[0] in ('word', 'number', 'string', 'char'):
                    mname = tok[1]
                    s, kind = app_scope.resolve(mname)
                    if s and isinstance(kind, tuple) and kind[0] == 'field':
                        ftype = kind[1]
                        val = self.peek(2)[1]
                        atype = self.infer_type(val)
                        if not compatible(atype, ftype):
                            self.warn(f'{mname}: value type {atype} vs field type {ftype}')
                        self.info.append(('app-set', f'{mname} = {val}', 'OK'))
                    else:
                        self.warn(f'{mname}: not a member of application')
                    self.eat(); self.eat(); self.eat(); continue
                s, kind = app_scope.resolve(tok[1])
                if s:
                    self.info.append(('app-member', tok[1], 'OK'))
                else:
                    self.warn(f'"{tok[1]}" not a member of application')
            self.eat()

    def err(self, msg, tok=None):
        if tok is None:
            tok = self.peek()
        line = tok[3] if len(tok) >= 5 else None
        col  = tok[4] if len(tok) >= 5 else None
        self.errors.append((line, col, msg))

    def warn(self, msg, tok=None):
        if tok is None:
            tok = self.peek()
        line = tok[3] if len(tok) >= 5 else None
        col  = tok[4] if len(tok) >= 5 else None
        self.warnings.append((line, col, msg))