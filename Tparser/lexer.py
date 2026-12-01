import re

CONVENTIONAL = r'[A-Za-z_][A-Za-z0-9_]*'
MULTI        = r'(?::=|::|=>|\.\.|==|!=|<=|>=|\+\+|--|&&|\|\|)'
SINGLE       = r'[+\-*/=<>!&|@:;,(){}\[\].#^$%]'
SPECIAL      = f'(?:{MULTI}|{SINGLE})'
NUMBER       = r'\d+'
STRING = r'(?:"[^"]*"|“[^”]*”)'        # "…" или “…”
CHAR   = r"(?:'[^']*'|‘[^’]*’)"
DELIM        = r'\s+'

COMMENT = r'//[^\n]*'
TOKEN_RE = re.compile(
    f'({CONVENTIONAL})|({SPECIAL})|({NUMBER})|({STRING})|({CHAR})|({COMMENT})|({DELIM})'
)

def lex(text):
    tokens, i = [], 0
    line, col = 1, 1
    while i < len(text):
        m = TOKEN_RE.match(text, i)
        if not m:
            raise SyntaxError(f'bad char {text[i]!r} at line {line}, col {col}')
        conv, spec, num, string, char, comment, ws = m.groups()
        if comment:
            col += len(comment)
            i = m.end(); 
            continue
        if ws:
            nl = ws.count('\n')
            if nl:
                line += nl
                col = len(ws) - ws.rfind('\n')
            else:
                col += len(ws)
            i = m.end(); continue
        kind, value = None, None
        if conv:    kind, value = 'word',    conv
        elif spec:  kind, value = 'special', spec
        elif num:   kind, value = 'number',  num
        elif string:kind, value = 'string',  string
        elif char:  kind, value = 'char',    char
        tokens.append((kind, value, i, line, col))
        col += len(value)
        i = m.end()
    return tokens