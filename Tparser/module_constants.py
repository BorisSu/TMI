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
    "^",
}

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
    "using",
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
    "info", "communicator", "namespace", "using", "extern", "array", "text",
}


BUILTIN_RUNTIME_PROCS = {
    "say", "printf", "visible", "say_list_in", "move_all_in", "remove_from_play",
    "sum_weights", "breaking_strain", "translate", "file_read", "file_write",
    "file_append", "file_delete", "file_exists", "has_arg", "eval_t", "run_process",
    "py_lower_expr", "count_sub", "list_index", "list_diff", "replace", "escape_nl",
    "split", "contains", "substr", "strlen", "len", "append", "pop", "keys", "has_key",
    "node_rule", "node_text", "node_children", "node_fields", "has_field", "get_field",
    "typeof", "fire_event", "list", "dict",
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
                out[k] = [x.to_dict() if isinstance(x, ASTNode) else x for x in v]
            else:
                out[k] = v
        return out
