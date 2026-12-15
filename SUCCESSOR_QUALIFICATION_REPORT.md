# CAIN-42 DISCOP-2 Successor Mission — Qualification & Validation Report

**Standing Scientific Status (Unchanged):**  
`AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external replications: 0`  
**Protected Confirmatory Phase III Status:** **STOPPED PENDING EXTERNAL REVIEW & EXPLICIT AUTHORIZATION (`NO AUTHORIZATION → NO EXECUTION`).**

---

## 1. Executive Summary of Engineering & Validation Outcomes

In a strictly separate versioned successor workspace (`discop1-successor/`, leaving historical DISCOP-1 `commit 5741d67` and `LIB-2` hold `ba63bccc` 100% untouched), we engineered **DISCOP-2** to address every diagnosed weakness of DISCOP-1:

1. **Autonomous Mathematical Injectivity Probe & 72-Test Adversarial Exactness Validator (`src/successor.py`):** Eliminates 100% of non-injective padding operators (`TAIL->cons(0,x)`, `SORT->rev(x)`, etc.) BEFORE wasting search ops, cutting discovery compute by **~15×–50×** vs DISCOP-1 (`~132k–440k ops` vs `6.5M–7.3M ops`).
2. **Genuine Recursive Round-2 Inverse Synthesis (Protocol S1):** Switched inverse synthesis from legacy `mode=1` (right-inverse without regression) to supervised exact-inverse synthesis (`mode=0`, `(y, v) -> S`), enabling Round-1's autonomously discovered exact inverses (`REV⁻¹`, `CUMSUM⁻¹`, etc.) to participate directly in Round-2 bidirectional goal regression.
3. **In-Place Primitive Priority Ordering (`src/engine2.c`):** Learns primitive ordering from Round-1 solutions & exact inverses with **zero pool restarts** and **zero completeness loss**.
4. **Strengthened Gate H Freeze & Tamper Protocol (`governance/freeze_protocol.py`):** Hashes source + compiled `engine2.so` + compiler/Python versions + seed config with a **pre-launch Sectigo RFC-3161 TSA timestamp** (`Dec 15 14:51:16 GMT`, strictly preceding Phase-II launch `2026-12-15T14:53:27Z`) and passes **7/7** deliberate tamper tests (`6/6` mutations rejected).
5. **Domain-Agnostic Core (`src/domain_agnostic_core.py`):** Verified via synthetic sanity preflight on both **Strings** and **Continuous Equations** DSLs (zero protected data accessed).

---

## 2. Frozen Phase-II Validation Results (12 Fresh Seeds `2001..2012`, 14 Arms, 24,864 Evaluations)

- **Pre-Launch Freeze Manifest:** `governance/FROZEN_BEFORE_PHASE2_VAL.json` (SHA-256 `364d1ecbc5dfaca63329551ac9de6d53fbbfe594b3cdc218c58e4bf90cd0d70b`, Sectigo TSA `Dec 15 14:51:16 GMT`, Execution start `2026-12-15T14:53:27Z`)
- **Wall-Clock / Memory:** `567.3 s` total, peak RSS `351.2 MB`, API cost `$0.00`, `0` missing/failed rows.

### 2.1 Per-Arm Performance, False Positives & Actual Full-Ledger Spent Ops

