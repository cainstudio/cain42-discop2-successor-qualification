"""Gate E Preflight Adapter 2 — SRBench Ground-Truth Equations (SYNTHETIC SANITY ONLY; ZERO PROTECTED DATA ACCESS).

Benchmark Specification (for post-authorization confirmatory Gate E):
- Benchmark: SRBench Ground-Truth Symbolic Regression (Feynman + Strogatz datasets,
  La Cava et al., NeurIPS 2021; GPL-3.0/open scientific benchmark at github.com/cavalab/srbench).
- Protected dataset access status: NOT DOWNLOADED, NOT ACCESSED, NOT READ.
- Validity rules for continuous algebraic inverses (disclosed domain mathematics):
  * Floating-point round-trip equality within relative/absolute tolerance 1e-6.
  * Domain-restricted validity: log(exp(x)) == x on finite reals; exp(log(x)) == x on x > 0;
    sqrt(sq(x)) == x ONLY on x >= 0 (non-injective on full reals — injectivity probe MUST
    detect collision sq(-x) == sq(x) and reject sq as non-injective on signed reals!).
"""
import math
from domain_agnostic_core import DomainDSL, OpSpec

class SRBenchEquationsDSL(DomainDSL):
    name = "srbench_equations_preflight"
    primary_type = "R"

    def ops(self):
        def add(a, b): return a + b
        def sub(a, b): return a - b
        def mul(a, b): return a * b
        def div(a, b): return (a / b) if abs(b) > 1e-6 else None
        def neg(a): return -a
        def sq(a): return a * a
        def sqrt(a): return math.sqrt(a) if a >= 0.0 else None
        def exp(a): return math.exp(a) if -12.0 <= a <= 12.0 else None
        def log(a): return math.log(a) if a > 1e-6 else None
        def abs_(a): return abs(a)
        def inv(a): return (1.0 / a) if abs(a) > 1e-6 else None
        return [
            OpSpec("add", ("R", "R"), "R", add),
            OpSpec("sub", ("R", "R"), "R", sub),
            OpSpec("mul", ("R", "R"), "R", mul),
            OpSpec("div", ("R", "R"), "R", div),
            OpSpec("neg", ("R",), "R", neg),
            OpSpec("sq", ("R",), "R", sq),
            OpSpec("sqrt", ("R",), "R", sqrt),
            OpSpec("exp", ("R",), "R", exp),
            OpSpec("log", ("R",), "R", log),
            OpSpec("abs", ("R",), "R", abs_),
            OpSpec("inv", ("R",), "R", inv),
        ]

    def constants(self):
        return [("R", 1.0, "1.0"), ("R", 2.0, "2.0")]

    def sample_inputs(self, rng, n):
        # Signed real inputs so non-injective functions (sq, abs) collide cleanly!
        return [round(rng.uniform(-4.0, 4.0), 3) or 0.5 for _ in range(n)]

    def sample_aux(self, typ, primary_val, rng, adversarial=False):
        v = rng.choice([-3.5, -1.25, 0.5, 1.5, 2.5, 4.0] if adversarial else [0.5, 1.5, 2.0, 3.0, -1.5])
        return v

    def perturb(self, val, mode, rng):
        if mode == 0:
            return -val  # directly tests even functions like sq(x) and abs(x)!
        if mode == 1:
            return val + 1.0
        if mode == 2:
            return val * 2.0
        if mode == 3:
            return val - 0.5
        if mode == 4:
            return abs(val) + 0.3
        return val + 2.5

    def valid_val(self, v):
        return v is not None and isinstance(v, (int, float)) and math.isfinite(v) and abs(v) < 1e7

    def eq(self, a, b):
        return abs(a - b) <= 1e-5 * max(1.0, abs(a), abs(b))

    def val_key(self, v):
        return round(float(v), 5)
