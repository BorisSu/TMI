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
    string_literal;
    string;
    char_literal;
    char;
    int_literal;
};

// ----------------------------------------------------------------------------
// 2. Types, Operators & Expressions
// ----------------------------------------------------------------------------
lexunion pointer_stars
{
    "**";
    "*";
    "&";
    void;
};

lexunion unary_op
{
    "*";
    "&";
    "!";
    "++";
    "--";
    "+";
    "-";
};

lexunion arith_op
{
    "+=";
    "-=";
    "*=";
    "/=";
    "%=";
    "%";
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

lexunion logical_op
{
    "&&";
    "||";
};

lexunion binary_op
{
    logical_op;
    compare_op;
    arith_op;
};

lexunion op_token
{
    "==";
    "!=";
    "<=";
    ">=";
    "&&";
    "||";
    "+=";
    "-=";
    "*=";
    "/=";
    "%=";
    "++";
    "--";
    "+";
    "-";
    "*";
    "/";
    "%";
    "=";
    "<";
    ">";
    "!";
};

sentence paren_expr
{
    "(";
    code_expression inner;
    ")";
};

sentence bracket_init
{
    "[";
    lexunion
    {
        act_par_list;
        void;
    };
    "]";
};

sentence brace_init
{
    "{";
    lexunion
    {
        act_par_list;
        void;
    };
    "}";
};

sentence new_expr
{
    "new";
    identifier type_name;
    pointer_stars ptr_mod;
    lexunion
    {
        sentence { "["; code_expression; "]"; };
        parameter_list;
        void;
    };
};

lexunion atom
{
    literal;
    paren_expr;
    bracket_init;
    new_expr;
    identifier;
};

sentence unary_expr
{
    lexunion
    {
        unary_op;
        void;
    };
    atom base;
};

lexunion postfix_op
{
    sentence { "."; identifier; };
    sentence { "->"; identifier; };
    sentence { "["; code_expression; "]"; };
    parameter_list;
    "++";
    "--";
};

sentence postfix_expr
{
    unary_expr base;
    postfix_op.. posts;
};

lexunion primary_expr
{
    postfix_expr;
};

sentence code_expression
{
    postfix_expr left;
    sentence
    {
        binary_op op;
        postfix_expr right;
    }.. rest;
};

lexunion initializer
{
    code_expression;
    brace_init;
};

// ----------------------------------------------------------------------------
// 3. Declarations, Calls, Control Statements & Inline Assembly
// ----------------------------------------------------------------------------
sentence type_arg_list
{
    "(";
    lexunion
    {
        sentence
        {
            identifier;
            pointer_stars;
            sentence { ","; identifier; pointer_stars; }.. more;
        };
        void;
    };
    ")";
};

sentence var_declaration
{
    lexunion
    {
        sentence
        {
            identifier type_name;
            "(";
            "*";
            identifier var_name;
            ")";
            type_arg_list;
            lexunion
            {
                sentence { "="; code_expression; };
                void;
            };
            ";";
        };
        sentence
        {
            identifier type_name;
            pointer_stars ptr_mod;
            identifier var_name;
            sentence { "["; code_expression; "]"; }.. dims;
            lexunion
            {
                sentence { "="; initializer init; };
                parameter_list;
                void;
            };
            ";";
        };
    };
};

sentence act_par_list
{
    code_expression par;
    sentence
    {
        ",";
        code_expression;
    }.. more;
};

sentence parameter_list
{
    "(";
    lexunion
    {
        act_par_list;
        void;
    };
    ")";
};

sentence code_call
{
    identifier func_name;
    parameter_list args;
    ";";
};

sentence code_method
{
    identifier obj;
    lexunion
    {
        ".";
        "->";
    };
    identifier method_name;
    parameter_list args;
    ";";
};

sentence code_block;

sentence code_if
{
    "if";
    "(";
    code_expression cond;
    ")";
    code_block then_branch;
    lexunion
    {
        sentence
        {
            "else";
            code_block else_branch;
        };
        void;
    };
};

sentence code_while
{
    "while";
    "(";
    code_expression cond;
    ")";
    lexunion
    {
        code_block body;
        ";";
    };
};

sentence code_return
{
    "return";
    lexunion
    {
        code_expression expr;
        void;
    };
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
    lexunion
    {
        sentence
        {
            "for";
            "(";
            for_init init;
            code_expression cond;
            ";";
            code_expression step;
            ")";
            code_block body;
        };
        sentence
        {
            "for";
            "(";
            identifier;
            identifier;
            "in";
            postfix_expr;
            ")";
            code_block body;
        };
    };
};

lexunion asm_atom
{
    identifier;
    literal;
    "[";
    "]";
    "(";
    ")";
    ",";
    ":";
    "+";
    "-";
    "*";
    op_token;
};

sentence asm_block
{
    "{";
    asm_atom.. asm_instructions;
    "}";
};

sentence code_asm
{
    "_asm";
    asm_block body;
};

sentence code_break
{
    "break";
    ";";
};

sentence code_continue
{
    "continue";
    ";";
};

sentence code_delete
{
    "delete";
    lexunion
    {
        sentence { "["; "]"; };
        void;
    };
    postfix_expr target;
    ";";
};

sentence code_throw
{
    "throw";
    code_expression;
    ";";
};

sentence code_case
{
    "case";
    code_expression;
    ":";
    control_statement.. body;
};

sentence code_default
{
    "default";
    ":";
    control_statement.. body;
};

sentence code_switch
{
    "switch";
    "(";
    code_expression cond;
    ")";
    "{";
    lexunion
    {
        code_case;
        code_default;
    }.. arms;
    "}";
};

sentence code_do
{
    "do";
    code_block body;
    lexunion
    {
        sentence
        {
            "while";
            "(";
            code_expression;
            ")";
            ";";
        };
        void;
    };
};

sentence formal_param
{
    lexunion
    {
        sentence
        {
            identifier param_type;
            "(";
            "*";
            identifier param_name;
            ")";
            type_arg_list;
        };
        sentence
        {
            identifier param_type;
            pointer_stars ptr_mod;
            identifier param_name;
            lexunion
            {
                sentence { "="; code_expression; };
                void;
            };
        };
    };
};

sentence code_try
{
    "try";
    code_block body;
    "catch";
    "(";
    formal_param;
    ")";
    code_block handler;
};

lexunion control_statement
{
    var_declaration;
    code_if;
    code_while;
    code_for;
    code_switch;
    code_do;
    code_try;
    code_return;
    code_break;
    code_continue;
    code_delete;
    code_throw;
    code_method;
    code_call;
    code_asm;
    expr_statement;
    code_block;
};

sentence code_block
{
    "{";
    control_statement.. statements;
    "}";
    lexunion
    {
        ";";
        void;
    };
};

sentence formal_param_list
{
    "(";
    lexunion
    {
        sentence
        {
            formal_param;
            sentence { ","; formal_param; }.. more;
        };
        void;
    };
    ")";
};

sentence cfunction_definition
{
    identifier ret_type;
    pointer_stars ret_ptr;
    identifier func_name;
    formal_param_list params;
    code_block body;
};

sentence class_access
{
    lexunion { "public"; "private"; "protected"; };
    ":";
};

sentence class_field
{
    identifier ftype;
    pointer_stars;
    identifier fname;
    ";";
};

sentence class_method
{
    identifier rtype;
    pointer_stars;
    identifier mname;
    formal_param_list params;
    code_block body;
};

sentence class_ctor
{
    identifier mname;
    formal_param_list params;
    code_block body;
};

sentence class_dtor
{
    "~";
    identifier mname;
    "(";
    ")";
    code_block body;
};

sentence class_operator
{
    identifier rtype;
    pointer_stars;
    "operator";
    op_token;
    formal_param_list params;
    code_block body;
};

lexunion class_member
{
    class_access;
    class_field;
    class_dtor;
    class_operator;
    class_ctor;
    class_method;
};

sentence code_class
{
    lexunion { "class"; "struct"; } kind;
    identifier cname;
    lexunion
    {
        sentence { ":"; identifier base; };
        void;
    };
    "{";
    class_member.. members;
    "}";
    ";";
};

// ----------------------------------------------------------------------------
// 4. Executable Lexer Interface of `Cpp_processor`
// ----------------------------------------------------------------------------
Cpp_processor::{
    lexer implicit lit_int(sentence int_literal val);
    lexer implicit lit_float(sentence float_literal val);
    lexer implicit lit_char(sentence char_literal val);
    lexer implicit decl(sentence var_declaration d);
    lexer implicit expr(sentence expr_statement s);
    lexer implicit call(sentence code_call c);
    lexer implicit method(sentence code_method m);
    lexer implicit block(sentence code_block b);
    lexer implicit func_def(sentence cfunction_definition fn);

    lexer if(sentence code_if stmt);
    lexer while(sentence code_while stmt);
    lexer for(sentence code_for stmt);
    lexer return(sentence code_return stmt);
    lexer switch(sentence code_switch stmt);
    lexer do(sentence code_do stmt);
    lexer delete(sentence code_delete stmt);
    lexer try(sentence code_try stmt);
    lexer class(sentence code_class stmt);

    lexer _asm(sentence code_asm asm_stmt)
    {
        _reader := Asm_processor;
        Asm_processor::execute_asm(asm_stmt.body);
        _reader := Cpp_processor;
    };

    enum controlling (lexer) { decl, expr, call, method, block, if, while, for, return, switch, do, delete, try, class, _asm };
};
