import re

BLOCK_COMMENT = r'/\*[\s\S]*?\*/'
LINE_COMMENT  = r'//[^\n]*'
CONVENTIONAL  = r'[A-Za-z_][A-Za-z0-9_]*'
SPECIAL_MULTI = r'(?::=|::|=:|=>|\.\.\.|\.\.|@@|<<|>>|==|!=|<=|>=|\+\+|--|&&|\|\|)'
OP_WORD       = r'[+\-*/=<>!&|]+'
PUNCT         = r'[@:;,(){}\[\].#^$%?]'
NUMBER        = r'\d+(?:\.\d+)?'
STRING        = r'(?:"[^"]*"|“[^”]*”)'
CHAR          = r"(?:'[^']*'|‘[^’]*’)"
DELIM         = r'\s+'

TOKEN_RE = re.compile(
    f'(?P<bcomm>{BLOCK_COMMENT})|(?P<lcomm>{LINE_COMMENT})|'
    f'(?P<conv>{CONVENTIONAL})|(?P<smulti>{SPECIAL_MULTI})|(?P<opw>{OP_WORD})|(?P<punct>{PUNCT})|'
    f'(?P<num>{NUMBER})|(?P<string>{STRING})|(?P<char>{CHAR})|(?P<ws>{DELIM})'
)

def lex(text):
    tokens, i = [], 0
    line, col = 1, 1

    def advance_pos(chunk):
        nonlocal line, col
        nl = chunk.count('\n')
        if nl:
            line += nl
            col = len(chunk) - chunk.rfind('\n')
        else:
            col += len(chunk)

    while i < len(text):
        # Handle embedded text constants: <<<DELIM ... DELIM or <<< ... >>>
        if text.startswith('<<<', i):
            nl_idx = text.find('\n', i + 3)
            if nl_idx == -1:
                raise SyntaxError(f'unterminated <<< block at line {line}, col {col}')
            delim = text[i + 3:nl_idx].strip()
            end_marker = delim if delim else '>>>'
            search_pos = nl_idx + 1
            end_idx = -1

            while search_pos <= len(text):
                next_nl = text.find('\n', search_pos)
                line_str = text[search_pos:] if next_nl == -1 else text[search_pos:next_nl]
                stripped = line_str.rstrip('\r').strip()
                if stripped == end_marker or stripped == f'{end_marker};':
                    # Stop right after end_marker (leaving ';' to be lexed normally)
                    marker_offset = line_str.find(end_marker)
                    end_idx = search_pos + marker_offset + len(end_marker)
                    break
                if next_nl == -1:
                    break
                search_pos = next_nl + 1

            if end_idx == -1:
                raise SyntaxError(f'unterminated <<<{delim} block at line {line}, col {col}')
            raw = text[i:end_idx]
            tokens.append(('text', raw, i, line, col))
            advance_pos(raw)
            i = end_idx
            continue

        m = TOKEN_RE.match(text, i)
        if not m:
            raise SyntaxError(f'bad char {text[i]!r} at line {line}, col {col}')

        raw = m.group(0)
        kind_group = m.lastgroup

        if kind_group in ('bcomm', 'lcomm', 'ws'):
            advance_pos(raw)
            i = m.end()
            continue

        if kind_group == 'conv':
            tokens.append(('word', raw, i, line, col))
        elif kind_group == 'smulti':
            tokens.append(('special', raw, i, line, col))
        elif kind_group == 'opw':
            kind = 'opword' if len(raw) > 1 else 'special'
            tokens.append((kind, raw, i, line, col))
        elif kind_group == 'punct':
            tokens.append(('special', raw, i, line, col))
        elif kind_group == 'num':
            tokens.append(('number', raw, i, line, col))
        elif kind_group == 'string':
            tokens.append(('string', raw, i, line, col))
        elif kind_group == 'char':
            tokens.append(('char', raw, i, line, col))

        advance_pos(raw)
        i = m.end()

    return tokens

    def try_implicit_lexers(self, input_text):
        """
        Try all `lexer implicit` rules visible in `self.scope` against `input_text`.
        Returns (lexer_name, ParseNode) on the first full match, or (None, None).
        """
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
                        ok, res = self.parse_with_lexer(entry[1], input_text, require_full_match=True)
                        if ok:
                            return entry[1].name, res
            s = s.parent
        return None, None
