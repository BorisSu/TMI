# ============================================================
#  types.py  — новое: типовая система для проверки
# ============================================================
class Type:
    def __init__(self, name, kind):   # kind: 'class','enum','proc','fundamental'
        self.name, self.kind = name, kind

FUNDAMENTAL = {t: Type(t, 'fundamental') for t in
               ('int','float','char','bool','string','byte','bit')}

def compatible(actual, formal):
    """Совместимость фактического типа с формальным."""
    if actual is None or formal is None: return True   # неизвестно — не ошибка
    if actual == formal: return True
    if formal in FUNDAMENTAL and actual in FUNDAMENTAL:
        return (formal, actual) in {
            ('float','int'), ('int','char'), ('int','bit'),
            ('string','char'),  # char -> string (расширение)
        }
    return False