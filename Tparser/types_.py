class Type:
    def __init__(self, name, kind):
        self.name = name
        self.kind = kind  # 'class', 'enum', 'proc', 'fundamental'

FUNDAMENTAL = {
    t: Type(t, 'fundamental')
    for t in ('int', 'float', 'double', 'char', 'bool', 'string', 'byte', 'bit', 'object', 'entity', 'event', 'text')
}

def compatible(actual, formal):
    """Check compatibility of actual type with formal parameter/field type."""
    if actual is None or formal is None:
        return True
    if actual == formal:
        return True
    if formal in ('entity', 'object', 'Object'):
        return True
    if formal in FUNDAMENTAL and actual in FUNDAMENTAL:
        return (formal, actual) in {
            ('float', 'int'),
            ('double', 'float'),
            ('double', 'int'),
            ('float', 'double'),
            ('int', 'char'),
            ('int', 'bit'),
            ('string', 'char'),
        }
    return False
