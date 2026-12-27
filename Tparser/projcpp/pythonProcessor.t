_reader := Programmer;

communicator Python_processor;
communicator TEmitter_processor;

Python_processor::{
    using lexicals;

    sentence py_import { "import"; identifier mod; ";"; };
    sentence py_def { "def"; identifier fname; "("; to_rparen params; ")"; "{"; to_rbrace body; "}"; ";"; };
    sentence py_for { "for"; to_lbrace header; "{"; to_rbrace body; "}"; ";"; };
    sentence py_try_except { "try"; "{"; to_rbrace tbody; "}"; "except"; identifier exc; "{"; to_rbrace ebody; "}"; ";"; };
    sentence py_if_main { "if"; "__name__"; "=="; string_literal main_str; "{"; to_rbrace body; "}"; ";"; };
    sentence py_if { "if"; to_lbrace cond; "{"; to_rbrace body; "}"; ";"; };
    sentence py_assert { "assert"; to_semicolon expr; ";"; };
    sentence py_raise { "raise"; to_semicolon expr; ";"; };
    sentence py_return { "return"; to_semicolon expr; ";"; };
    sentence py_assign { identifier vname; "="; to_semicolon expr; ";"; };
    sentence py_call { identifier fn; "("; to_rparen args; ")"; ";"; };

    lexer implicit sem_import(sentence py_import s) { # semantics("sem_py_import"); };
    lexer implicit sem_def(sentence py_def s) { # semantics("sem_py_def"); };
    lexer implicit sem_for(sentence py_for s) { # semantics("sem_py_for"); };
    lexer implicit sem_try(sentence py_try_except s) { # semantics("sem_py_try"); };
    lexer implicit sem_main(sentence py_if_main s) { # semantics("sem_py_main"); };
    lexer implicit sem_if(sentence py_if s) { # semantics("sem_py_if"); };
    lexer implicit sem_assert(sentence py_assert s) { # semantics("sem_py_assert"); };
    lexer implicit sem_raise(sentence py_raise s) { # semantics("sem_py_raise"); };
    lexer implicit sem_return(sentence py_return s) { # semantics("sem_py_return"); };
    lexer implicit sem_assign(sentence py_assign s) { # semantics("sem_py_assign"); };
    lexer implicit sem_call(sentence py_call s) { # semantics("sem_py_call"); };
};

TEmitter_processor::{
    lexer emit_import(entity s) {
        # semantics("sem_py_import");
        # return "// import " + node_text(get_field(s, "mod"));
    };
    lexer emit_def(entity s) {
        # semantics("sem_py_def");
        string fn = node_text(get_field(s, "fname"));
        string raw_p = node_text(get_field(s, "params"));
        string t_params = "";
        if (raw_p != "") {
            t_params = "entity " + replace(raw_p, ",", ", entity");
        }
        string inner = translate(node_text(get_field(s, "body")), "Python_processor", "TEmitter_processor");
        # return "proc " + fn + "(" + t_params + ") {\n" + inner + "\n};";
    };
    lexer emit_for(entity s) {
        # semantics("sem_py_for");
        string inner = translate(node_text(get_field(s, "body")), "Python_processor", "TEmitter_processor");
        # return "for (" + py_lower_expr(node_text(get_field(s, "header"))) + ") {\n" + inner + "\n}";
    };
    lexer emit_try(entity s) {
        # semantics("sem_py_try");
        string tb = translate(node_text(get_field(s, "tbody")), "Python_processor", "TEmitter_processor");
        string eb = translate(node_text(get_field(s, "ebody")), "Python_processor", "TEmitter_processor");
        # return "try {\n" + tb + "\n} catch (string e) {\n" + eb + "\n}";
    };
    lexer emit_main(entity s) {
        # semantics("sem_py_main");
        string mb = translate(node_text(get_field(s, "body")), "Python_processor", "TEmitter_processor");
        # return mb;
    };
    lexer emit_if(entity s) {
        # semantics("sem_py_if");
        string ib = translate(node_text(get_field(s, "body")), "Python_processor", "TEmitter_processor");
        # return "if (" + py_lower_expr(node_text(get_field(s, "cond"))) + ") {\n" + ib + "\n}";
    };
    lexer emit_assert(entity s) {
        # semantics("sem_py_assert");
        # return "// assert: " + py_lower_expr(node_text(get_field(s, "expr")));
    };
    lexer emit_raise(entity s) {
        # semantics("sem_py_raise");
        # return 'throw "AssertionError";';
    };
    lexer emit_return(entity s) {
        # semantics("sem_py_return");
        # return "=> " + py_lower_expr(node_text(get_field(s, "expr"))) + ";";
    };
    lexer emit_assign(entity s) {
        # semantics("sem_py_assign");
        string vn = node_text(get_field(s, "vname"));
        string ex = py_lower_expr(node_text(get_field(s, "expr")));
        # return "# " + vn + " = " + ex + ";";
    };
    lexer emit_call(entity s) {
        # semantics("sem_py_call");
        string fn = node_text(get_field(s, "fn"));
        string ag = py_lower_expr(node_text(get_field(s, "args")));
        # return "# " + fn + "(" + ag + ");";
    };
};
