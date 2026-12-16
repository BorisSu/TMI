class Scope:
    def __init__(self, name, kind, parent=None):
        self.name = name
        self.kind = kind          # 'project', 'directory', 'file', 'namespace', 'class', 'proc', 'application'
        self.parent = parent
        self.members = {}         # name -> (entry_kind, payload)
        self.visible_scopes = []  # e.g., stdlib file scopes visible everywhere

    def resolve(self, name):
        # Walk lexical parent and inheritance, with cycle protection
        seen = set()
        def walk(s, depth=0):
            if s is None or depth > 20 or id(s) in seen:
                return (None, None)
            seen.add(id(s))
            if name in getattr(s, "members", {}):
                return (s, s.members[name])
            for vis in getattr(s, "visible_scopes", []):
                r = walk(vis, depth + 1)
                if r[0] is not None:
                    return r
            return walk(getattr(s, "parent", None), depth + 1)
        return walk(self)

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
