import re
from scopes import Scope
from lexer import normalize_lexical_stream

LEXICAL_KEYWORDS = {'sentence', 'lexphrase', 'lexunion', 'lexer', 'typedef'}

BUILTIN_LEXICAL_ATOMS = {
    'void', 'character', 'letter', 'digit', 'blank',
    'sentence', 'lexphrase', 'lexunion', 'lexer',
    'udnumber', 'ddigit', 'bit', 'int', 'float', 'string', 'char', 'number'
}

# Whitespace & comments allowed automatically between elements of a `sentence` (Spec 2.18, p. 23)
SENTENCE_WS_RE = re.compile(r'(?:\s|//[^\n]*|/\*[\s\S]*?\*/)*')


class GrammarItem:
    """Represents a single element inside a sentence, lexphrase, or lexunion."""
    def __init__(self, kind, value, name=None, repeat=False, bounds=None, tok=None):
        self.kind = kind        # 'literal', 'ref', 'nested_sentence', 'nested_lexunion', 'void'
        self.value = value      # literal string, referenced rule name, or list of GrammarItems
        self.name = name        # optional field name (e.g., 'functionName', 'rest')
        self.repeat = repeat    # True if followed by '..'
        self.bounds = bounds    # optional tuple (min_count, max_count), e.g. (0, 19)
        self.tok = tok


class GrammarRule:
    """Represents a parsed sentence, lexphrase, lexunion, lexer, or lexical typedef."""
    def __init__(self, kind, name, items=None, params=None, implicit=False, tok=None):
        self.kind = kind          # 'sentence', 'lexphrase', 'lexunion', 'lexer', 'typedef'
        self.name = name
        self.items = items or []
        self.params = params or []
        self.implicit = implicit
        self.tok = tok


