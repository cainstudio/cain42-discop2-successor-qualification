# PROPOSED CONFIRMATORY PREREGISTRATION — CAIN-42 DISCOP-2 (PHASE III)

**Status:** **PROPOSED DRAFT — NOT FROZEN FOR CONFIRMATORY EXECUTION — AWAITING EXTERNAL DESIGN REVIEW & EXPLICIT AUTHORIZATION (`NO AUTHORIZATION → NO EXECUTION`).**  
**Standing Status:** `AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external replications: 0`

---

## 1. Variance-Derived Sample Size & Power Justification (Section 12)

Using the actual observed paired cluster-level standard deviations from our frozen 12-seed Phase-II validation (`runs/phase2_val_analysis.json`, 268 clusters, one-sided Bonferroni $\alpha = 0.0125$ across 4 primary contrasts, fixed **SESOI = `0.05`** — never altered post hoc):

| Contrast | Validation Observed Cluster SD | Pessimistic Upper-80% SD | Clusters Needed (90% Power, Point SD) | Clusters Needed (90% Power, Pessimistic SD) | Implication |
|---|---:|---:|---:|---:|---|
| `L_G2_RECURSIVE − A_PLAIN` | `0.2933` | `0.3103` | **427** | **479** | Notice: 200–265 clusters is **UNDERPOWERED** at 90% power for high-variance contrasts (`SD ~ 0.25–0.30`); requires either `>= 350–450` clusters OR higher reps/cluster to shrink cluster SD! |
| `L_G2_RECURSIVE − B_HAND` | `0.1811` | `0.2010` | **163** | **201** | Powered at `>= 180` clusters. |
| `L_G2_RECURSIVE − M_NONREC_COMPUTE` | `0.1538` | `0.1715` | **118** | **147** | Powered at `>= 150` clusters. |
| `L_G2_RECURSIVE − K_G2_NO_INHERIT_REGS` | `0.1826` | `0.2045` | **166** | **208** | Powered at `>= 100` clusters. |

**Critical Statistical Readiness Finding:** Blindly assuming 200–265 clusters is sufficient would **underpower** high-variance contrasts (`SD ≈ 0.25–0.30`) at 90% power! Therefore, the confirmatory design requires **8–16 seeds per cluster** (shrinking within-cluster variance) AND explicit `preflight.py` verification on each external family's pilot draw (or reviewer-approved cluster count / SESOI **prior to freeze**, never post hoc).

---

## 2. Primary Endpoints, Contrasts & Decision Rules (Fixed Before Freeze)

- **Primary Task Endpoint:** Paired cluster-level solve-rate difference (also reporting pooled row-level mean, seed-level mean, and per-family means side-by-side).
- **Primary Gate F Improver Endpoint:** Paired seed-level difference in (a) validated exact inverses discovered beyond Round 1, and (b) actual discovery ops per validated exact inverse.
- **SESOI:** `0.05` absolute solve-rate (fixed; cannot be lowered).
- **Multiplicity Correction:** Holm–Bonferroni across the 4 confirmatory contrasts (family-wise one-sided $\alpha = 0.05$, strict Bonferroni floor $\alpha_i = 0.0125$).
- **Compute-Parity Rule (Strict Actual Spent Ops):** Actual full-ledger spent-ops ratio (`(probe + invent_r1 + val_r1 + invent_r2 + val_r2 + strategy + rejected) / H + mean_eval_ops`) MUST be **`<= 1.00`** relative to the baseline arm. Nominal budget parity does NOT excuse actual spent-ops excess.
- **Independent External Transfer Rule (Gate E):** Evaluated **independently** on (1) **SyGuS PBE Strings** and (2) **SRBench Ground-Truth Equations**. Passing one family and failing the other = **FAIL** for Gate E.
- **Missing / Failed / Interrupted Trials:** Zero silent dropping. Any crashed/timed-out evaluation counts as `ok = 0` and its spent ops are fully charged to the arm ledger. Any missing seed invalidates the confirmatory run unless a pre-declared deterministic resume rule is triggered with full deviation disclosure.

---

## 3. Resource & Governance Requirements for Confirmatory Phase III

- **Estimated Compute:** ~6–12 CPU-hours on standard Linux CPU (0 GPU, $0 paid APIs, < 1 GB RAM).
- **Pre-Launch Mandatory Gates (All Blocking):**
  1. Unaffiliated external design review of this preregistration.
  2. External reviewer selects/pins protected SyGuS PBE and SRBench task splits (never read by CAIN beforehand).
  3. Freeze source + compiled binaries + compiler/Python versions + config + drand seed commitment + Sectigo RFC-3161 TSA timestamp **strictly before** downloading/accessing protected data.
  4. **Explicit written authorization from FIRME AI CORPORATION (`NO AUTHORIZATION → NO EXECUTION`).**
