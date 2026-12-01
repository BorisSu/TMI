class Scope:
    def __init__(self, name, kind, parent=None):
        self.name, self.kind, self.parent = name, kind, parent
        self.members = {}
    def resolve(self, name):
        s = self
        while s:
            if name in s.members: return (s, s.members[name])
            s = s.parent
        return (None, None)
    def all_hits(self, name):
        hits, s = [], self
        while s:
            if name in s.members: hits.append((s.name, s.members[name]))
            s = s.parent
        return hits