class GrammarParser:
    """Parses and validates Language T Section 2.18 meta-specifications."""
    def __init__(self, parser):
        self.p = parser

    def can_handle(self, kw):
        return kw in LEXICAL_KEYWORDS

    def parse(self, parent_scope):
        kw = self.p.peek()[1]
        if kw == 'typedef':
            self._parse_typedef(parent_scope)
        elif kw == 'lexer':
            self._parse_lexer(parent_scope)
        elif kw in ('sentence', 'lexphrase', 'lexunion'):
            self._parse_rule(kw, parent_scope)

    def _parse_typedef(self, parent_scope):
        tok = self.p.eat('typedef')
        lit_tok = self.p.peek()
        if lit_tok[0] in ('string', 'char', 'word'):
            val = self.p.eat()[1]
            name_tok = self.p.eat(kind='word')
            if name_tok:
                rule = GrammarRule(
                    'typedef',
                    name_tok[1],
                    items=[GrammarItem('literal' if lit_tok[0] in ('string', 'char') else 'ref', val, tok=lit_tok)],
                    tok=tok
                )
                parent_scope.members[name_tok[1]] = ('lexical-rule', rule)
        if self.p.peek()[1] == ';':
            self.p.eat(';')

    def _parse_lexer(self, parent_scope):
        tok = self.p.eat('lexer')
        implicit = False
        if self.p.peek()[1] == 'implicit':
            self.p.eat('implicit')
            implicit = True

        name_tok = self.p.eat() if self.p.is_word_like(self.p.peek()) else None
        if not name_tok:
            self.p.skip_to((';',))
            if self.p.peek()[1] == ';':
                self.p.eat(';')
            return

        params = self.p.parse_params()
        rule = GrammarRule('lexer', name_tok[1], params=params, implicit=implicit, tok=tok)
        parent_scope.members[name_tok[1]] = ('lexical-rule', rule)

        if self.p.peek()[1] == '{':
            self.p.skip_balanced('{', '}')
        elif self.p.peek()[1] == ';':
            self.p.eat(';')

    def _parse_rule(self, kw, parent_scope):
        if self.p.peek(1)[0] != 'word':
            self.p.eat()
            return
        tok = self.p.eat(kw)
        name_tok = self.p.eat(kind='word')

        params = []
        if kw == 'lexphrase' and self.p.peek()[1] == '(':
            params = self.p.parse_params()

        items = []
        if self.p.peek()[1] == '{':
            items = self._parse_body()

        if self.p.peek()[1] == ';':
            self.p.eat(';')

        rule = GrammarRule(kw, name_tok[1], items=items, params=params, tok=tok)
        parent_scope.members[name_tok[1]] = ('lexical-rule', rule)
        self.p.info.append(('grammar', f'{kw} {name_tok[1]} ({len(items)} items)', 'OK'))

    def _parse_body(self):
        items = []
        self.p.eat('{')
        while not self.p.at_end() and self.p.peek()[1] != '}':
            tok = self.p.peek()
            w = tok[1]

            if w == ';':
                self.p.eat(';')
                continue
            if w == '...':
                self.p.eat('...')
                continue

            if w in ('sentence', 'lexunion'):
                sub_kw = self.p.eat()[1]
                sub_items = self._parse_body() if self.p.peek()[1] == '{' else []
                item = GrammarItem(f'nested_{sub_kw}', sub_items, tok=tok)
                self._parse_modifiers(item)
                items.append(item)
                if self.p.peek()[1] == ';':
                    self.p.eat(';')
                continue

            if tok[0] in ('string', 'char'):
                lit_tok = self.p.eat()
                item = GrammarItem('literal', lit_tok[1], tok=lit_tok)
                self._parse_modifiers(item)
                items.append(item)
                if self.p.peek()[1] == ';':
                    self.p.eat(';')
                continue

            if w == 'void':
                v_tok = self.p.eat('void')
                item = GrammarItem('void', 'void', tok=v_tok)
                self._parse_modifiers(item)
                items.append(item)
                if self.p.peek()[1] == ';':
                    self.p.eat(';')
                continue

            if self.p.is_word_like(tok):
                ref_tok = self.p.eat()
                ref_parts = [ref_tok[1]]
                while self.p.peek()[1] == '.' and self.p.is_word_like(self.p.peek(1)):
                    self.p.eat('.')
                    ref_parts.append(self.p.eat()[1])
                item = GrammarItem('ref', '.'.join(ref_parts), tok=ref_tok)
                self._parse_modifiers(item)
                items.append(item)
                if self.p.peek()[1] == ';':
                    self.p.eat(';')
                continue


            self.p.eat()

        if self.p.peek()[1] == '}':
            self.p.eat('}')
        return items

    def _parse_modifiers(self, item):
        if self.p.peek()[1] == '..':
            self.p.eat('..')
            item.repeat = True

        if self.p.peek()[0] == 'word':
            item.name = self.p.eat()[1]

        if self.p.peek()[1] == '..':
            self.p.eat('..')
            item.repeat = True

        if self.p.peek()[1] == '[':
            self.p.eat('[')
            low, high = None, None
            if self.p.peek()[0] == 'number':
                low = int(self.p.eat()[1])
            if self.p.peek()[1] == '..':
                self.p.eat('..')
            if self.p.peek()[0] == 'number':
                high = int(self.p.eat()[1])
            if self.p.peek()[1] == ']':
                self.p.eat(']')
            item.bounds = (low, high)
            item.repeat = True

    def verify_scope(self, scope):
        for _, entry in list(scope.members.items()):
            if not isinstance(entry, tuple):
                continue
            kind, payload = entry
            if kind == 'lexical-rule':
                self._verify_rule(payload, scope)
            elif isinstance(payload, Scope):
                self.verify_scope(payload)

    def _verify_rule(self, rule, scope):
        for ftype, _, _ in rule.params:
            if ftype not in BUILTIN_LEXICAL_ATOMS and not self.p.is_type_name(ftype, scope):
                s, entry = scope.resolve(ftype)
                if not s or entry[0] != 'lexical-rule':
                    self.p.warn(f'lexical parameter type "{ftype}" in "{rule.name}" not declared', rule.tok)
        self._verify_items(rule.items, rule.name, scope)

    def _verify_items(self, items, owner_name, scope):
        for item in items:
            if item.kind in ('nested_sentence', 'nested_lexunion'):
                self._verify_items(item.value, owner_name, scope)
            elif item.kind == 'ref':
                ref = item.value
                if ref in BUILTIN_LEXICAL_ATOMS or self.p.is_type_name(ref, scope):
                    continue
                # sentence-level atoms and "to_<delim>" (match up to closing delimiter)
                if ref in ("identifier", "string_literal", "int_literal", "float_literal", "char_literal") or ref.startswith("to_"):
                    continue
                s, entry = scope.resolve_path(ref.split('.')) if '.' in ref else scope.resolve(ref)
                if not s or entry[0] not in ('lexical-rule', 'class', 'enum', 'struct', 'union'):
                    self.p.err(f'unknown lexical element "{ref}" in "{owner_name}"', item.tok)


