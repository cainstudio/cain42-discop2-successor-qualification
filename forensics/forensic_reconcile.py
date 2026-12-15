#!/usr/bin/env python3
"""Forensic numerical reconciliation and freeze-imperfection audit for historical DISCOP-1.

Reads ONLY frozen historical files in ../discop1-pilot/ and ../discop1-qualification/repo/.
Never modifies any historical file.
"""
import collections, ctypes, hashlib, json, os, statistics as st, subprocess, sys, tempfile

PILOT = '/root/cain-work/mission-2027-dossier-20261215/discop1-pilot'
QUAL_REPO = '/root/cain-work/mission-2027-dossier-20261215/discop1-qualification/repo'
OUT_DIR = '/root/cain-work/mission-2027-dossier-20261215/discop1-successor/forensics'
os.makedirs(OUT_DIR, exist_ok=True)

def load_jsonl(p):
    rows = [json.loads(l) for l in open(p)]
    return [r for r in rows if 'meta' in r], [r for r in rows if 'meta' not in r]

def reconcile_matrix():
    metas, rows = load_jsonl(os.path.join(PILOT, 'supplement/matrix.jsonl'))
    V = {(r['arm'], r['seed'], r['task']): r for r in rows}
    seeds = sorted({r['seed'] for r in rows})
    pairs = [
        ('C_INVENTED', 'A_PLAIN'),
        ('C_INVENTED', 'B_HAND'),
        ('C_INVENTED_EXACT_ONLY', 'A_PLAIN'),
        ('C_INVENTED_EXACT_ONLY', 'C_INVENTED'),
        ('C_INVENTED_EXACT_ONLY', 'B_HAND'),
        ('E_ONLY_SAME_SLOT_AS_HAND', 'A_PLAIN'),
        ('E_ONLY_OTHER_SLOTS', 'A_PLAIN'),
        ('D_HAND_PLUS_INVENTED', 'B_HAND'),
        ('C_INVENTED', 'F_RANDOM_OPERATORS'),
        ('C_INVENTED', 'G_RANDOM_SEARCH'),
        ('C_INVENTED', 'I_LIBLEARN'),
    ]
    out = {}
    for a, b in pairs:
        ar = [r for r in rows if r['arm'] == a]
        br = [r for r in rows if r['arm'] == b]
        rate_a = st.fmean(r['ok'] for r in ar)
        rate_b = st.fmean(r['ok'] for r in br)
        direct_diff = rate_a - rate_b

        # Per-family row-level rates
        fams = {}
        for f in ('list', 'arc1d'):
            fa = [r['ok'] for r in ar if r['family'] == f]
            fb = [r['ok'] for r in br if r['family'] == f]
            fams[f] = dict(rate_a=round(st.fmean(fa), 6), rate_b=round(st.fmean(fb), 6),
                           diff=round(st.fmean(fa) - st.fmean(fb), 6), n_rows=len(fa))

        # Cluster-level unweighted mean (the primary endpoint definition in DISCOP-1)
        cd = collections.defaultdict(list)
        cfam = {}
        for (x, s, t), r in V.items():
            if x == a and (b, s, t) in V:
                cd[r['cluster']].append(r['ok'] - V[(b, s, t)]['ok'])
                cfam[r['cluster']] = r['family']
        c_means = {k: st.fmean(v) for k, v in cd.items()}
        cluster_diff = st.fmean(c_means.values())
        c_list = [v for k, v in c_means.items() if cfam[k] == 'list']
        c_arc = [v for k, v in c_means.items() if cfam[k] == 'arc1d']
        # Note also: per-cluster exposure counts in list vary (0..10 draws across 10 seeds)!
        list_reps = [len(cd[k]) for k in cd if cfam[k] == 'list']
        arc_reps = [len(cd[k]) for k in cd if cfam[k] == 'arc1d']

        # Seed-level mean
        s_diffs = []
        for s in seeds:
            sa = [V[(a, s, t)]['ok'] for (x, s2, t) in V if x == a and s2 == s and (b, s, t) in V]
            sb = [V[(b, s, t)]['ok'] for (x, s2, t) in V if x == a and s2 == s and (b, s, t) in V]
            s_diffs.append(st.fmean(sa) - st.fmean(sb))

        out[f'{a} - {b}'] = dict(
            pooled_rate_a=round(rate_a, 6),
            pooled_rate_b=round(rate_b, 6),
            direct_pooled_diff=round(direct_diff, 6),
            seed_mean_diff=round(st.fmean(s_diffs), 6),
            cluster_unweighted_diff=round(cluster_diff, 6),
            discrepancy_cluster_minus_pooled=round(cluster_diff - direct_diff, 6),
            n_clusters_total=len(c_means),
            n_clusters_list=len(c_list),
            n_clusters_arc1d=len(c_arc),
            cluster_mean_list=round(st.fmean(c_list), 6),
            cluster_mean_arc1d=round(st.fmean(c_arc), 6),
            row_weight_arc1d=round(18 / 143, 6),
            cluster_weight_arc1d=round(len(c_arc) / len(c_means), 6),
            list_cluster_reps_min_max=[min(list_reps), max(list_reps)],
            arc1d_cluster_reps_min_max=[min(arc_reps), max(arc_reps)],
            by_family_rows=fams,
            seeds_pos=sum(x > 0 for x in s_diffs),
            seeds_tie=sum(x == 0 for x in s_diffs),
            seeds_neg=sum(x < 0 for x in s_diffs),
        )
    return out

