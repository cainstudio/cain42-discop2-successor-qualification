# DISCOP-1 Forensic Numerical Reconciliation & Freeze Audit Report

**Standing Status:** `AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · Independent external replications: 0`  
**Audit Scope:** Read-only forensic recalculation of all historical DISCOP-1 records in `../discop1-pilot/` and `../discop1-qualification/repo/` (`commit 5741d67`). Zero historical files were modified.  
**Machine-Readable Evidence:** `forensics/forensic_reconciliation.json`

---

## 1. Resolution of Apparent Numerical Discrepancies

Two apparent discrepancies in the historical DISCOP-1 summary tables were audited directly from raw `supplement/matrix.jsonl` (10 seeds × 143 eval tasks/seed = 1,430 rows/arm) and `runs/pilot.jsonl` (24 seeds × 78 eval tasks/seed = 1,872 rows/arm):

### 1.1 `C_INVENTED` vs `A_PLAIN` (`0.2972 − 0.2427 = +0.0545` vs `+0.0602`)
- **Pooled row-level / seed-level mean:** `425/1430 − 347/1430 = 0.297203 − 0.242657 = +0.054545` (exact seed-level mean: `+0.054545`).
- **Cluster-unweighted primary endpoint (`268` clusters = `250 list` + `18 arc1d`):** **`+0.060212`**.
- **Exact algebraic cause of the `+0.005667` difference (NOT a calculation error):**
  - Each seed evaluates `125 list` + `18 arc1d` = `143` tasks, so `arc1d` carries **`18/143 = 12.59%` weight** in pooled row/seed means.
  - Under the preregistered cluster-level primary endpoint (each cluster averaged over its draws, then averaged equally across all `268` clusters), `arc1d` carries **`18/268 = 6.72%` weight** (and individual `list` clusters vary between `1` and `10` draws across the 10 seeds).
  - Because the treatment effect is large on `list` (cluster mean `+0.064151`; row mean `+0.061600`) and near zero on `arc1d` (`+0.005556`), weighting `arc1d` at `6.72%` instead of `12.59%` produces:
    $$\frac{250}{268}(+0.064151) + \frac{18}{268}(+0.005556) = +0.060215 \approx +0.0602.$$

### 1.2 `C_INVENTED` vs `B_HAND` (`0.2972 − 0.3266 = -0.0294` vs `-0.0330`)
- **Pooled row-level / seed-level mean:** `425/1430 − 467/1430 = 0.297203 − 0.326573 = -0.029371` (exact seed-level mean: `-0.029371`).
- **Cluster-unweighted primary endpoint (`268` clusters):** **`-0.032959` (`-0.0330`)**.
- **Exact algebraic cause of the `-0.003588` difference:**
  - `list` cluster mean is `-0.036527` (`row mean -0.036000`), while `arc1d` cluster mean is `+0.016667`.
  - Weighting by cluster counts yields:
    $$\frac{250}{268}(-0.036527) + \frac{18}{268}(+0.016667) = -0.032954 \approx -0.0330.$$

### 1.3 Complete Matrix Reconciliation Table
| Contrast | Pooled Rate A | Pooled Rate B | Direct Pooled Diff (= Seed Mean) | Cluster-Unweighted Diff (268 cl.) | `list` Cluster Mean | `arc1d` Cluster Mean | Seeds (+/0/-) |
|---|---:|---:|---:|---:|---:|---:|---|
| `C_INVENTED - A_PLAIN` | `0.2972` | `0.2427` | **`+0.0545`** | **`+0.0602`** | `+0.0642` | `+0.0056` | `10/0/0` |
| `C_INVENTED - B_HAND` | `0.2972` | `0.3266` | **`-0.0294`** | **`-0.0330`** | `-0.0365` | `+0.0167` | `0/0/10` |
| `C_INVENTED_EXACT_ONLY - A_PLAIN` | `0.3189` | `0.2427` | **`+0.0762`** | **`+0.0813`** | `+0.0868` | `+0.0056` | `10/0/0` |
| `C_INVENTED_EXACT_ONLY - B_HAND` | `0.3189` | `0.3266` | **`-0.0077`** | **`-0.0119`** | `-0.0140` | `+0.0167` | `2/2/6` |
| `E_ONLY_SAME_SLOT_AS_HAND - A_PLAIN` | `0.3175` | `0.2427` | **`+0.0748`** | **`+0.0805`** | `+0.0871` | `-0.0111` | `10/0/0` |
| `E_ONLY_OTHER_SLOTS - A_PLAIN` | `0.2308` | `0.2427` | **`-0.0119`** | **`-0.0104`** | `-0.0120` | `+0.0111` | `1/1/8` |

