"""ctypes wrapper for DISCOP-2 Successor Engine (engine2.so)."""
import ctypes as C, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = C.CDLL(os.path.join(HERE, 'engine2.so'))
ML = 64
NAMES = (
    'LEN HEAD LAST MAXI MINI SUM MODE NTH COUNT INDEX ADD SUB MUL DIVI MODI '
    'TAIL INIT REV SORT UNIQ DEDUP CUMSUM DIFF SINGLE RUNS TAKE DROP CONS APP '
    'FGT FLT FEQ FNE MADD MMUL MMOD MDIV MEQ POS EVERY ROT REP RANGE CONCAT ZADD ZMAX ZMUL'
).split()
F = {n: i for i, n in enumerate(NAMES)}
NF = LIB.nfn()
assert NF == len(NAMES)
AR = [LIB.sig(f, 0) for f in range(NF)]
A = [LIB.sig(f, 1) for f in range(NF)]
B = [LIB.sig(f, 2) for f in range(NF)]
R = [LIB.sig(f, 3) for f in range(NF)]
I, L = 0, 1
ip = C.POINTER(C.c_int)
sp = C.POINTER(C.c_int16)
bp = C.POINTER(C.c_uint8)

class T_(C.Structure):
    _fields_ = [('nin', C.c_int), ('ty', C.c_int * 3), ('nex', C.c_int),
                ('inp', sp), ('len', ip), ('y', sp), ('ylen', ip)]

class O_(C.Structure):
    _fields_ = (
        [('nm', C.c_int)]
        + [(k, ip) for k in ('mt', 'mo', 'mar', 'ma', 'mb', 'mr', 'msz')]
        + [('nr', C.c_int)]
        + [(k, ip) for k in ('rh', 'rslot', 'rvt', 'rt', 'ro', 'rsz')]
        + [('on', bp), ('prio', ip)]
    )

LIB.solve.argtypes = [C.POINTER(T_), C.POINTER(O_), C.c_long, C.c_int, C.c_int,
                      C.c_int, C.c_int, C.c_int, C.c_uint32, ip, C.c_int, C.POINTER(C.c_long)]
LIB.eval_tree.argtypes = [ip, C.c_int, sp, ip, ip]

def ia(x):
    return (C.c_int * max(1, len(x)))(*x)

def size(t):
    return sum(1 for k in t if k < 100)

class Ops:
    def __init__(self, macros=(), regs=(), off=(), prio=None):
        self.macros = list(macros)
        self.regs = list(regs)
        self.off = frozenset(off)
        self.prio = list(prio) if prio is not None else None
        mt, mo, rt, ro = [], [], [], []
        for m in self.macros:
            mo.append(len(mt))
            mt += m[0]
        for r in self.regs:
            ro.append(len(rt))
            rt += r[3]
        self.k = [
            ia(mt), ia(mo),
            ia([len(m[1]) for m in self.macros]),
            ia([m[1][0] for m in self.macros]),
            ia([m[1][-1] for m in self.macros]),
            ia([m[2] for m in self.macros]),
            ia([max(1, size(m[0])) for m in self.macros]),
            ia([r[0] for r in self.regs]),
            ia([r[1] for r in self.regs]),
            ia([r[2] for r in self.regs]),
            ia(rt), ia(ro),
            ia([max(1, size(r[3])) for r in self.regs]),
        ]
        self.on = (C.c_uint8 * NF)(*[f not in self.off for f in range(NF)])
        self.prio_arr = (C.c_int * NF)(*self.prio) if self.prio is not None else None
        self.c = O_(
            len(self.macros), *self.k[:7],
            len(self.regs), *self.k[7:],
            self.on,
            self.prio_arr if self.prio_arr is not None else C.cast(0, ip),
        )

def pack(lists):
    b = (C.c_int16 * (ML * max(1, len(lists))))()
    for i, l in enumerate(lists):
        for j, v in enumerate(l):
            b[i * ML + j] = v
    return b, ia([len(l) for l in lists])

def solve(ex, types, ops, budget, seed=0, maxc=14, mode=0, ih=0, islot=0):
    W = lambda v: v if isinstance(v, (list, tuple)) else [v]
    ins, il = pack([W(e[0][j]) for j in range(len(types)) for e in ex])
    y, yl = pack([W(e[1]) for e in ex]) if not mode else pack([[] for _ in ex])
    t = T_(len(types), (C.c_int * 3)(*(list(types) + [0] * (3 - len(types)))), len(ex), ins, il, y, yl)
    out = (C.c_int * 4096)()
    st = (C.c_long * 4)()
    n = LIB.solve(C.byref(t), C.byref(ops.c), budget, maxc, 10, mode, ih, islot, seed, out, 4096, st)
    return (list(out[:n]) if 0 < n < 4096 else None), dict(ops=st[0], reg=st[1], pool=st[2], goals=st[3])

def run(t, inputs):
    W = lambda v: v if isinstance(v, (list, tuple)) else [v]
    b, l = pack([W(x) for x in inputs])
    o = (C.c_int * ML)()
    n = LIB.eval_tree(ia(t), len(inputs), b, l, o)
    return None if n < 0 else list(o[:n])

def show(t):
    def r(i):
        k = t[i]
        if k >= 200:
            return 'xvw'[k - 200], i + 1
        if k >= 100:
            return str(k - 100), i + 1
        a, i = r(i + 1)
        if AR[k] == 2:
            b, i = r(i)
            return f'{NAMES[k].lower()}({a},{b})', i
        return f'{NAMES[k].lower()}({a})', i
    return r(0)[0]

def load_dev_tasks():
    p = os.path.abspath(os.path.join(HERE, '../../discop1-pilot/data/dev_tasks.json'))
    T = json.load(open(p))
    return [t for t in T if all(len(a) <= ML and len(b) <= ML for a, b in t['ex'])]

def split(t):
    n = t.get('ntrain', 10)
    return [((a,), b) for a, b in t['ex'][:n]], [((a,), b) for a, b in t['ex'][n:]]

def attempt(t, ops, budget, seed=0):
    tr, te = split(t)
    s, st = solve(tr, [L], ops, budget, seed)
    st['sol'] = s
    st['found'] = s is not None
    st['ok'] = s is not None and all(run(s, a) == b for a, b in te)
    if s is not None:
        assert all(run(s, a) == b for a, b in tr), ('unsound solution', t['id'], show(s))
    return st

# Frozen historical HAND baseline (identical to DISCOP-1 eng.py)
X, V_ = 200, 201
HAND = [
    (F['CONS'], 1, I, [F['TAIL'], X]),
    (F['APP'], 1, I, [F['INIT'], X]),
    (F['CONCAT'], 1, L, [F['DROP'], F['LEN'], V_, X]),
    (F['CONCAT'], 0, L, [F['TAKE'], F['SUB'], F['LEN'], X, F['LEN'], V_, X]),
    (F['REV'], 0, -1, [F['REV'], X]),
    (F['MADD'], 1, I, [F['MADD'], F['SUB'], 100, V_, X]),
    (F['MMUL'], 1, I, [F['MDIV'], V_, X]),
    (F['CUMSUM'], 0, -1, [F['CONS'], F['HEAD'], X, F['DIFF'], X]),
]