def reconcile_pilot24():
    metas, rows = load_jsonl(os.path.join(PILOT, 'runs/pilot.jsonl'))
    an = json.load(open(os.path.join(PILOT, 'runs/analysis.json')))
    tasks = json.load(open(os.path.join(PILOT, 'data/dev_tasks.json')))
    all_clusters = {t['cluster'] for t in tasks if all(len(a) <= 64 and len(b) <= 64 for a, b in t['ex'])}
    seen_clusters = {r['cluster'] for r in rows}
    never_drawn = sorted(all_clusters - seen_clusters)

    V = {(r['arm'], r['seed'], r['task']): r for r in rows}
    seeds = sorted({r['seed'] for r in rows})
    H = metas[0]['H']

    # Check exact agreement with analysis.json + row-vs-cluster reconciliation
    checks = {}
    for cname, cd_an in an['contrasts'].items():
        # parse arm names from analysis.json keys
        if cname.startswith('H: '):
            a, b = ['H_' + x.strip() for x in cname[3:].split(' - ')]
        elif cname.startswith('N: '):
            a, b = ['N_' + x.strip() for x in cname[3:].split(' - ')]
        elif 'PC_ADMITTED' in cname:
            a, b = 'PC_ADMITTED', 'N_STATIC'
        else:
            a, b = 'H_STATIC', 'N_STATIC'
        ra = st.fmean(r['ok'] for r in rows if r['arm'] == a)
        rb = st.fmean(r['ok'] for r in rows if r['arm'] == b)
        cd = collections.defaultdict(list)
        for (x, s, t), r in V.items():
            if x == a:
                cd[r['cluster']].append(r['ok'] - V[(b, s, t)]['ok'])
        c_diff = st.fmean(st.fmean(v) for v in cd.values())
        s_diffs = [st.fmean(V[(a, s, t)]['ok'] - V[(b, s, t)]['ok'] for (x, s2, t) in V if x == a and s2 == s) for s in seeds]
        # Verify spent ops ratio
        led = lambda z: (
            st.fmean(r['ops'] for (x, _, _), r in V.items() if x == z)
            + st.fmean({s: r['invent'] for (x, s, _), r in V.items() if x == z}.values()) / H
        )
        ratio = led(a) / led(b)
        checks[cname] = dict(
            analysis_json_diff=cd_an['diff'],
            recomputed_cluster_diff=round(c_diff, 6),
            exact_match_analysis_json=(abs(round(c_diff, 4) - cd_an['diff']) < 1e-9),
            pooled_row_diff=round(ra - rb, 6),
            seed_mean_diff=round(st.fmean(s_diffs), 6),
            discrepancy_cluster_minus_pooled=round(c_diff - (ra - rb), 6),
            analysis_json_ratio=cd_an['spent_ops_ratio'],
            recomputed_ratio=round(ratio, 6),
            exact_match_ratio=(abs(round(ratio, 3) - cd_an['spent_ops_ratio']) < 1e-9),
            seeds_pos=sum(x > 0 for x in s_diffs),
            seeds_tie=sum(x == 0 for x in s_diffs),
            seeds_neg=sum(x < 0 for x in s_diffs),
            analysis_json_pos_neg=[cd_an['seeds_positive'], cd_an['seeds_negative']],
        )
    return dict(
        total_eligible_clusters=len(all_clusters),
        observed_clusters_in_pilot24=len(seen_clusters),
        never_drawn_clusters=never_drawn,
        contrasts=checks,
    )