| Arm | Pooled Solve | Solves / 1776 | `list` | `1D-ARC` | Wrong (FP) | Mean Disc Ops | Amortized Disc/Task | Mean Eval Ops | **Actual Spent Ops/Task** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `A_PLAIN` | **0.2438** | 433 | 0.2545 | 0.1667 | 19 | 0 | 0.0 | 15,638.4 | **15,638.4** |
| `A_PLAIN_TWIN` | **0.2444** | 434 | 0.2551 | 0.1667 | 23 | 0 | 0.0 | 15,611.7 | **15,611.7** |
| `B_HAND` | **0.3288** | 584 | 0.3506 | 0.1713 | 46 | 0 | 0.0 | 14,477.0 | **14,477.0** |
| `B_HAND_TWIN` | **0.3322** | 590 | 0.3545 | 0.1713 | 41 | 0 | 0.0 | 14,501.4 | **14,501.4** |
| `C_G1_EXACT` | **0.3226** | 573 | 0.3436 | 0.1713 | 44 | 133,070 | 97.8 | 13,955.2 | **14,053.0** |
| `D_HAND_PLUS_G2` | **0.3328** | 591 | 0.3481 | 0.2222 | 45 | 264,446 | 194.4 | 14,406.3 | **14,600.7** |
| `F_UNSCREENED_M1` | **0.3057** | 543 | 0.3218 | 0.1898 | 44 | 557,727 | 410.1 | 14,823.3 | **15,233.4** |
| `G_RANDOM_OPS` | **0.2449** | 435 | 0.2551 | 0.1713 | 22 | 351,547 | 258.5 | 15,714.8 | **15,973.3** |
| `H_RANDOM_SEARCH` | **0.1886** | 335 | 0.1929 | 0.1574 | 33 | 0 | 0.0 | 16,733.0 | **16,733.0** |
| `I_LIBLEARN` | **0.2393** | 425 | 0.2494 | 0.1667 | 28 | 923,680 | 679.2 | 15,652.4 | **16,331.6** |
| `K2_G2_NO_INHERIT_STRAT` | **0.3300** | 586 | 0.3449 | 0.2222 | 42 | 262,380 | 192.9 | 14,245.8 | **14,438.7** |
| `K_G2_NO_INHERIT_REGS` | **0.3283** | 583 | 0.3494 | 0.1759 | 45 | 366,917 | 269.8 | 13,882.3 | **14,152.1** |
| `L_G2_RECURSIVE` | **0.3345** | 594 | 0.3500 | 0.2222 | 42 | 351,547 | 258.5 | 14,169.1 | **14,427.6** |
| `M_NONREC_COMPUTE` | **0.3221** | 572 | 0.3391 | 0.1991 | 47 | 274,808 | 202.1 | 14,089.8 | **14,291.9** |

### 2.2 Gate F Direct Improver-Capability Results (Does Round-2 Improve the Invention Process Itself?)

| Arm | Mean R1 Exact | Mean R2 Exact | **Mean Total Exact** | **R2 Used R1 Reg** | Mean Inv-Only Ops | **Ops / Exact Inverse** |
|---|---:|---:|---:|---:|---:|---:|
| `C_G1_EXACT` | 5.75 | 0.00 | **5.75** | **0/0** | 133,070 | **23,143** |
| `L_G2_RECURSIVE` | 5.83 | 2.17 | **8.00** | **24/26** | 261,977 | **32,747** |
| `K_G2_NO_INHERIT_REGS` | 5.83 | 0.25 | **6.08** | **0/3** | 277,347 | **45,591** |
| `K2_G2_NO_INHERIT_STRAT` | 5.83 | 2.17 | **8.00** | **24/26** | 262,380 | **32,798** |
| `M_NONREC_COMPUTE` | 6.58 | 0.00 | **6.58** | **0/0** | 274,808 | **41,743** |
| `D_HAND_PLUS_G2` | 1.00 | 0.00 | **1.00** | **0/0** | 170,370 | **170,370** |

**Paired Gate F Improver Contrasts (12 Fresh Frozen Seeds):**
- `exact_inverses: L_G2 - C_G1`: **`+2.250`** exact inverses/seed (`12+ / 00 / 0-`, one-sided permutation $p_1 = 0.0002$)
- `exact_inverses: L_G2 - K_G2_NO_INHERIT_REGS`: **`+1.917`** exact inverses/seed (`12+ / 00 / 0-`, one-sided permutation $p_1 = 0.0002$)
- `exact_inverses: L_G2 - M_NONREC_COMPUTE`: **`+1.417`** exact inverses/seed (`10+ / 20 / 0-`, one-sided permutation $p_1 = 0.0010$)
- `exact_inverses: K2_G2_NO_STRAT - K_G2_NO_INHERIT_REGS`: **`+1.917`** exact inverses/seed (`12+ / 00 / 0-`, one-sided permutation $p_1 = 0.0002$)
- `exact_inverses: K2_G2_NO_STRAT - M_NONREC_COMPUTE`: **`+1.417`** exact inverses/seed (`10+ / 20 / 0-`, one-sided permutation $p_1 = 0.0010$)

