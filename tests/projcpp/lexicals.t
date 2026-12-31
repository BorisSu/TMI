// ============================================================================
//  Part 1: C++ Subset — Lexical Grammar & Executable Lexers (cpp_lexers.t)
// ============================================================================

communicator Programmer;
communicator Asm_processor;
communicator Cpp_processor;

_reader := Cpp_processor;
_writer := Programmer;

// ----------------------------------------------------------------------------
// 1. Primitive Lexical Elements & Literals
// ----------------------------------------------------------------------------
typedef " " blank;

lexunion blanks
{
    void;
    blank..;
};

lexunion sign
{
    "+";
    "-";
    void;
};

sentence identifier
{
    letter;
    lexunion
    {
        letter;
        digit;
        "_";
    }.. rest[0..31];
};

sentence int_literal
{
    sign;
    digit.. digits;
};

sentence float_literal
{
    sign;
    digit.. int_part;
    ".";
    digit.. frac_part;
};

sentence char_literal
{
    "'";
    character ch;
    "'";
};

lexunion literal
{
    float_literal;
    int_literal;
    char_literal;
    string_literal;
};

// ----------------------------------------------------------------------------
// 2. Types, Operators & Expressions
// ----------------------------------------------------------------------------
lexunion base_type_specifier
{
    "char";
    "int";
    "float";
    "string";
    "void";
};

lexunion pointer_stars
{
    void;
    "**";
    "*";
    sentence { blanks; "*"; }..;
};

lexunion unary_op
{
    "*";
    "&";
    "+";
    "-";
};

lexunion arith_op
{
    "+=";
    "-=";
    "*=";
    "/=";
    "+";
    "-";
    "*";
    "/";
    "=";
};

lexunion compare_op
{
    "==";
    "!=";
    "<=";
    ">=";
    "<";
    ">";
};

lexunion binary_op
{
    arith_op;
    compare_op;
};

lexunion primary_expr
{
    literal;
    sentence { identifier; blanks; "++"; };
    sentence { identifier; blanks; "--"; };
    identifier;
    sentence { unary_op; blanks; identifier; };
};

sentence code_expression
{
    primary_expr left;
    sentence
    {
        blanks;
        binary_op op;
        blanks;
        primary_expr right;
    }.. rest;
};

// ----------------------------------------------------------------------------
// 3. Declarations, Calls, Control Statements & Inline Assembly
// ----------------------------------------------------------------------------
sentence var_declaration
{
    base_type_specifier var_type;
    pointer_stars ptr_mod;
    blanks;
    identifier var_name;
    lexunion
    {
        void;
        sentence { blanks; "="; blanks; code_expression init; };
    };
    ";";
};

sentence act_par_list
{
    code_expression par;
    sentence
    {
        blanks;
        ",";
        blanks;
        code_expression;
    }.. more;
};

sentence parameter_list
{
    "(";
    blanks;
    lexunion
    {
        void;
        act_par_list;
    };
    blanks;
    ")";
};

sentence code_call
{
    identifier func_name;
    parameter_list args;
    ";";
};

sentence code_block;

sentence code_if
{
    "if";
    blanks;
    "(";
    code_expression cond;
    ")";
    blanks;
    code_block then_branch;
    lexunion
    {
        void;
        sentence
        {
            blanks;
            "else";
            blanks;
            code_block else_branch;
        };
    };
};

sentence code_while
{
    "while";
    blanks;
    "(";
    code_expression cond;
    ")";
    blanks;
    code_block body;
};

sentence code_return
{
    "return";
    blanks;
    code_expression expr;
    ";";
};

sentence expr_statement
{
    code_expression expr;
    ";";
};

lexunion for_init
{
    var_declaration;
    expr_statement;
    ";";
};

sentence code_for
{
    "for";
    blanks;
    "(";
    blanks;
    for_init init;
    blanks;
    code_expression cond;
    ";";
    blanks;
    code_expression step;
    ")";
    blanks;
    code_block body;
};

sentence asm_block
{
    "{";
    character.. asm_instructions;
    "}";
};

sentence code_asm
{
    "_asm";
    blanks;
    asm_block body;
};

lexunion control_statement
{
    var_declaration;
    code_if;
    code_while;
    code_for;
    code_return;
    code_call;
    code_asm;
    expr_statement;
    code_block;
};

sentence code_block
{
    "{";
    blanks;
    control_statement.. statements;
    blanks;
    "}";
};

sentence formal_param
{
    base_type_specifier param_type;
    pointer_stars ptr_mod;
    blanks;
    identifier param_name;
};

sentence formal_param_list
{
    "(";
    blanks;
    lexunion
    {
        void;
        sentence
        {
            formal_param;
            sentence { blanks; ","; blanks; formal_param; }.. more;
        };
    };
    blanks;
    ")";
};

sentence cfunction_definition
{
    base_type_specifier ret_type;
    pointer_stars ret_ptr;
    blanks;
    identifier func_name;
    formal_param_list params;
    blanks;
    code_block body;
};

// ----------------------------------------------------------------------------
// 4. Executable Lexer Interface of `Cpp_processor`
//    - `implicit` lexers trigger by syntactic shape (literals, calls, exprs)
//    - Named lexers trigger by leading keyword (`if`, `while`, `return`, `_asm`)
// ----------------------------------------------------------------------------
Cpp_processor::{
    // Shape-based implicit lexers
    lexer implicit lit_int(sentence int_literal val);
    lexer implicit lit_float(sentence float_literal val);
    lexer implicit lit_char(sentence char_literal val);
    lexer implicit decl(sentence var_declaration d);
    lexer implicit expr(sentence expr_statement s);
    lexer implicit call(sentence code_call c);
    lexer implicit block(sentence code_block b);
    lexer implicit func_def(sentence cfunction_definition fn);

    // Keyword-anchored executable lexers
    lexer if(sentence code_if stmt);
    lexer while(sentence code_while stmt);
    lexer for(sentence code_for stmt);
    lexer return(sentence code_return stmt);

    // Inline assembly lexer delegating to `Asm_processor`
    lexer _asm(sentence code_asm asm_stmt)
    {
        _reader := Asm_processor;
        Asm_processor::execute_asm(asm_stmt.body);
        _reader := Cpp_processor;
    };

    // Dispatch enumeration of statement lexers
    enum controlling (lexer) { decl, expr, call, block, if, while, for, return, _asm };
};
