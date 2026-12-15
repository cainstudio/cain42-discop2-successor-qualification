"""Gate E Preflight Adapter 1 — SyGuS PBE Strings (SYNTHETIC SANITY ONLY; ZERO PROTECTED DATA ACCESS).

Benchmark Specification (for post-authorization confirmatory Gate E):
- Benchmark: SyGuS-Comp PBE_SLIA_Track (Strings) — public community benchmark (Alur et al.,
  SyGuS-Comp 2017–2019; MIT/BSD open benchmark suite at github.com/SyGuS-Org/benchmarks).
- Protected dataset access status: NOT DOWNLOADED, NOT ACCESSED, NOT READ.
- Leakage guard: Only generic string DSL forward primitives are defined here; ZERO
  hardcoded inverses and ZERO SyGuS benchmark examples are present.
"""
import random
from domain_agnostic_core import DomainDSL, OpSpec

class SyGuSStringsDSL(DomainDSL):
    name = "sygus_pbe_strings_preflight"
    primary_type = "S"

    def ops(self):
        def s_concat(a, b):
            r = a + b
            return r if len(r) <= 48 else None
        def s_rev(s):
            return s[::-1]
        def s_substr(s, i, j):
            return None  # binary-only core uses drop/take below
        def s_drop(k, s):
            return s[k:] if 0 <= k <= len(s) else None
        def s_take(k, s):
            return s[:k] if 0 <= k <= len(s) else None
        def s_len(s):
            return len(s)
        def s_upper(s):
            return s.upper()
        def s_lower(s):
            return s.lower()
        def s_trim(s):
            return s.strip()
        def s_rot(k, s):
            if not s:
                return ""
            r = k % len(s)
            return s[-r:] + s[:-r]
        def i_sub(a, b):
            return a - b
        def i_add(a, b):
            return a + b
        def s_wrap(c, s):
            r = c + s + c
            return r if len(r) <= 48 else None
        def s_drop_both(k, s):
            return s[k:len(s) - k] if k >= 0 and 2 * k <= len(s) else None

        return [
            OpSpec("concat", ("S", "S"), "S", s_concat),
            OpSpec("rev", ("S",), "S", s_rev),
            OpSpec("drop", ("I", "S"), "S", s_drop),
            OpSpec("take", ("I", "S"), "S", s_take),
            OpSpec("len", ("S",), "I", s_len),
            OpSpec("upper", ("S",), "S", s_upper),
            OpSpec("lower", ("S",), "S", s_lower),
            OpSpec("trim", ("S",), "S", s_trim),
            OpSpec("rot", ("I", "S"), "S", s_rot),
            OpSpec("wrap", ("S", "S"), "S", s_wrap),
            OpSpec("drop_both", ("I", "S"), "S", s_drop_both),
            OpSpec("sub", ("I", "I"), "I", i_sub),
            OpSpec("add", ("I", "I"), "I", i_add),
        ]

    def constants(self):
        return [("I", 0, "0"), ("I", 1, "1"), ("S", " ", "' '")]

    def sample_inputs(self, rng, n):
        alpha = "abcdeXYZ012-_"
        out = []
        for _ in range(n):
            k = rng.randint(2, 8)
            out.append("".join(rng.choice(alpha) for _ in range(k)))
        return out

    def sample_aux(self, typ, primary_val, rng, adversarial=False):
        if typ == "I":
            return rng.choice([1, 2, 3, -1, -2] if adversarial else [1, 2, 3])
        toks = ["a", "xy", "-", "01", "P_"]
        return rng.choice(toks)

    def perturb(self, val, mode, rng):
        if mode == 0:
            return " " + val + " "
        if mode == 1:
            return val.lower() if val != val.lower() else val.upper()
        if mode == 2:
            return val[::-1] if val != val[::-1] else val + "z"
        if mode == 3:
            return "q" + val
        if mode == 4:
            return val + "q"
        return val + "9"