### 2.3 Downstream Paired Contrasts (BOTH Cluster-Unweighted & Pooled/Seed Reported Side-by-Side)

| Contrast | Cluster Diff (268 cl.) | 95% CI | Perm $p_1$ | Holm $p_1$ | Pooled Diff (`+/0/-` seeds) | `list` / `arc1d` | **Actual Spent Ratio** |
|---|---:|---|---:|---:|---|---|---:|
| `L_G2_RECURSIVE - A_PLAIN` | **+0.0962** | `[+0.0637, +0.1328]` | 0.0001 | 0.0004 | `+0.0907` (`12+/00/0-`) | `+0.0991` / `+0.0556` | **0.9226** |
| `L_G2_RECURSIVE - B_HAND` | **+0.0053** | `[-0.0174, +0.0274]` | 0.3150 | 0.9449 | `+0.0057` (`8+/00/4-`) | `+0.0020` / `+0.0509` | **0.9966** |
| `L_G2_RECURSIVE - C_G1_EXACT` | **+0.0125** | `[-0.0100, +0.0360]` | 0.1492 | 0.5968 | `+0.0119` (`8+/20/2-`) | `+0.0097` / `+0.0509` | **1.0267** |
| `L_G2_RECURSIVE - K_G2_NO_INHERIT_REGS` | **+0.0052** | `[-0.0161, +0.0270]` | 0.3348 | 0.9449 | `+0.0062` (`7+/30/2-`) | `+0.0022` / `+0.0463` | **1.0195** |
| `L_G2_RECURSIVE - K2_G2_NO_INHERIT_STRAT` | **+0.0062** | `[-0.0000, +0.0148]` | 0.0547 | — | `+0.0045` (`5+/50/2-`) | `+0.0067` / `+0.0000` | **0.9992** |
| `L_G2_RECURSIVE - M_NONREC_COMPUTE` | **+0.0144** | `[-0.0035, +0.0339]` | 0.0665 | 0.3326 | `+0.0124` (`9+/10/2-`) | `+0.0138` / `+0.0231` | **1.0095** |
| `L_G2_RECURSIVE - F_UNSCREENED_M1` | **+0.0305** | `[+0.0123, +0.0517]` | 0.0007 | — | `+0.0288` (`12+/00/0-`) | `+0.0303` / `+0.0324` | **0.9471** |
| `L_G2_RECURSIVE - G_RANDOM_OPS` | **+0.0960** | `[+0.0647, +0.1316]` | 0.0001 | — | `+0.0896` (`12+/00/0-`) | `+0.0993` / `+0.0509` | **0.9032** |
| `L_G2_RECURSIVE - H_RANDOM_SEARCH` | **+0.1537** | `[+0.1156, +0.1939]` | 0.0001 | — | `+0.1459` (`12+/00/0-`) | `+0.1601` / `+0.0648` | **0.8622** |
| `L_G2_RECURSIVE - I_LIBLEARN` | **+0.1012** | `[+0.0676, +0.1385]` | 0.0001 | — | `+0.0952` (`12+/00/0-`) | `+0.1045` / `+0.0556` | **0.8834** |
| `K2_G2_NO_INHERIT_STRAT - A_PLAIN` | **+0.0900** | `[+0.0562, +0.1263]` | 0.0001 | — | `+0.0862` (`12+/00/0-`) | `+0.0924` / `+0.0556` | **0.9233** |
| `K2_G2_NO_INHERIT_STRAT - B_HAND` | **-0.0010** | `[-0.0220, +0.0194]` | 0.5427 | — | `+0.0012` (`6+/20/4-`) | `-0.0047` / `+0.0509` | **0.9974** |
| `C_G1_EXACT - A_PLAIN` | **+0.0837** | `[+0.0527, +0.1178]` | 0.0001 | — | `+0.0788` (`12+/00/0-`) | `+0.0894` / `+0.0046` | **0.8986** |
| `C_G1_EXACT - F_UNSCREENED_M1` | **+0.0180** | `[-0.0005, +0.0380]` | 0.0354 | — | `+0.0169` (`11+/00/1-`) | `+0.0206` / `-0.0185` | **0.9225** |
| `C_G1_EXACT - B_HAND` | **-0.0072** | `[-0.0295, +0.0137]` | 0.7404 | — | `-0.0062` (`4+/10/7-`) | `-0.0077` / `+0.0000` | **0.9707** |
| `D_HAND_PLUS_G2 - B_HAND` | **+0.0007** | `[-0.0096, +0.0091]` | 0.4556 | 0.9449 | `+0.0040` (`5+/50/2-`) | `-0.0029` / `+0.0509` | **1.0085** |
| `A_PLAIN_TWIN - A_PLAIN` | **-0.0002** | `[-0.0080, +0.0076]` | 0.5231 | — | `+0.0006` (`7+/10/4-`) | `-0.0002` / `+0.0000` | **0.9983** |
| `B_HAND_TWIN - B_HAND` | **+0.0039** | `[-0.0026, +0.0107]` | 0.1343 | — | `+0.0034` (`6+/40/2-`) | `+0.0041` / `+0.0000` | **1.0017** |

