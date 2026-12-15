# Gate E — Unseen External Transfer Preflight & Benchmark Verification

**Standing Status:** `AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external replications: 0`  
**Gate E Status:** **`NOT STARTED`** (Protected confirmatory benchmarks have **NOT** been downloaded, read, tuned on, or executed. Execution requires explicit authorization after external design review and pre-access freeze.)

---

## 1. Benchmark Verification (Versions, Licensing, Availability, Scoring & Leakage Risks)

| Property | Protected External Family 1: **SyGuS PBE Strings** | Protected External Family 2: **SRBench Ground-Truth Equations** |
|---|---|---|
| **Canonical Source** | SyGuS-Comp `PBE_SLIA_Track` (Strings; Alur et al., SyGuS-Comp 2017–2019), `https://github.com/SyGuS-Org/benchmarks` | SRBench Ground-Truth Symbolic Regression (Feynman + Strogatz; La Cava et al., NeurIPS 2021), `https://github.com/cavalab/srbench` |
| **Pinned Version / Commit** | Pin exact commit hash at confirmatory freeze (never read prior to freeze). | Pin exact `pmlb` / `srbench` release tag (e.g., `v2.0` / Feynman 119 + Strogatz 14 = 133 equations) at confirmatory freeze. |
| **License** | Open academic benchmark suite (MIT / BSD-style open research terms; verify per-file headers at freeze). | GPL-3.0 (benchmark harness) / MIT / CC-BY (Feynman AI Physics equations, Udrescu & Tegmark 2020). |
| **Task Definition** | Input–output string examples `[(s_1, y_1), ..., (s_k, y_k)]` from real spreadsheet/text editing (FlashFill-class). Synthesize executable string program passing all hidden held-out string examples. | Tabular numerical observations `(X, y)` from ground-truth physical/dynamical equations (noiseless or preregistered low-noise tier). Recover closed-form symbolic equation matching held-out test points within relative tolerance $10^{-6}$ (and symbolic equivalence via SymPy). |
| **Scoring Rule** | Exact match (`pass@1`) on **100% of held-out test examples** (binary per-task solve + false-positive `train-pass / test-fail` count). | Exact recovery: test $R^2 \ge 0.999999$ (max relative error $\le 10^{-5}$ on unseen out-of-range test samples) AND symbolic simplification match where applicable; record false positives separately. |
| **Leakage Risks & Mitigations** | (1) Many SyGuS benchmarks share problem templates (e.g., phone numbers, names) → **cluster by task template**, never treat near-duplicate instances as independent clusters. (2) Zero access to SyGuS `.sl` files before freeze. (3) Reviewer holds private held-out test I/O pairs. | (1) Physical equations are well-known in literature → **ZERO LLM / memorized prior knowledge permitted** (pure symbolic C/Python search from scratch over elementary forward ops). (2) Zero access to SRBench equation files before freeze. (3) Reviewer holds the exact equation subset draw and held-out evaluation points. |

---

## 2. Domain-Agnostic Architectural Preflight (Synthetic Sanity Verification ONLY)

To verify that the DISCOP-2 Successor algorithm (`src/domain_agnostic_core.py`) operates without any domain-specific hardcoded inverses or manual redesign across structurally distinct substrates, we ran **synthetic unit-test sanity checks** on generic forward DSLs ONLY (`domains/sygus_strings_adapter.py`, `domains/srbench_equations_adapter.py`; raw output in `domains/preflight_sanity.json`). **ZERO real SyGuS or SRBench tasks were touched.**

| Synthetic Preflight Domain | Non-Injective Ops Autonomously Rejected | R1 Exact Inverses Synthesized | R2 Recursive Inverses (Using R1 Regs) | Probe + Inv + Val Ops |
|---|---|---|---|---|
| **Strings DSL** (`sygus_pbe_strings_preflight`) | 6/6 (`drop`, `take`, `upper`, `lower`, `trim`, `drop_both`) | `concat[1]⁻¹ = drop(len(v),x)`, `rev[0]⁻¹ = rev(x)`, `wrap[1]⁻¹ = drop_both(len(v),x)` | **`rot[1]⁻¹ = rev(rot(v, rev(x)))`** (`R2_used_R1_reg = 1`, via R1 `rev`) | `320 + 3,301 + 768 = 4,389` |
| **Continuous Equations DSL** (`srbench_equations_preflight`) | 2/2 (`sq`, `abs` via `f(-x) == f(x)` collision!) | All 12 elementary inverses (`add`, `sub[0/1]`, `mul`, `div[0/1]`, `neg`, `exp`, `log`, `inv`) | **`sqrt[0]⁻¹ = mul(x, x)`** (`R2_used_R1_reg = 1`, via R1 `mul`) | `628 + 687 + 1,848 = 3,163` |

> **Strict Classification:** These synthetic preflight checks verify **code execution and mathematical soundness only**. They are **NOT** Gate E evidence. Gate E remains **`NOT STARTED`** until the frozen successor is evaluated on the real, independently selected protected SyGuS PBE and SRBench benchmarks after explicit authorization.

---

## 3. Mandatory Gate E Acceptance Criteria (Independent Per Family)

A blanket transfer `PASS` is **prohibited** if the system passes one external family and fails the other. Gate E passes **ONLY IF ALL** of the following hold on **BOTH** SyGuS PBE Strings AND SRBench Ground-Truth Equations independently:
1. Frozen successor binary, source, DSL forward primitives, and configuration are SHA-256 + RFC-3161 TSA timestamped **strictly prior** to downloading/reading any protected benchmark file.
2. Zero task-specific handwritten repair, zero benchmark-specific operator injection, zero post-access parameter tuning.
3. On **each** family independently: paired cluster-level solve-rate advantage $\ge +0.05$ (Holm-adjusted one-sided $p < 0.0125$) over the preregistered strongest non-inheriting baseline at **actual full-ledger spent-ops ratio $\le 1.00$**.
4. Full disclosure of per-family solve rates, false positives, regressions, wall time, memory, and failure cases.
