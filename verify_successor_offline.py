#!/usr/bin/env python3
"""Isolated (-I) zero-dependency offline verifier for CAIN-42 DISCOP-2 Successor."""
import collections, hashlib, json, os, statistics as st, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
ok_all = True

def check(name, cond, detail=""):
    global ok_all
    print(f"[{'PASS' if cond else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not cond:
        ok_all = False

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(65536), b""):
            h.update(ch)
    return h.hexdigest()

# 1. MANIFEST.sha256
m_ok = m_tot = 0
for line in open(os.path.join(ROOT, "MANIFEST.sha256")):
    line = line.strip()
    if not line:
        continue
    exp, rel = line.split("  ", 1)
    m_tot += 1
    if os.path.exists(os.path.join(ROOT, rel)) and sha256(os.path.join(ROOT, rel)) == exp:
        m_ok += 1
    else:
        print("  MISMATCH:", rel)
check("1. MANIFEST.sha256 integrity", m_ok == m_tot and m_tot > 20, f"{m_ok}/{m_tot} files match")

# 2. Pre-launch freeze + compiled binary + RFC-3161 TSA verification
sys.path.insert(0, os.path.join(ROOT, "governance"))
import freeze_protocol
exec_start = open(os.path.join(ROOT, "governance/PHASE2_VAL_ACTUAL_EXEC_START_UTC.txt")).read().strip()
f_ok, f_errs = freeze_protocol.verify_freeze(ROOT, os.path.join(ROOT, "governance/FROZEN_BEFORE_PHASE2_VAL.json"), launch_utc=exec_start)
check("2. Pre-launch freeze + binary + RFC-3161 TSA + timestamp ordering", f_ok, f"exec_start={exec_start}, errs={f_errs}")

# 3. Phase-II validation raw JSONL completeness & zero protected families
raw = [json.loads(l) for l in open(os.path.join(ROOT, "runs/phase2_val.jsonl"))]
metas = [r for r in raw if "meta" in r]
rows = [r for r in raw if "meta" not in r]
seeds = sorted({r["seed"] for r in rows})
fams = sorted({r["family"] for r in rows})
check("3. Phase-II validation completeness (12 seeds, 14 arms)",
      seeds == list(range(2001, 2013)) and len(metas) == 12 and len(rows) == 12 * 14 * 148,
      f"seeds=2001..2012, rows={len(rows)}")
check("4. Zero protected external tasks in validation data", fams == ["arc1d", "list"], f"families={fams}")

# 5. Independent recomputation of key contrasts & actual spent-ops ratio
p2 = json.load(open(os.path.join(ROOT, "runs/phase2_val_analysis.json")))
V = {(r["arm"], r["seed"], r["task"]): r for r in rows}
H = metas[0]["H"]
def cdiff(a, b):
    d = collections.defaultdict(list)
    for (x, s, t), r in V.items():
        if x == a:
            d[r["cluster"]].append(r["ok"] - V[(b, s, t)]["ok"])
    return round(st.fmean(st.fmean(v) for v in d.values()), 4)
def spent(a):
    ar = [r for r in rows if r["arm"] == a]
    return st.fmean({r["seed"]: r["discovery_ops"] for r in ar}.values()) / H + st.fmean(r["eval_ops"] for r in ar)

re_ok = True
for nm, a, b in [
    ("L_G2_RECURSIVE - A_PLAIN", "L_G2_RECURSIVE", "A_PLAIN"),
    ("L_G2_RECURSIVE - B_HAND", "L_G2_RECURSIVE", "B_HAND"),
    ("L_G2_RECURSIVE - M_NONREC_COMPUTE", "L_G2_RECURSIVE", "M_NONREC_COMPUTE"),
    ("L_G2_RECURSIVE - K_G2_NO_INHERIT_REGS", "L_G2_RECURSIVE", "K_G2_NO_INHERIT_REGS"),
]:
    got_d = cdiff(a, b)
    exp_d = p2["contrasts"][nm]["cluster_diff"]
    got_r = round(spent(a) / spent(b), 4)
    exp_r = p2["contrasts"][nm]["actual_spent_ops_ratio"]
    if abs(got_d - exp_d) > 1e-4 or abs(got_r - exp_r) > 1e-4:
        print(f"  MISMATCH {nm}: diff {got_d} vs {exp_d}, ratio {got_r} vs {exp_r}")
        re_ok = False
check("5. Independent replay of Phase-II contrasts & actual spent-ops ratios", re_ok, "4/4 primary contrasts verified")

# 6. Tamper suite verification record + standing status governance
tm = json.load(open(os.path.join(ROOT, "governance/tamper_suite_results.json")))
check("6. Deliberate tamper suite record", tm["all_passed"] and tm["passed_count"] == 7, f"{tm['passed_count']}/{tm['total']}")
gt = json.load(open(os.path.join(ROOT, "GATE_ASSESSMENT_V2.json")))
ss = gt["standing_status"]
check("7. Standing status governance discipline",
      ss["AGI"] == "NOT ESTABLISHED" and ss["RSI"] == "EXPERIMENTAL"
      and ss["LEVEL_E"] == "NOT ESTABLISHED" and ss["independent_external_replications"] == 0,
      str(ss))

print("\nRESULT:", "ALL SUCCESSOR OFFLINE VERIFICATION CHECKS PASSED" if ok_all else "VERIFICATION FAILED")
sys.exit(0 if ok_all else 1)