def audit_engine_so_equivalence():
    """Compile frozen src/engine.c into a temp shared library and check functional
    replay equivalence on a deterministic probe against frozen src/engine.so."""
    src_c = os.path.join(PILOT, 'src/engine.c')
    orig_so = os.path.join(PILOT, 'src/engine.so')
    with tempfile.TemporaryDirectory() as td:
        rebuilt_so = os.path.join(td, 'engine_rebuilt.so')
        subprocess.run(['gcc', '-O3', '-shared', '-fPIC', src_c, '-o', rebuilt_so], check=True)
        # Run 25 deterministic list tasks with both libraries and compare exact tokens + ops
        sys.path.insert(0, os.path.join(PILOT, 'src'))
        import eng
        tasks = [t for t in eng.load() if t['family'] == 'list'][:25]
        orig_out = []
        for t in tasks:
            r = eng.attempt(t, eng.Ops((), eng.HAND), 20000, 1)
            orig_out.append((t['id'], r['ok'], r['ops'], r['reg'], r['pool'], r['sol']))
        # Swap LIB to rebuilt_so in-memory only (never touches disk)
        lib2 = ctypes.CDLL(rebuilt_so)
        lib2.solve.argtypes = eng.LIB.solve.argtypes
        lib2.eval_tree.argtypes = eng.LIB.eval_tree.argtypes
        eng.LIB = lib2
        new_out = []
        for t in tasks:
            r = eng.attempt(t, eng.Ops((), eng.HAND), 20000, 1)
            new_out.append((t['id'], r['ok'], r['ops'], r['reg'], r['pool'], r['sol']))
        mismatches = [i for i, (a, b) in enumerate(zip(orig_out, new_out)) if a != b]
        return dict(
            tasks_tested=len(tasks),
            bit_identical_outputs=(len(mismatches) == 0),
            mismatches=len(mismatches),
            orig_so_bytes=os.path.getsize(orig_so),
            rebuilt_so_bytes=os.path.getsize(rebuilt_so),
            orig_so_sha256=hashlib.sha256(open(orig_so, 'rb').read()).hexdigest(),
            rebuilt_so_sha256=hashlib.sha256(open(rebuilt_so, 'rb').read()).hexdigest(),
        )

def main():
    res = dict(
        matrix_reconciliation=reconcile_matrix(),
        pilot24_reconciliation=reconcile_pilot24(),
        engine_so_functional_audit=audit_engine_so_equivalence(),
    )
    outp = os.path.join(OUT_DIR, 'forensic_reconciliation.json')
    json.dump(res, open(outp, 'w'), indent=2)
    print("Wrote", outp)
    print("\n=== MATRIX RECONCILIATION (EXACT) ===")
    for k in ('C_INVENTED - A_PLAIN', 'C_INVENTED - B_HAND', 'C_INVENTED_EXACT_ONLY - A_PLAIN',
              'C_INVENTED_EXACT_ONLY - B_HAND', 'E_ONLY_SAME_SLOT_AS_HAND - A_PLAIN', 'E_ONLY_OTHER_SLOTS - A_PLAIN'):
        d = res['matrix_reconciliation'][k]
        print(f"  {k}:")
        print(f"    pooled: {d['pooled_rate_a']:.4f} - {d['pooled_rate_b']:.4f} = {d['direct_pooled_diff']:+.4f} (seed_mean={d['seed_mean_diff']:+.4f})")
        print(f"    cluster({d['n_clusters_total']}={d['n_clusters_list']}L+{d['n_clusters_arc1d']}A): {d['cluster_unweighted_diff']:+.4f} (list={d['cluster_mean_list']:+.4f}, arc1d={d['cluster_mean_arc1d']:+.4f})")
        print(f"    delta(cluster-pooled)={d['discrepancy_cluster_minus_pooled']:+.4f} | arc1d weight: rows={d['row_weight_arc1d']:.3f} vs clusters={d['cluster_weight_arc1d']:.3f}")
    print("\n=== PILOT24 CLUSTER COVERAGE & REPLAY ===")
    p = res['pilot24_reconciliation']
    print(f"  Eligible clusters: {p['total_eligible_clusters']}, Observed: {p['observed_clusters_in_pilot24']}, Never drawn: {p['never_drawn_clusters']}")
    all_ok = all(v['exact_match_analysis_json'] and v['exact_match_ratio'] for v in p['contrasts'].values())
    print(f"  All 12 analysis.json contrasts & spent_ops_ratios match 100%: {all_ok}")
    print("\n=== ENGINE.SO FUNCTIONAL REPLAY AUDIT ===")
    print(" ", res['engine_so_functional_audit'])

if __name__ == '__main__':
    main()