# ==============================================================================
#  Step 2: Dynamic Runtime Grammar Execution Engine (Section 2.18)
# ==============================================================================

class ParseNode:
    """Structured parse tree node produced by GrammarEngine."""
    def __init__(self, rule_name, text_matched, children=None, fields=None):
        self.rule_name = rule_name
        self.text = text_matched
        self.children = children or []
        self.fields = fields or {}

    def to_dict(self):
        if self.rule_name.endswith(('word', 'literal')):
            return {'rule': self.rule_name, 'text': self.text}

        out = {'rule': self.rule_name, 'text': self.text}
        if self.fields:
            out['fields'] = {
                k: (
                    [x.to_dict() if isinstance(x, ParseNode) else x for x in v]
                    if isinstance(v, list)
                    else (v.to_dict() if isinstance(v, ParseNode) else v)
                )
                for k, v in self.fields.items()
            }
        if self.children and len(self.children) > len(self.fields):
            out['children'] = [
                c.to_dict() if isinstance(c, ParseNode) else c
                for c in self.children
            ]
        return out

    def __repr__(self):
        return f'ParseNode({self.rule_name!r}, {self.text!r}, fields={list(self.fields.keys())})'


class GrammarEngine:
    """
    Executes compiled Language T `lexer`, `sentence`, `lexphrase`, `lexunion`,
    and `typedef` rules against input strings or `<<< ... >>>` embedded text blocks.
    """
    def __init__(self, scope):
        self.scope = scope
        self.furthest_pos = 0
        self.furthest_expected = None

    def extract_text_literal_body(self, raw_text_tok):
        """Extract the inner character sequence from a `<<<DELIM ... DELIM` or `<<< ... >>>` token."""
        if not raw_text_tok.startswith('<<<'):
            return raw_text_tok
        nl_idx = raw_text_tok.find('\n', 3)
        if nl_idx == -1:
            if raw_text_tok.endswith('>>>'):
                return raw_text_tok[3:-3].strip()
            return raw_text_tok[3:].strip()
        delim = raw_text_tok[3:nl_idx].strip()
        end_marker = delim if delim else '>>>'
        body = raw_text_tok[nl_idx + 1:]
        if body.endswith(end_marker):
            body = body[:-len(end_marker)]
        return body.strip('\r\n')

    def invoke_lexer_from_parser(self, parser, lexer_rule):
        """
        Invoke `lexer_rule` directly at the current token stream position in `parser`.
        Supports both:
          - `lit0_int 32;`   / `lit0_int xxx;`
          - `lit0_int (32);` / `lit0_int (xxx);` / `lit_int(raw_num);`
        Consumes tokens up to (and including) `;` and reports OK or error on `parser`.
        """
        lexer_tok = parser.eat()  # consume lexer name (e.g., `lit0_int` or `lit_int`)

        if parser.at_end() or parser.peek()[1] == ';':
            parser.err(f'lexer "{lexer_rule.name}" expected lexical input before ";"', lexer_tok)
            if not parser.at_end() and parser.peek()[1] == ';':
                parser.eat(';')
            return False, None

        # Check if wrapped in optional outer call parentheses `(...)` followed by `;`
        has_parens = False
        if parser.peek()[1] == '(':
            # Scan ahead to see if matching ')' is immediately followed by ';'
            depth = 0
            idx = parser.pos
            close_idx = -1
            while idx < len(parser.tokens):
                w = parser.tokens[idx][1]
                if w == '(':
                    depth += 1
                elif w == ')':
                    depth -= 1
                    if depth == 0:
                        close_idx = idx
                        break
                elif w == ';' and depth == 0:
                    break
                idx += 1

            if close_idx != -1 and (close_idx + 1 >= len(parser.tokens) or parser.tokens[close_idx + 1][1] == ';'):
                has_parens = True
                parser.eat('(')  # consume '('

        if parser.at_end() or (has_parens and parser.peek()[1] == ')') or (not has_parens and parser.peek()[1] == ';'):
            parser.err(f'lexer "{lexer_rule.name}" received empty lexical input', lexer_tok)
            if has_parens and not parser.at_end() and parser.peek()[1] == ')':
                parser.eat(')')
            if not parser.at_end() and parser.peek()[1] == ';':
                parser.eat(';')
            return False, None

        start_tok = parser.peek()
        start_offset = start_tok[2]

        # Advance tokens until closing ')' (if has_parens) or ';'
        last_tok = start_tok
        if has_parens:
            depth = 1
            while not parser.at_end():
                t = parser.peek()
                if t[1] == '(':
                    depth += 1
                elif t[1] == ')':
                    depth -= 1
                    if depth == 0:
                        parser.eat(')')
                        break
                last_tok = parser.eat()
        else:
            while not parser.at_end() and parser.peek()[1] != ';':
                last_tok = parser.eat()

        end_offset = last_tok[2] + len(last_tok[1])
        raw_slice = parser.source_text[start_offset:end_offset] if getattr(parser, 'source_text', None) else last_tok[1]
        norm_slice, _ = normalize_lexical_stream(raw_slice)

        if not parser.at_end() and parser.peek()[1] == ';':
            parser.eat(';')

        ok, res = self.parse_with_lexer(lexer_rule, norm_slice, require_full_match=True)
        if not ok:
            parser.err(f'{res} (input: {norm_slice!r})', start_tok)
            return False, None

        parser.info.append(('lexer', f'{lexer_rule.name}({norm_slice!r})', 'OK'))
        return True, res

    def parse_with_lexer(self, lexer_rule, input_text, require_full_match=True):
        """Invoke a `lexer` rule (e.g., `lexer implicit call(sentence callSentence);`)."""
        self.furthest_pos = 0
        self.furthest_expected = None

        if not lexer_rule.params:
            return False, f'lexer "{lexer_rule.name}" has no target sentence parameter'

        target_type, param_name, _ = lexer_rule.params[0]
        if target_type in ('sentence', 'lexphrase') and param_name:
            target_type = param_name

        # Normalize whitespace/comments to single blank ' ' per lexical word rules
        norm_text, _ = normalize_lexical_stream(input_text)

        start_pos = self._skip_ws(norm_text, 0)
        ok, next_pos, node = self._match_ref(target_type, norm_text, start_pos)
        if not ok:
            line, col = self._offset_to_line_col(norm_text, self.furthest_pos)
            exp = self.furthest_expected or target_type
            return False, f'lexer "{lexer_rule.name}" failed at line {line}, col {col} (expected {exp})'

        end_pos = self._skip_ws(norm_text, next_pos)
        if require_full_match and end_pos < len(norm_text):
            line, col = self._offset_to_line_col(norm_text, end_pos)
            snippet = norm_text[end_pos:end_pos + 20].splitlines()[0]
            return False, f'lexer "{lexer_rule.name}" unexpected trailing text {snippet!r} at line {line}, col {col}'

        return True, node

    def _record_fail(self, pos, expected):
        if pos >= self.furthest_pos:
            self.furthest_pos = pos
            self.furthest_expected = expected

    def _skip_ws(self, text, pos):
        m = SENTENCE_WS_RE.match(text, pos)
        return m.end() if m else pos

    def _offset_to_line_col(self, text, pos):
        prefix = text[:pos]
        line = prefix.count('\n') + 1
        last_nl = prefix.rfind('\n')
        col = pos + 1 if last_nl == -1 else pos - last_nl
        return line, col

    def _unquote(self, lit):
        if len(lit) >= 2 and (
            (lit[0] == '"' and lit[-1] == '"') or
            (lit[0] == "'" and lit[-1] == "'") or
            (lit[0] in ('“', '”') and lit[-1] in ('“', '”')) or
            (lit[0] in ('‘', '’') and lit[-1] in ('‘', '’'))
        ):
            inner = lit[1:-1]
            return inner.replace('\\"', '"').replace("\\'", "'").replace('\\\\', '\\')
        return lit

    def _match_ref(self, ref_name, text, pos):
        # 1. Check user-defined lexical rules in Scope first (supports dot-qualified paths like CPP.int_literal)
        found_scope, entry = self.scope.resolve_path(ref_name.split('.')) if '.' in ref_name else self.scope.resolve(ref_name)

        if entry and entry[0] == 'lexical-rule':
            rule = entry[1]
            prev_scope = self.scope
            if found_scope is not None:
                self.scope = found_scope
            try:
                if rule.kind in ('sentence', 'lexphrase'):
                    is_token_rule = rule.name.endswith(('word', 'literal')) or rule.name == 'identifier'
                    return self._match_sequence(rule.name, rule.items, text, pos, skip_between=not is_token_rule)
                elif rule.kind == 'lexunion':
                    return self._match_union(rule.name, rule.items, text, pos)
                elif rule.kind == 'typedef':
                    return self._match_sequence(rule.name, rule.items, text, pos, skip_between=False)
            finally:
                self.scope = prev_scope


        # 2. Built-in lexical atoms (Spec 1.3 & 2.18)
        if ref_name == 'void':
            return True, pos, ParseNode('void', '')

        if ref_name == 'character':
            if pos < len(text):
                return True, pos + 1, ParseNode('character', text[pos])
            self._record_fail(pos, 'character')
            return False, pos, None

        if ref_name == 'letter':
            if pos < len(text) and text[pos].isalpha():
                return True, pos + 1, ParseNode('letter', text[pos])
            self._record_fail(pos, 'letter')
            return False, pos, None

        if ref_name == 'digit':
            if pos < len(text) and text[pos].isdigit():
                return True, pos + 1, ParseNode('digit', text[pos])
            self._record_fail(pos, 'digit')
            return False, pos, None

        if ref_name == 'blank':
            if pos < len(text) and text[pos] == ' ':
                return True, pos + 1, ParseNode('blank', ' ')
            self._record_fail(pos, 'blank')
            return False, pos, None

        if ref_name in ('udnumber', 'number', 'int'):
            m = re.match(r'\d+', text[pos:])
            if m:
                val = m.group(0)
                return True, pos + len(val), ParseNode(ref_name, val)
            self._record_fail(pos, ref_name)
            return False, pos, None

        if ref_name == 'float':
            m = re.match(r'\d+\.\d+', text[pos:])
            if m:
                val = m.group(0)
                return True, pos + len(val), ParseNode('float', val)
            self._record_fail(pos, 'float')
            return False, pos, None

        if ref_name == 'string':
            m = re.match(r'(?:"[^"]*"|“[^”]*”)', text[pos:])
            if m:
                val = m.group(0)
                return True, pos + len(val), ParseNode('string', val)
            self._record_fail(pos, 'string')
            return False, pos, None

        if ref_name == 'char':
            m = re.match(r"(?:'[^']*'|‘[^’]*’)", text[pos:])
            if m:
                val = m.group(0)
                return True, pos + len(val), ParseNode('char', val)
            self._record_fail(pos, 'char')
            return False, pos, None

        if ref_name == 'int_literal':
             m = re.match(r'[+-]?\d+', text[pos:])
             if m:
                 val = m.group(0)
                 return True, pos + len(val), ParseNode('int_literal', val)
             self._record_fail(pos, 'int_literal')
             return False, pos, None

        if ref_name == 'float_literal':
             m = re.match(r'[+-]?\d+\.\d+', text[pos:])
             if m:
                 val = m.group(0)
                 return True, pos + len(val), ParseNode('float_literal', val)
             self._record_fail(pos, 'float_literal')
             return False, pos, None

        if ref_name == 'char_literal':
             m = re.match(r"(?:'(?:\\.|[^'])'|‘(?:\\.|[^’])’)", text[pos:])
             if m:
                 val = m.group(0)
                 return True, pos + len(val), ParseNode('char_literal', val)
             self._record_fail(pos, 'char_literal')
             return False, pos, None

        if ref_name in ('to_rparen', 'to_rbrace', 'to_semicolon', 'to_lbrace'):
            stop_ch = {'to_rparen': ')', 'to_rbrace': '}', 'to_semicolon': ';', 'to_lbrace': '{'}[ref_name]
            j, d_p, d_b, d_c = pos, 0, 0, 0
            while j < len(text):
                c = text[j]
                if c in ('"', "'"):
                    q_pat = r'"(?:\\.|[^"\n])*"' if c == '"' else r"'(?:\\.|[^'\n])*'"
                    qm = re.match(q_pat, text[j:])
                    if qm:
                        j += len(qm.group(0))
                        continue
                if d_p == 0 and d_b == 0 and d_c == 0 and c == stop_ch:
                    break
                if c == '(': d_p += 1
                elif c == ')': d_p -= 1
                elif c == '[': d_b += 1
                elif c == ']': d_b -= 1
                elif c == '{': d_c += 1
                elif c == '}': d_c -= 1
                j += 1
            return True, j, ParseNode(ref_name, text[pos:j])

        if ref_name == 'string_literal':
             m = re.match(r'(?:"(?:\\.|[^"])*"|“(?:\\.|[^”])*”)', text[pos:])
             if m:
                 val = m.group(0)
                 return True, pos + len(val), ParseNode('string_literal', val)
             self._record_fail(pos, 'string_literal')
             return False, pos, None

        self._record_fail(pos, ref_name)
        return False, pos, None

    def _match_single_item(self, item, text, pos):
        if item.kind == 'void':
            return True, pos, ParseNode('void', '')

        if item.kind == 'literal':
            lit = self._unquote(item.value)
            if text.startswith(lit, pos):
                return True, pos + len(lit), ParseNode('literal', lit)
            self._record_fail(pos, repr(lit))
            return False, pos, None

        if item.kind == 'nested_sentence':
            return self._match_sequence('sentence', item.value, text, pos, skip_between=True)

        if item.kind == 'nested_lexunion':
            return self._match_union('lexunion', item.value, text, pos)

        if item.kind == 'ref':
            return self._match_ref(item.value, text, pos)

        return False, pos, None

    def _match_item_with_quantifier(self, item, text, pos, skip_between, default_min=0):
        if not item.repeat:
            ok, next_pos, node = self._match_single_item(item, text, pos)
            return ok, next_pos, ([node] if ok else [])

        min_rep, max_rep = default_min, None
        if item.bounds:
            min_rep = item.bounds[0] if item.bounds[0] is not None else default_min
            max_rep = item.bounds[1]

        matched_nodes = []
        curr = pos
        while max_rep is None or len(matched_nodes) < max_rep:
            probe = self._skip_ws(text, curr) if (skip_between and matched_nodes) else curr
            ok, next_pos, node = self._match_single_item(item, text, probe)
            if not ok or next_pos == probe:
                # Stop repetition on mismatch or zero-width match (e.g., `void`)
                if ok and next_pos == probe and not matched_nodes:
                    matched_nodes.append(node)
                break
            matched_nodes.append(node)
            curr = next_pos

        if len(matched_nodes) < min_rep:
            return False, pos, []
        return True, curr, matched_nodes

    def _match_sequence(self, rule_name, items, text, pos, skip_between=True):
        """Match items sequentially (Spec 2.18: elements of `sentence` may be separated by blanks/comments)."""
        curr = pos
        children = []
        fields = {}
        # Inside token rules (*word, *literal), unbounded `..` (e.g. `digit..`) requires at least 1 match
        default_min = 1 if not skip_between else 0

        for idx, item in enumerate(items):
            if skip_between and idx > 0:
                curr = self._skip_ws(text, curr)

            ok, next_pos, nodes = self._match_item_with_quantifier(
                item, text, curr, skip_between, default_min=default_min
            )

            if not ok:
                return False, pos, None

            children.extend(nodes)
            if item.name:
                if item.repeat:
                    fields[item.name] = nodes
                elif nodes:
                    fields[item.name] = nodes[0]
            else:
                for node in nodes:
                    for key, val in getattr(node, "fields", {}).items():
                        fields.setdefault(key, val)
            curr = next_pos

        return True, curr, ParseNode(rule_name, text[pos:curr], children=children, fields=fields)

    def _match_union(self, rule_name, items, text, pos):
        """Match alternatives in a `lexunion`.

        Spec lists them in order, but `void` is the empty alternative and is
        written first as the optional case. An empty success must not hide a
        longer alternative: the alternative that consumes the most input wins.
        Equal length keeps declaration order.
        """
        best = None
        for item in items:
            ok, next_pos, nodes = self._match_item_with_quantifier(item, text, pos, skip_between=False)
            if not ok:
                continue
            span = next_pos - pos
            if best is None or span > best[0]:
                best = (span, next_pos, nodes, item)
        if best is None:
            return False, pos, None
        _, next_pos, nodes, item = best
        child = nodes[0] if len(nodes) == 1 else ParseNode('group', text[pos:next_pos], children=nodes)
        fields = {item.name: child} if item.name else {}
        for node in nodes:
            for key, val in getattr(node, "fields", {}).items():
                fields.setdefault(key, val)
        return True, next_pos, ParseNode(rule_name, text[pos:next_pos], children=nodes, fields=fields)

    def try_implicit_lexers(self, input_text):
        """
        Try all `lexer implicit` rules visible in `self.scope` against `input_text`.
        Returns (lexer_name, ParseNode) on the first full match, or (None, None).
        """
        body = self.extract_text_literal_body(input_text)
        seen = set()
        s = self.scope
        while s:
            scopes_to_check = [s] + list(s.visible_scopes)
            for sc in scopes_to_check:
                if id(sc) in seen:
                    continue
                seen.add(id(sc))
                for _, entry in sc.members.items():
                    if (
                        isinstance(entry, tuple)
                        and entry[0] == 'lexical-rule'
                        and entry[1].kind == 'lexer'
                        and entry[1].implicit
                    ):
                        ok, res = self.parse_with_lexer(entry[1], body, require_full_match=True)
                        if ok:
                            return entry[1].name, res
            s = s.parent
        return None, None

    def match_reader_statement(self, text):
        """First full lexer match in this scope.

        Named lexers (if, while, return, ...) are tried before implicit ones
        (decl, expr, call), so a keyword form is not eaten by a shape form.
        No keyword table: a statement is reader syntax only when a lexer matches.
        """
        named, implicit = [], []
        for _, entry in self.scope.members.items():
            if not (isinstance(entry, tuple) and entry[0] == 'lexical-rule' and entry[1].kind == 'lexer'):
                continue
            rule = entry[1]
            if not rule.params:
                continue
            (named if not rule.implicit else implicit).append(rule)
        for rule in named + implicit:
            ok, node = self.parse_with_lexer(rule, text, require_full_match=True)
            if ok:
                return rule.name, node
        return None, None


def collect_statement(tokens, i):
    """One statement, by bracket depth only. Not a language grammar.

    Stops at `;` at depth 0, or at a closing `}` that returns to depth 0.
    A following `else` stays in the same statement.
    Returns (token_slice, index_after) or (None, i) at end.
    """
    n = len(tokens)
    if i >= n:
        return None, i
    depth = 0
    j = i
    while j < n:
        w = tokens[j][1]
        if w in ("(", "[", "{"):
            depth += 1
        elif w in (")", "]", "}"):
            depth -= 1
            if depth <= 0 and w == "}":
                j += 1
                if j < n and tokens[j][1] == ";":
                    j += 1
                if j < n and tokens[j][1] == "else":
                    continue
                if tokens[i][1] == "do" and j < n and tokens[j][1] == "while":
                    continue
                if tokens[i][1] == "try" and j < n and tokens[j][1] == "catch":
                    continue
                return tokens[i:j], j
        elif w == ";" and depth <= 0:
            return tokens[i:j + 1], j + 1
        j += 1
    return tokens[i:], n

