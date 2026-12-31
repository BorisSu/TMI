import re

BLOCK_COMMENT = r'/\*[\s\S]*?\*/'
LINE_COMMENT  = r'//[^\n]*'
CONVENTIONAL  = r"[A-Za-z_](?:[A-Za-z0-9_]|['’](?=[A-Za-z]))*"
SPECIAL_MULTI = r'(?::=|::|=:|=>|->|\.\.\.|\.\.|@@|<<|>>|==|!=|<=|>=|\+\+|--|&&|\|\|)'
OP_WORD       = r'[+\-*/=<>!&|~]+'
PUNCT         = r'[@:;,(){}\[\].#^$%?\\~•·…—–−‐‑]'
NUMBER        = r'\d+(?:\.\d+)?'
STRING        = r'(?:"(?:\\.|[^"\\\n])*"|[“”](?:\\.|[^“”\\\n])*[“”])'
CHAR          = r"(?:'(?:\\.|[^'\\\n])*'|[‘’](?:\\.|[^‘’\\\n])*[‘’])"
APOS          = r"['’]"
DELIM         = r'[\s`]+'

TOKEN_RE = re.compile(
    f'(?P<bcomm>{BLOCK_COMMENT})|(?P<lcomm>{LINE_COMMENT})|'
    f'(?P<conv>{CONVENTIONAL})|(?P<smulti>{SPECIAL_MULTI})|(?P<opw>{OP_WORD})|(?P<punct>{PUNCT})|'
    f'(?P<num>{NUMBER})|(?P<string>{STRING})|(?P<char>{CHAR})|(?P<ws>{DELIM})'
)


def normalize_lexical_stream(text):
    """
    Purge comments and collapse any run of whitespace (spaces, tabs, newlines)
    into a single ' ' blank while preserving exact source character offsets.
    """
    out_chars = []
    out_offsets = []
    i = 0
    in_blank = False

    while i < len(text):
        if text.startswith('//', i):
            nl = text.find('\n', i)
            i = len(text) if nl == -1 else nl
            continue
        if text.startswith('/*', i):
            end_c = text.find('*/', i + 2)
            i = len(text) if end_c == -1 else end_c + 2
            continue
        if text[i].isspace():
            if not in_blank and out_chars:
                out_chars.append(' ')
                out_offsets.append(i)
                in_blank = True
            i += 1
            continue

        in_blank = False
        out_chars.append(text[i])
        out_offsets.append(i)
        i += 1

    if out_chars and out_chars[-1] == ' ':
        out_chars.pop()
        out_offsets.pop()

    return ''.join(out_chars), out_offsets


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
            first_line = text[i + 3:] if nl_idx == -1 else text[i + 3:nl_idx]
            close_in_line = first_line.find('>>>')

            # Single-line <<< ... >>> without custom delimiter
            if close_in_line != -1:
                end_idx = i + 3 + close_in_line + 3
                raw = text[i:end_idx]
                tokens.append(('text', raw, i, line, col))
                advance_pos(raw)
                i = end_idx
                continue

            if nl_idx == -1:
                raise SyntaxError(f'unterminated <<< block at line {line}, col {col}')
            delim = first_line.strip()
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
