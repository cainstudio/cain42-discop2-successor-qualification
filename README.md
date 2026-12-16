# CAIN-42 DISCOP-2 Successor Mission — Qualification Record

> **STANDING SCIENTIFIC STATUS (UNCHANGED)**  
> **`AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · External verification of this repository: open`**
>
> *NO AUTHORIZATION → NO EXECUTION. Historical DISCOP-1 (`cainstudio/cain42-discop1-qualification`) and LIB-2 hold (`ba63bccc`) are 100% preserved and untouched.*

This versioned successor repository publishes:
- **Forensic numerical reconciliation** of historical DISCOP-1 ([`forensics/FORENSIC_RECONCILIATION_REPORT.md`](forensics/FORENSIC_RECONCILIATION_REPORT.md))
- **DISCOP-2 Successor architecture** (`src/engine2.c`, `src/successor.py`, `src/domain_agnostic_core.py`) with autonomous mathematical injectivity probing, 72-test adversarial round-trip exactness validation, genuine recursive Round-2 inverse synthesis, and itemized actual full-ledger spent-ops accounting
- **Phase-I Development** (6 seeds, 12,432 evals) and **Frozen Phase-II Validation** (12 fresh seeds `2001..2012`, 14 arms, 24,864 evals, pre-launch Sectigo RFC-3161 TSA timestamp `Dec 15 14:51:16 GMT`, **7/7 tamper suite pass**)
- **Gate E External Transfer Preflight** (`SyGuS PBE Strings` + `SRBench Equations`, zero protected data accessed) and **Proposed Phase-III Confirmatory Preregistration** (stopped pending explicit authorization)

## Quickstart Offline Verification (< 3 seconds, isolated Python `-I`)
```bash
git clone https://github.com/cainstudio/cain42-discop2-successor-qualification.git
cd cain42-discop2-successor-qualification
python3 -I verify_successor_offline.py
python3 -I governance/tamper_suite.py . governance/FROZEN_BEFORE_PHASE2_VAL.json
```

## Strict Gate A–H Progression (DISCOP-1 → DISCOP-2)

| Gate | DISCOP-1 | **DISCOP-2** | Key Evidence / Remaining Gap |
|---|---|---|---|
| **Gate A** (Autonomous invention) | `PARTIAL` | **`PASSED`** | 12/12 blind validation seeds discover 8.00 exact inverses/seed with 0 non-injective noise & full per-candidate provenance. |
| **Gate B** (Functional usefulness) | `PARTIAL` | **`PARTIAL`** | Beats `A_PLAIN` (`+0.0962`, Holm $p=0.0004$) & edges `B_HAND` (`+0.0053`); external families not yet run. |
| **Gate C** (Causal contribution) | `PARTIAL` | **`PASSED`** | 14-arm validation beats random ops (`+0.0960`), random search (`+0.1537`), lib-learning (`+0.1012`), unscreened (`+0.0305`); negative twins null. |
| **Gate D** (Compute-matched advantage) | `FAILED` | **`PARTIAL`** | **Actual spent-ops ratio `0.9226` vs `A_PLAIN`**, **`0.9966` vs `B_HAND`**; confirmatory protected advantage >= +0.05 over strongest baseline still pending Phase III. |
| **Gate E** (Unseen external transfer) | `NOT STARTED` | **`NOT STARTED`** | Domain-agnostic core verified on synthetic Strings & Equations DSLs; zero protected SyGuS/SRBench access pending authorization. |
| **Gate F** (Recursive improvement) | `FAILED` | **`PARTIAL`** | **Improver-level breakthrough:** R2 finds `8.00` vs `6.08` (`K_NO_REGS`, $p_1=0.0002$) & `6.58` (`M_NONREC`, $p_1=0.0010$), with `24/26` R2 inverses directly using R1 regressions at lower ops/inverse (`32747` vs `41743`); external-family confirmatory transfer pending. |
| **Gate G** (Independent reproduction) | `NOT STARTED` | **`NOT STARTED`** | external verification of this repository: open; zero-dependency replication kit ready; outreach gated on authorization. |
| **Gate H** (Reproducibility & governance) | `PARTIAL` | **`PARTIAL`** | Pre-launch RFC-3161 TSA (`14:51:16 GMT < exec start`), compiled `engine2.so` hashed, 7/7 tamper suite pass; Phase-III confirmatory governance pending execution. |

## Repository Map
- [`SUCCESSOR_QUALIFICATION_REPORT.md`](SUCCESSOR_QUALIFICATION_REPORT.md) — Complete Phase-I/II results, Gate A–H assessment, & authorization request
- [`GATE_ASSESSMENT_V2.json`](GATE_ASSESSMENT_V2.json) — Machine-readable Gate A–H ledger
- [`forensics/FORENSIC_RECONCILIATION_REPORT.md`](forensics/FORENSIC_RECONCILIATION_REPORT.md) — Exact DISCOP-1 numerical reconciliation & freeze audit
- [`docs/EXTERNAL_TRANSFER_PREFLIGHT.md`](docs/EXTERNAL_TRANSFER_PREFLIGHT.md) — SyGuS PBE & SRBench benchmark verification & synthetic preflight
- [`docs/PROPOSED_CONFIRMATORY_PREREGISTRATION.md`](docs/PROPOSED_CONFIRMATORY_PREREGISTRATION.md) — Variance-derived power & Phase-III preregistration draft
- [`docs/EXTERNAL_REPLICATION_PROTOCOL.md`](docs/EXTERNAL_REPLICATION_PROTOCOL.md) — Independent lab reproduction kit & draft outreach targets
- [`verify_successor_offline.py`](verify_successor_offline.py) — Isolated `-I` stdlib-only offline verifier
- [`governance/tamper_suite.py`](governance/tamper_suite.py) — 6-mutation deliberate tamper detection suite
- [`MANIFEST.sha256`](MANIFEST.sha256) — Cryptographic SHA-256 manifest of all files

## External verification of CAIN-42
[Amanda](https://github.com/cainstudio/cain-42-external-review-ledger) signed a paid offline review of 100 public repositories (165 checks, 8 December 2026). [Darla Brown](https://zenodo.org/records/25246277) signed a reproduction of the frozen KSR-81R engine (15 December 2026; raw output not public yet). Neither covered this repository.
