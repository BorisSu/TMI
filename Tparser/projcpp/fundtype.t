// ============================================================================
//  Part 2: C++ Subset — Basic Types, Lexical Pointers & Processor (cpp_types.t)
// ============================================================================

_reader := Cpp_processor;
_writer := Programmer;

// ----------------------------------------------------------------------------
// 1. Storage, Memory & Lexical Pointer Constructors (`storage_object`)
// ----------------------------------------------------------------------------
class byte;
class address;

class storage_object
{
    address addr;
    int size;
};

array memory byte[0x10000];

storage_object::{
    // Constant lexical expressions translating `T*`, `T * *`, and `T**`
    // into pointer type entities without templates.
    lexer *(sentence { blanks; "*"; });
    lexer **(sentence { blanks; "**"; });

    // Pointer operations bound to resulting pointer entities
    extern proc *(this, out storage_object obj);
    extern proc &(storage_object, out storage_object* ptr);
    app proc +(int addend, out storage_object* res)/priority(+12);
    app proc -(int subtrahend, out storage_object* res)/priority(+12);
    app proc [](int index, out storage_object elem);
    proc =(storage_object* src)/priority(+2);
};

// ----------------------------------------------------------------------------
// 2. Fundamental Types: bool, char, int, float
// ----------------------------------------------------------------------------
enum bool { false, true };

// --- char ---
class char : storage_object;

char::{
    info <<compare>> {==, !=, <, >, <=, >=} (char op2)/priority(+10);
    proc to_int(out int code);
    proc = (char src)/priority(+2);
};

// --- int ---
class int : storage_object;

int::{
    info <<compare>> {==, !=, <, >, <=, >=} (int op2)/priority(+10);

    proc + (int op2, out int sum)/priority(+12);
    proc - (int op2, out int diff)/priority(+12);
    proc * (int op2, out int prod)/priority(+13);
    proc / (int op2, out int quot)/priority(+13);
    proc = (int src)/priority(+2);
};

// --- float ---
class float : storage_object;

float::{
    info <<compare>> {==, !=, <, >, <=, >=} (float op2)/priority(+10);
    proc from_int(int src);

    proc + (float op2, out float sum)/priority(+12);
    proc - (float op2, out float diff)/priority(+12);
    proc * (float op2, out float prod)/priority(+13);
    proc / (float op2, out float quot)/priority(+13);
    proc = (float src)/priority(+2);
};

// ----------------------------------------------------------------------------
// 3. C++ Functions & Low-Level Assembler Routines
// ----------------------------------------------------------------------------
class cfunction
{
    cfunction_definition def;
    proc execute(parameter_list args);
};

class afunction
{
    asm_block body;
    proc execute();
};

union function
{
    cfunction cf;
    afunction af;
};

Asm_processor::{
    proc execute_asm(sentence asm_block code);
};

// ----------------------------------------------------------------------------
// 4. Runtime State & Expression / Condition Processors of `Cpp_processor`
// ----------------------------------------------------------------------------
Cpp_processor::{
    address IP;              // Instruction pointer into code_segment
    char* code_segment;      // Source code storage (uses `lexer *` on char)
    char* data_segment;      // Global/static data storage
    char* stack_segment;     // Automated local variables stack

    // Evaluates arithmetic, pointer (*, &, +, -), and assignment expressions
    rule expression_processor(sentence code_expression expr, out storage_object result);

    // Evaluates `info <<compare>>` statements (`==`, `!=`, `<`, `>`, `<=`, `>=`)
    // on two evaluated `storage_object` operands and returns `true` or `false`
    rule condition_processor(sentence code_expression cond_expr, out bool result)
    {
        storage_object lhs;
        storage_object rhs;

        expression_processor(cond_expr.left, lhs);
        expression_processor(cond_expr.rest.right, rhs);

        // Dispatch comparison `info` routine on `lhs` against `rhs`
        // and map the resulting lexical predicate (`==`, `!=`, `<`, `>`, `<=`, `>=`)
        // to boolean `true` or `false`.
        switch (cond_expr.rest.op)
        {
            case "==":
                if (lhs == rhs) result = true; else result = false;
                break;
            case "!=":
                if (lhs != rhs) result = true; else result = false;
                break;
            case "<":
                if (lhs < rhs) result = true; else result = false;
                break;
            case ">":
                if (lhs > rhs) result = true; else result = false;
                break;
            case "<=":
                if (lhs <= rhs) result = true; else result = false;
                break;
            case ">=":
                if (lhs >= rhs) result = true; else result = false;
                break;
        };
    };

    // Program entry point invoked by external user command
    proc execute_program(char** filelist, int filenum, char** arglist, int argnum);

    // Execution bodies of statement & control lexers
    // (All statements inside `lexer` and `rule` bodies execute directly without `#`)
    lexer implicit expr(sentence expr_statement s)
    {
        storage_object tmp;
        expression_processor(s.expr, tmp);
    };

    lexer implicit block(sentence code_block b)
    {
        // Sequentially dispatches each `control_statement` in `b.statements`
        // to the matching `lexer` in `controlling`.
    };

    lexer if(sentence code_if stmt)
    {
        bool cond_res;
        condition_processor(stmt.cond, cond_res);
        if (cond_res == true)
            block(stmt.then_branch);
        else
            block(stmt.else_branch);
    };

    lexer while(sentence code_while stmt)
    lexer for(sentence code_for stmt);
    lexer return(sentence code_return stmt);
    lexer delete(sentence code_delete stmt);
    lexer func_def(sentence code_func_def stmt);
    {
        bool cond_res;
        condition_processor(stmt.cond, cond_res);
        while (cond_res == true)
        {
            block(stmt.body);
            condition_processor(stmt.cond, cond_res);
        };
    };
};

// External causal trigger: user launches `Cpp_processor::execute_program`
proc user_start_program();
user_start_program() => Cpp_processor::execute_program();
