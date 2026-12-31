import sys
import os
import json
from lexer   import lex
from project import Project
from module  import ModuleParser

def print_messages(label, items, source_lines=None, max_src=60):
    print(f'  {label}:')
    if not items:
        print('    no')
        return
    for item in items:
        line, col, msg = item
        src = ''
        if source_lines and line and 0 < line <= len(source_lines):
            src = source_lines[line - 1].strip()
            if len(src) > max_src:
                src = src[:max_src - 3] + '...'
        tail = f'; SOURCE: "{src}"' if src else ''
        print(f'    ({line},{col}): {msg}{tail}')

def export_json(proj, proj_dir, file_containers):
    data = {
        'project': proj.name,
        'root_dir': proj_dir,
        'directories': list(proj.directories.keys()),
        'communicators': list(proj.communicators.keys()),
        'files': []
    }
    for fc in file_containers:
        data['files'].append({
            'name': fc.name,
            'path': os.path.relpath(fc.filepath, proj_dir),
            'reader': fc.reader,
            'writer': fc.writer,
            'ast': [node.to_dict() for node in fc.parser.ast],
            'info': [list(x) for x in fc.parser.info],
            'errors': [{'line': l, 'col': c, 'message': m} for l, c, m in fc.parser.errors],
            'warnings': [{'line': l, 'col': c, 'message': m} for l, c, m in fc.parser.warnings],
        })
    print(json.dumps(data, indent=2, ensure_ascii=False))

def main():
    if len(sys.argv) < 2:
        print('Usage: python main.py <projdir> [--json]')
        sys.exit(1)

    target = sys.argv[1]
    as_json = '--json' in sys.argv[2:]
    do_run = '--run' in sys.argv[2:]
    if do_run:
        print('[MAIN] --run detected')

    proj = Project()
    focus_name = None
    if os.path.isfile(target):
        focus_name = os.path.splitext(os.path.basename(target))[0]
        proj_dir = os.path.dirname(os.path.abspath(target)) or "."
    else:
        proj_dir = os.path.abspath(target)
    file_containers = proj.load_directory(proj_dir)

    if not file_containers:
        print(f'No .t or .txt files found in {proj_dir!r}')
        sys.exit(0)

    # Pass 1: Lex and parse declarations across all files (stdlib* files go first)
    for fc in file_containers:
        with open(fc.filepath, encoding='utf-8') as f:
            fc.source = f.read()
        tokens = lex(fc.source)
        fc.parser = ModuleParser(tokens, fc)
        fc.parser.parse_decls(fc.scope)

    # Pass 2: Verify references, dot-paths, types, associations, and lexers across all files
    for fc in file_containers:
        fc.parser.verify()

    if as_json:
        export_json(proj, proj_dir, file_containers)
        return

    print(f'=== PROJECT: {proj.name} ({proj_dir}) ===')
    print('directories:', list(proj.directories.keys()))
    print('files:', list(proj.files.keys()))
    print('communicators:', list(proj.communicators.keys()))

    shown = file_containers
    if focus_name:
        shown = [fc for fc in file_containers if fc.name == focus_name] or file_containers
    for fc in shown:
        rel_path = os.path.relpath(fc.filepath, proj_dir)
        print(f'\n--- FILE: {rel_path} (container: {fc.name}) ---')
        if fc.reader or fc.writer:
            print(f'  reader: {fc.reader}, writer: {fc.writer}')
        for item in fc.parser.info:
            print(' ', item)

        lines = fc.source.splitlines()
        print_messages('errors',   fc.parser.errors,   lines)
        print_messages('warnings', fc.parser.warnings, lines)

    if do_run:
        from runner import TMIRunner
        print("\n=== RUNNING IMPERATIVE & LEXER EXECUTION ===")
        run_set = file_containers
        if focus_name:
            run_set = [fc for fc in file_containers if fc.name == focus_name] or file_containers
        TMIRunner(proj, run_set).run()

if __name__ == '__main__':
    main()
