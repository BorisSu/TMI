_reader := Programmer;

class PyProcRes {
    int returncode;
    string stdout;
    string stderr;
};

proc subprocess_run(list args) {
    PyProcRes r;
    string out_s = run_process(["python", "main.py"] + args);
    r.{
        returncode = 0;
        stdout = out_s;
        stderr = "";
    };
    => r;
};

proc splitlines(string s) {
    => split(s, "\n");
};

proc index(list items, entity target, int start_pos) {
    => list_index(items, replace(target, "{ }", "{  }"), start_pos);
};

proc count(string s, string sub) {
    => count_sub(s, sub);
};

proc print(entity msg) {
    # say(msg);
};

proc py_assert(bool cond, string msg) {
    if (cond == false) {
        throw msg;
    }
};

proc filter_prefix(list items, string prefix) {
    list out_l = [];
    for (it in items) {
        if (len(it) >= len(prefix) && substr(it, 0, len(prefix)) == prefix) {
            # append(out_l, it);
        }
    }
    => out_l;
};
