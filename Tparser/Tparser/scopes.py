class Scope:
    def __init__(self, name, kind, parent=None):
        self.name = name
        self.kind = kind          # 'project', 'directory', 'file', 'namespace', 'class', 'proc', 'application'
        self.parent = parent
        self.members = {}         # name -> (entry_kind, payload)
        self.visible_scopes = []  # e.g., stdlib file scopes visible everywhere

    def resolve(self, name):
        # 1. Walk lexical parent chain (proc -> class -> namespace -> file -> directory -> project)
        s = self
        while s:
            if name in s.members:
                return (s, s.members[name])
            # Check attached visible scopes (like stdlib files) at this level
            for vis in s.visible_scopes:
                if name in vis.members:
                    return (vis, vis.members[name])
            s = s.parent
        return (None, None)

    def resolve_path(self, parts):
        """Resolve a dot-separated path like ['stdlib', 'Person', 'name'] or ['Peter', 'name']."""
        if not parts:
            return (None, None)

        curr_scope, entry = self.resolve(parts[0])
        if curr_scope is None:
            return (None, None)

        for part in parts[1:]:
            kind, payload = entry
            target_scope = None

            if isinstance(payload, Scope):
                target_scope = payload
            elif kind == 'instance':
                # payload is type name; resolve type to get its Scope
                _, type_entry = self.resolve(payload)
                if type_entry and isinstance(type_entry[1], Scope):
                    target_scope = type_entry[1]

            if target_scope and part in target_scope.members:
                curr_scope = target_scope
                entry = target_scope.members[part]
            else:
                return (None, None)

        return (curr_scope, entry)
