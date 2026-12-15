# Gate G — Independent External Replication Package & Proposed Outreach Protocol

**Standing Status:** `AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external replications: 0`  
**Gate G Status:** **`NOT STARTED`** (`0` unaffiliated external replications completed. **No external groups have been contacted** — outreach materials below are prepared as drafts only, strictly gated on explicit authorization per Directive Section 16.)

---

## 1. Zero-Dependency Standalone Replication Specification

An unaffiliated external research group requires **ZERO** access to FIRME AI CORPORATION private source code, internal memory, private infrastructure, paid APIs, or unpublished state.

### 1.1 Environment & Dependency Lock
- **OS:** Any Linux or macOS x86_64 / arm64 system (tested on Ubuntu Linux x86_64).
- **Compiler:** Standard GCC (`gcc --version` pinned in `governance/FROZEN_BEFORE_PHASE2_VAL.json`).
- **Python:** Python `>= 3.10` (**100% Python standard library only** — zero `pip` packages, zero PyTorch/CUDA, zero network access required for verification or replay).
- **Hardware Requirements:**
  - Offline cryptographic + statistical + tamper verification: 1 CPU core, < 100 MB RAM, **< 5 seconds**.
  - Full Phase-II 12-seed 14-arm validation replay (`24,864` evaluations): 1 CPU core, **< 400 MB RAM**, **~7–10 minutes**.
  - Historical DISCOP-1 24-seed replay (`28,080` evaluations): 1 CPU core, < 250 MB RAM, **~16–20 minutes**.

### 1.2 Independent Verification & Replay Commands
```bash
# 1. Isolated clean-environment verification (ignores user site-packages & env vars)
python3 -I verify_successor_offline.py

# 2. Run 6-mutation deliberate tamper detection suite
python3 -I governance/tamper_suite.py . governance/FROZEN_BEFORE_PHASE2_VAL.json

# 3. Clean-room recompile of C engine and single-seed deterministic replay (~35s)
gcc -O3 -shared -fPIC src/engine2.c -o /tmp/rebuilt_engine2.so
python3 -I experiments/run_causal_study.py replay_check 2001 1 20000 /tmp/replay_2001.jsonl
```

### 1.3 Equivalence Tolerances for Independent Reproduction
An external group's replay counts as a **MATCH** for Gate G only if:
1. All SHA-256 hashes and pre-launch RFC-3161 TSA token verify cleanly (`verify_successor_offline.py` exit `0`).
2. Recompiling `src/engine2.c` and replaying the frozen seeds reproduces every primary contrast within `±0.005` absolute solve-rate (exact bit-identical match expected on identical Python/glibc platform; minor floating-point/qsort tie-breaking tolerance `±0.005` allowed across OS/architectures).
3. Actual spent-ops ratios match within `±0.02`.
4. The external group independently executes the **confirmatory** protected-family protocol (once authorized & frozen) using their own reviewer-held task split and publishes an auditable signed report (including any disagreements, failures, or deviations).

---

## 2. Proposed Unaffiliated External Replication Targets (DRAFT — NOT SENT)

Per Directive Section 16, **zero external outreach has been sent**. Upon explicit authorization from FIRME AI CORPORATION, proposed invitations target at least two genuinely unaffiliated research groups with deep expertise in inductive program synthesis, library learning, or symbolic regression:

1. **Program Synthesis / Library Learning Groups (SyGuS / DreamCoder / Stitch community):**
   - MIT / Cornell / UW / UPenn program synthesis researchers working on enumerative PBE, witness-function synthesis, or library abstraction (e.g., authors of DreamCoder, Stitch, Duet, SyGuS-Comp organizers).
2. **Symbolic Regression & Benchmarking Groups (SRBench community):**
   - Maintainers of SRBench / PMLB (e.g., Cava Lab / UPenn / Boston Children's Hospital) or independent open-science symbolic regression benchmarking labs.
3. **Open Independent AI Evaluation Organizations:**
   - Unaffiliated reproducibility auditors / open-science replication collectives willing to sign a conflict-of-interest disclosure confirming zero employment, funding, or equity ties to FIRME AI CORPORATION.

### Mandatory Non-Fabrication Rule
- Stars, forks, issue comments, informal feedback, or internal re-runs **NEVER** count toward Gate G.
- Gate G stays `NOT STARTED` until invitations are authorized & accepted (`IN PROGRESS`), and passes **ONLY** when at least two unaffiliated groups publish independent confirmatory executions matching preregistered tolerances.
