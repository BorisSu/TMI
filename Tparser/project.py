import os
from scopes import Scope

class Project:
    def __init__(self, name='root'):
        self.name = name
        self.scope = Scope(name, 'project')
        self.directories = {}    # norm_path -> Scope('directory')
        self.files = {}          # stem_name -> FileContainer (or list if duplicate stems)
        self.file_list = []      # ordered list of all FileContainer objects
        self.communicators = {}

    def get_or_create_dir(self, dir_path, root_dir=None):
        norm = os.path.normpath(dir_path)
        if norm in self.directories:
            return self.directories[norm]

        parent_scope = self.scope
        if root_dir and os.path.normpath(root_dir) != norm:
            parent_dir = os.path.dirname(norm)
            if parent_dir and parent_dir != norm:
                parent_scope = self.get_or_create_dir(parent_dir, root_dir)

        dir_name = os.path.basename(norm) or norm
        dir_scope = Scope(dir_name, 'directory', parent_scope)
        self.directories[norm] = dir_scope
        parent_scope.members[dir_name] = ('directory', dir_scope)
        return dir_scope

    def register_file(self, filepath, root_dir=None):
        dir_path = os.path.dirname(filepath) or '.'
        dir_scope = self.get_or_create_dir(dir_path, root_dir=root_dir)

        base = os.path.basename(filepath)
        stem = os.path.splitext(base)[0]

        file_container = FileContainer(stem, filepath, self, dir_scope)
        self.files[stem] = file_container
        self.file_list.append(file_container)

        # Register in containing directory AND globally in project so file names are known everywhere
        dir_scope.members[stem] = ('file', file_container.scope)
        self.scope.members[stem] = ('file', file_container.scope)

        # Content of files whose name starts with 'stdlib' is visible everywhere
        if stem.startswith('stdlib'):
            self.scope.visible_scopes.append(file_container.scope)

        return file_container

    def load_directory(self, root_dir, extensions=('.t', '.txt', '.md')):
        """Recursively discover and register all T source files in root_dir."""
        if not os.path.isdir(root_dir):
            raise FileNotFoundError(f'Project directory not found: {root_dir}')

        root_norm = os.path.normpath(root_dir)
        self.name = os.path.basename(root_norm) or root_norm
        self.scope.name = self.name
        self.get_or_create_dir(root_norm, root_dir=root_norm)

        discovered = []
        for current_root, dirs, files in os.walk(root_norm):
            dirs.sort()
            files.sort()
            for fname in files:
                if fname.lower().endswith(extensions):
                    discovered.append(os.path.join(current_root, fname))

        # Sort so stdlib* files are registered and parsed first
        discovered.sort(key=lambda p: (0 if os.path.basename(p).startswith('stdlib') else 1, p))

        for fpath in discovered:
            self.register_file(fpath, root_dir=root_norm)

        return self.file_list


class FileContainer:
    def __init__(self, name, filepath, project, dir_scope):
        self.name = name
        self.filepath = filepath
        self.project = project
        self.scope = Scope(name, 'file', dir_scope)

        # Register Language T predefined references (Spec 2.6, Table on p. 11)
        self.scope.members['I']       = ('instance', 'Communicator')
        self.scope.members['you']     = ('instance', 'Communicator')
        self.scope.members['_reader'] = ('instance', 'Communicator')
        self.scope.members['_writer'] = ('instance', 'Communicator')
        self.scope.members['_read']   = ('instance', 'event')
        self.scope.members['_write']  = ('instance', 'event')

        self.reader = None
        self.writer = None
        self.reader_scope = None
        self.source = ''
        self.parser = None
