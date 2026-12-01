# library.py
import sys
from scopes import Scope
from types_ import Type, FUNDAMENTAL

MAX_ITER = 100000


class Library:
    def __init__(self, name):
        self.name          = name
        self.scope         = Scope(name, 'library')
        self.enums         = {}
        self.infos         = {}
        self.communicators = {}


class LibraryParser:
    def __init__(self, tokens, lib):
        self.t      = tokens
        self.i      = 0
        self.lib    = lib
        self.errors = []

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

    def skip_balanced(self, open_tok, close_tok):
        if self.peek()[1] != open_tok:
            return
        depth = 0
        iterations = 0
        while self.i < len(self.t) and iterations < MAX_ITER:
            iterations += 1
            tok = self.peek()
            if tok[1] == open_tok:
                depth += 1
            elif tok[1] == close_tok:
                depth -= 1
                if depth == 0:
                    self.i += 1
                    return
            self.i += 1
        self.err(f'unbalanced {open_tok}...{close_tok}')

    # ---------- главный цикл ----------
    def parse(self):
        iterations = 0
        while not self.at_end():
            iterations += 1
            if iterations > MAX_ITER:
                self.err(f'parse loop exceeded at i={self.i}')
                return
            kw = self.peek()[1]
            if   kw == 'class':        self.parse_class()
            elif kw == 'enum':         self.parse_enum()
            elif kw == 'info':         self.parse_info()
            elif kw in ('proc', 'func', 'event'):
                self.parse_proc(kw)
            elif kw == 'communicator': self.parse_communicator()
            elif kw == 'extern':       self.parse_extern()
            else:                      self.parse_instance_or_skip()

    # ---------- class ----------
    def parse_class(self):
        self.eat('class')
        name_tok = self.eat(kind='word')
        if not name_tok:
            return
        name = name_tok[1]
        sc = Scope(name, 'class', self.lib.scope)
        self.lib.scope.members[name] = ('class', sc)

        if self.peek()[1] == ':':
            self.eat(':')
            if self.peek()[0] == 'word':
                self.eat()

        if self.peek()[1] == '{':
            self.eat('{')
            iterations = 0
            while self.i < len(self.t) and self.peek()[1] != '}' and iterations < MAX_ITER:
                iterations += 1
                if self.peek(0)[0] == 'word' and self.peek(1)[0] == 'word':
                    tname = self.peek()[1]
                    mname = self.peek(1)[1]
                    sc.members[mname] = ('field', tname)
                    self.i += 2
                    if self.peek()[1] in ('=', ','):
                        self.i += 1
                    continue
                self.i += 1
            if self.peek()[1] == '}':
                self.eat('}')
            if self.peek()[1] == ';':
                self.eat(';')
        elif self.peek()[1] == ';':
            self.eat(';')

    # ---------- enum ----------
    def parse_enum(self):
        self.eat('enum')
        name_tok = self.eat(kind='word')
        if not name_tok:
            return
        ename = name_tok[1]

        if self.peek()[1] == '(':
            self.eat('(')
            while self.i < len(self.t) and self.peek()[1] != ')':
                self.i += 1
            if self.peek()[1] == ')':
                self.eat(')')
        
        #print('parse_enum:', ename, 'next token:', self.peek())
        vals = []
        if self.peek()[1] == '{':
            self.eat('{')
            iterations = 0
            while self.i < len(self.t) and self.peek()[1] != '}' and iterations < MAX_ITER:
                iterations += 1
                tok = self.peek()
                #print('  enum item:', tok)          # <-- добавить
                
                if tok[0] in ('word', 'number'):
                    vals.append(tok[1])
                self.i += 1
            if self.peek()[1] == '}':
                self.eat('}')
            #print('  enum done:', ename, vals)        # <-- добавить

        self.lib.enums[ename] = vals
        self.lib.scope.members[ename] = ('enum', vals)

    # ---------- info ----------
    def parse_info(self):
        self.eat('info')
        if self.peek()[1] == '{':
            self.eat('{')
            vals = []
            iterations = 0
            while self.i < len(self.t) and self.peek()[1] != '}' and iterations < MAX_ITER:
                iterations += 1
                tok = self.peek()
                if tok[0] == 'word':
                    vals.append(tok[1])
                self.i += 1
            if self.peek()[1] == '}':
                self.eat('}')
            params = self.parse_params()
            self.lib.infos[frozenset(vals)] = {'values': vals, 'params': params}
            for v in vals:
                self.lib.scope.members[v] = ('info-value', vals)
        else:
            ename_tok = self.eat(kind='word')
            params = self.parse_params()
            if ename_tok and ename_tok[1] in self.lib.enums:
                vals = self.lib.enums[ename_tok[1]]
                self.lib.infos[frozenset(vals)] = {'values': vals, 'params': params}
                for v in vals:
                    self.lib.scope.members[v] = ('info-value', vals)

    # ---------- proc / func / event ----------
    def parse_proc(self, kw):
        self.eat(kw)
        if self.peek()[1] == '(':
            # безымянная процедура — пропустить
            self.parse_params()
            if self.peek()[1] == ';':
                self.eat(';')
            return
        name_tok = self.eat(kind='word')
        if not name_tok:
            return
        params = self.parse_params()
        print(f'[parse_proc] {name_tok[1]} params={params}')   # <-- добавить
        self.lib.scope.members[name_tok[1]] = ('proc', params)
    

        if self.peek()[1] == '{':
            self.skip_balanced('{', '}')
        elif self.peek()[1] == ';':
            self.eat(';')

    # ---------- communicator ----------
    def parse_communicator(self):
        self.eat('communicator')
        name_tok = self.eat(kind='word')
        if not name_tok:
            return
        sc = Scope(name_tok[1], 'communication', self.lib.scope)
        self.lib.communicators[name_tok[1]] = sc
        self.lib.scope.members[name_tok[1]] = ('communicator', sc)
        if self.peek()[1] == '{':
            self.skip_balanced('{', '}')

    # ---------- extern ----------
    def parse_extern(self):
        self.eat('extern')
        if self.peek()[0] == 'word':
            self.i += 1
        if self.peek()[1] == ';':
            self.eat(';')

    # ---------- instance / skip ----------
    def parse_instance_or_skip(self):
        if self.peek(0)[0] == 'word' and self.peek(1)[0] == 'word':
            tname = self.peek()[1]
            iname = self.peek(1)[1]
            if self.lib.scope.members.get(tname, (None,))[0] == 'class':
                self.lib.scope.members[iname] = ('instance', tname)
            self.i += 2
            if self.peek()[1] == ';':
                self.eat(';')
            return
        self.i += 1

    # ---------- params ----------
    def parse_params(self):
        params = []
        if self.peek()[1] != '(':
            return params
        self.eat('(')
        iterations = 0
        while self.i < len(self.t) and self.peek()[1] != ')' and iterations < MAX_ITER:
            iterations += 1

            is_out = False
            if self.peek()[1] in ('out', 'local'):
                is_out = True
                self.eat()

            # тип параметра: слово, которое есть в FUNDAMENTAL или в scope
            tname = None
            if self.peek()[0] == 'word':
                tname = self.peek()[1]
                self.eat()

            # & после типа (Person &person)
            if self.peek()[1] == '&':
                self.eat()

            # имя параметра (если есть)
            pname = None
            if self.peek()[0] == 'word' and self.peek()[1] not in (',', ')'):
                pname = self.peek()[1]
                self.eat()

            # ... или .. (переменное число аргументов)
            if self.peek()[1] in ('...', '..'):
                self.eat()

            if tname:
                params.append((tname, pname, is_out))

            if self.peek()[1] == ',':
                self.eat(',')

        if self.peek()[1] == ')':
            self.eat(')')
        return params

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