### 1.4 24-Seed Pilot (`pilot.jsonl`) Cluster Coverage & Exact Replay
- **Total eligible clusters in `dev_tasks.json`:** `268` (`250 list` + `18 arc1d`).
- **Observed clusters in `pilot.jsonl`:** `267`. Exactly **1 list cluster (`c095`)** was never randomly drawn into the 60-task `EV` partition across seeds `1..24` (expected missing count $250 \times (190/250)^{24} = 0.35$).
- **Exact replay agreement:** **12/12** contrasts, seed win/loss counts, and `spent_ops_ratio` values in `raw_results/analysis.json` reproduce with **0.000000 discrepancy**.
- **Reporting standard adopted for the successor:** Always report **BOTH** the cluster-unweighted primary endpoint AND the pooled/seed-level mean AND per-family means side by side so no weighting difference can ever look like an arithmetic mismatch.

---

## 2. Forensic Audit of the Two Disclosed Freeze Imperfections

### 2.1 Imperfection 1 — RFC-3161 TSA Timestamp Lag (`2m51s`)
- **Facts:** `FROZEN_BEFORE_PILOT.sha256` records local timestamp `2026-12-15T13:09:48Z`, and the 24-seed bash loop launched at `13:09`. The Sectigo RFC-3161 TSA token (`discop1-snapshots/20261215T131238Z/s.tsr`) was granted at `2026-12-15T13:12:39Z` (**2 minutes 51 seconds later**).
- **What this affects:** Third-party cryptographic non-repudiation does **NOT** independently prove the source files were unchanged during the `13:09:48Z → 13:12:39Z` window (~seeds 1–2). An external auditor cannot rely solely on `s.tsr` to certify pre-launch immutability.
- **What this does NOT affect:** Local filesystem mtimes of all 6 frozen files are `<= 13:09:48Z`; `discop1-before-results.tar.gz` excluded `pilot.jsonl`/`pilot.log`; all 6 hashes match from `13:12:39Z` through final completion (`13:30Z`); and the run is deterministically replayable from `frozen/src/`.
- **Successor Remedy (Gate H):** Mandatory pre-launch RFC-3161 TSA timestamp of the entire frozen bundle (source + compiled binary + config + seed manifest) **strictly before** PID launch, verified by an automated launch guard that refuses execution if `tsa_time >= launch_time` or any hash fails.

### 2.2 Imperfection 2 — Omitted Compiled Binary `src/engine.so`
- **Facts:** `src/engine.so` (`29,224` bytes, SHA-256 `717c501b7495132f03df2436e71349dbd70fc77baa7ef23dd623ce4a56f09134`, mtime `13:01:23Z`) was omitted from `FROZEN_BEFORE_PILOT.sha256` (though included in `discop1-before-results.tar.gz` at `13:12:38Z`).
- **Empirical Functional Audit:** Recompiling frozen `src/engine.c` (`gcc -O3 -shared -fPIC`) in a temporary directory and running 25 deterministic list tasks against both `src/engine.so` and the freshly compiled binary produced **25/25 bit-identical outputs** (identical token sequences, exact op counts, exact regression hits, exact pool sizes; `0` mismatches).
- **What this affects:** Binary hash provenance between `13:01:23Z` and `13:12:38Z` was not committed in `FROZEN_BEFORE_PILOT.sha256` (different compiler flags/stripping change ELF binary bytes: `29,224` vs `41,632` bytes).
- **What this does NOT affect:** Functional faithfulness of `engine.so` to frozen `engine.c` is confirmed by 25/25 bit-identical replay.
- **Successor Remedy (Gate H):** Freeze compiler version (`gcc --version`), exact build flags, source hash, AND compiled `.so` hash together in `FROZEN_MANIFEST.sha256` before launch.