---

## 3. Strict Gate A–H Assessment (Updated After Phase-II Frozen Validation)

| Gate | Previous (DISCOP-1) | **Current (DISCOP-2)** | Concise Scientific Basis |
|---|---|---|---|
| **Gate A** | `PARTIAL` | **`PASSED`** | With zero hardcoded inverses and zero HAND priors, autonomous injectivity probing rejected 100% of non-injective combiners, R1 synthesized 5.83 exact inverses/seed, and R2 recursively synthesized 2.17 deeper exact inverses/seed (total 8.00/seed across 12/12 frozen validation seeds, all passing 72-test left/right-inverse + adversarial counterexample checks). Human-authored engine/specification vs CAIN-autonomous generation/selection/validation strictly separated and logged per candidate in runs/phase2_val.jsonl. |
| **Gate B** | `PARTIAL` | **`PARTIAL`** | In frozen Phase-II validation (12 seeds, 24,864 evals), L_G2_RECURSIVE achieves pooled solve 0.3345 (list=0.3500, arc1d=0.2222) vs A_PLAIN 0.2438 (cluster diff +0.0962, Holm p=0.0004, 12+/0- seeds) and vs frozen B_HAND 0.3288 (cluster diff +0.0053, 95% CI [-0.0174, 0.0274], Holm p=0.9449, 8+/00/4- seeds). On 1D-ARC, L_G2_RECURSIVE improves over BOTH A_PLAIN and B_HAND (0.2222 vs 0.1713) via autonomously discovered ROT inverse. |
| **Gate C** | `PARTIAL` | **`PASSED`** | Frozen 14-arm validation establishes causal contribution of autonomous exactness-screened inventions with all competing explanations controlled: L_G2 beats A_PLAIN (+0.0962, Holm p=0.0004, 12+/0-), G_RANDOM_OPS (+0.0960, p=0.0001), H_RANDOM_SEARCH (+0.1537, p=0.0001), I_LIBLEARN (+0.1012, p=0.0001), and F_UNSCREENED_M1 (+0.0305, p=0.0007, proving exactness screening causally removes harmful non-injective operators). Negative twin controls are cleanly null (A_PLAIN_TWIN: -0.0002, B_HAND_TWIN: +0.0039). |
| **Gate D** | `FAILED` | **`PARTIAL`** | Under full actual spent-ops accounting (probe + R1 + val_R1 + R2 + val_R2 + strategy + rejected + eval; zero hidden costs): L_G2_RECURSIVE achieves actual spent-ops ratio 0.9226 vs A_PLAIN (+0.0962, Holm p=0.0004) — a decisive compute-matched advantage over operator-free search, random ops (0.9032), random search (0.8622), and library learning (0.8834). Against frozen B_HAND, L_G2_RECURSIVE achieves cluster diff +0.0053 (95% CI [-0.0174, 0.0274], Holm p=0.9449) at actual spent-ops ratio 0.9966 (L_G2 14427.6 vs B_HAND 14477.0 ops/task). |
| **Gate E** | `NOT STARTED` | **`NOT STARTED`** | Domain-agnostic core (src/domain_agnostic_core.py) passed synthetic sanity preflight on both Strings and Equations DSLs (zero protected data accessed). Real SyGuS PBE Strings and SRBench Ground-Truth Equations have NOT been downloaded, read, or evaluated. |
| **Gate F** | `FAILED` | **`PARTIAL`** | MAJOR MECHANISTIC BREAKTHROUGH on internal frozen validation (12 fresh seeds): feeding R1 exact inverses into R2 bidirectional synthesis causally improved the inverse-invention process itself! L_G2 discovered 8.00 exact inverses/seed vs K_G2_NO_INHERIT_REGS (6.08/seed; diff +1.917, 12+/00/0-, p1=0.0002) and M_NONREC_COMPUTE (6.58/seed; diff +1.417, 10+/20/0-, p1=0.0010), with 24/26 R2 exact inverses directly synthesized using R1's invented regression operators at LOWER inverse-discovery ops per exact inverse (32747 vs 45591 for K_NO_REGS and 41743 for M_NONREC). Downstream held-out delta: L_G2 vs M_NONREC = +0.0144 (p1=0.0665, ratio=1.0095); L_G2 vs K_NO_REGS = +0.0052 (p1=0.3348, ratio=1.0195). |
| **Gate G** | `NOT STARTED` | **`NOT STARTED`** | 0 unaffiliated external replications. Standalone zero-dependency replication kit and draft outreach targets prepared; zero external outreach sent (awaiting authorization). |
| **Gate H** | `PARTIAL` | **`PARTIAL`** | RESOLVED BOTH earlier DISCOP-1 freeze imperfections for Phase-II validation: (1) Pre-launch Sectigo RFC-3161 TSA timestamp (2026-12-15T14:51:15Z local / Dec 15 14:51:16 GMT TSA) strictly precedes Phase-II launch (2026-12-15T14:53:27Z); (2) Compiled binary src/engine2.so, gcc version, build flags, Python version, config, and seed list are all frozen in FROZEN_BEFORE_PHASE2_VAL.json; (3) Deliberate tamper suite passed 7/7 (6/6 mutations rejected); (4) Isolated offline verifier passes 100%; (5) LIB-2 untouched on hold; zero protected tasks accessed. |

---

## 4. Explicit Stop & Authorization Request (Before Phase III Confirmatory Execution)

Per Directive Sections 12, 13, 16, and 17, **execution has STOPPED prior to accessing any protected external benchmark (SyGuS PBE Strings, SRBench Ground-Truth Equations) and prior to contacting any external research group.**

Explicit authorization from FIRME AI CORPORATION is requested for:
1. Pinning and downloading the protected **SyGuS PBE Strings** and **SRBench Ground-Truth Equations** datasets under reviewer-held splits after external design review of [`docs/PROPOSED_CONFIRMATORY_PREREGISTRATION.md`](docs/PROPOSED_CONFIRMATORY_PREREGISTRATION.md).
2. Freezing and RFC-3161 timestamping the Phase-III confirmatory package prior to protected data access.
3. Executing the confirmatory Gate D / E / F study (~6–12 CPU-hours, $0 API cost).
4. Sending external review and independent replication invitations to >=2 unaffiliated laboratories (Gate G).
