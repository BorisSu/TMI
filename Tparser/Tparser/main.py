import sys
import os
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

def main():
    if len(sys.argv) < 2:
        print('Usage: python main.py <projdir>')
        sys.exit(1)

    proj_dir = sys.argv[1]
    proj = Project()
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

    # Pass 2: Verify references, dot-paths, types, and associations across all files
    for fc in file_containers:
        fc.parser.verify()

    # Summary Output
    print(f'=== PROJECT: {proj.name} ({proj_dir}) ===')
    print('directories:', list(proj.directories.keys()))
    print('files:', list(proj.files.keys()))
    print('communicators:', list(proj.communicators.keys()))

    for fc in file_containers:
        rel_path = os.path.relpath(fc.filepath, proj_dir)
        print(f'\n--- FILE: {rel_path} (container: {fc.name}) ---')
        if fc.reader or fc.writer:
            print(f'  reader: {fc.reader}, writer: {fc.writer}')
        for item in fc.parser.info:
            print(' ', item)

        lines = fc.source.splitlines()
        print_messages('errors',   fc.parser.errors,   lines)
        print_messages('warnings', fc.parser.warnings, lines)

if __name__ == '__main__':
    main()
