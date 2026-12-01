from lexer   import lex
from library import Library, LibraryParser
from module  import Module,  ModuleParser

def print_messages(label, items, source_lines=None, max_src=60):
    print(f'{label}:')
    if not items:
        print('  no')
        return
    for item in items:
        if isinstance(item, tuple) and len(item) == 3:
            line, col, msg = item
            src = ''
            if source_lines and 0 < line <= len(source_lines):
                src = source_lines[line-1].strip()
                if len(src) > max_src:
                    src = src[:max_src-3] + '...'
            tail = f'; SOURCE: "{src}"' if src else ''
            print(f'  ({line},{col}): {msg}{tail}')
        else:
            print(f'  {item}')

mod_src = open('mod_usermod.txt', encoding='utf-8').read()
lib_src = open('lib_stdlib.txt', encoding='utf-8').read()

lib = Library('stdlib')
LibraryParser(lex(lib_src), lib).parse()

mod = Module('usermod', lib)
mp = ModuleParser(lex(mod_src), mod)
mp.parse()

print('=== LIBRARY ===')
print('enums:', lib.enums)
print('infos:', {', '.join(sorted(k)): v['params'] for k, v in lib.infos.items()})
print('communicators:', list(lib.communicators))
print('members:', list(lib.scope.members))

print('\n=== MODULE ===')
print('reader:', mod.reader, 'writer:', mod.writer)
for c in mp.info:
    print(' ', c)

mod_lines = mod_src.splitlines()
lib_lines = lib_src.splitlines()

print_messages('errors',   mp.errors,   mod_lines)
print_messages('warnings', mp.warnings, mod_lines)