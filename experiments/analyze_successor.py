#!/usr/bin/env python3
"""Comprehensive statistical, causal, compute-parity, and recursive-improvement analyzer
for DISCOP-2 Successor studies (Phase I Dev & Phase II Validation).

Reports BOTH cluster-unweighted AND pooled/seed-level AND per-family metrics side-by-side,
itemized actual spent-ops accounting (zero hidden costs), improver-level Gate F metrics,
Holm-Bonferroni multiplicity correction, and variance-derived confirmatory power calculations.
"""
import collections, json, math, os, random, statistics as st, sys

sys.path.insert(0, '/root/cain-work/mission-2027-dossier-20261215/prototype/preflight')
from preflight import n_needed, power, sd_upper

def paired_sign_flip_p(xs, n_perm=15000, seed=42):
    nz = [x for x in xs if abs(x) > 1e-12]
    n = len(xs)
    obs = st.fmean(xs) if n else 0.0
    if not nz:
        return 1.0, 1.0
    if len(nz) <= 13:
        m = len(nz)
        tot = 1 << m
        g1 = g2 = 0
        for mask in range(tot):
            s = sum(v if (mask >> i) & 1 else -v for i, v in enumerate(nz)) / n
            if s >= obs - 1e-12:
                g1 += 1
            if abs(s) >= abs(obs) - 1e-12:
                g2 += 1
        return g1 / tot, g2 / tot
    rng = random.Random(seed)
    g1 = g2 = 0
    for _ in range(n_perm):
        s = sum(v if rng.getrandbits(1) else -v for v in nz) / n
        if s >= obs - 1e-12:
            g1 += 1
        if abs(s) >= abs(obs) - 1e-12:
            g2 += 1
    return (g1 + 1) / (n_perm + 1), (g2 + 1) / (n_perm + 1)

def boot_ci(xs, reps=4000, seed=7):
    rng = random.Random(seed)
    n = len(xs)
    bs = sorted(st.fmean(rng.choices(xs, k=n)) for _ in range(reps))
    return [round(bs[int(0.025 * reps)], 4), round(bs[int(0.975 * reps)], 4)]

def holm(pdict):
    items = sorted(pdict.items(), key=lambda kv: kv[1])
    m = len(items)
    out = {}
    prev = 0.0
    for i, (k, p) in enumerate(items):
        adj = min(1.0, max(prev, p * (m - i)))
        out[k] = round(adj, 6)
        prev = adj
    return out

def analyze_file(jsonl_path, out_json_path):
    raw = [json.loads(l) for l in open(jsonl_path)]
    metas = [r for r in raw if 'meta' in r]
    rows = [r for r in raw if 'meta' not in r]
    seeds = sorted({r['seed'] for r in rows})
    arms = sorted({r['arm'] for r in rows})
    V = {(r['arm'], r['seed'], r['task']): r for r in rows}
    H = metas[0]['H']

    # Per-arm performance & ACTUAL spent-ops ledger
    arm_summary = {}
    for a in arms:
        ar = [r for r in rows if r['arm'] == a]
        li = [r for r in ar if r['family'] == 'list']
        ac = [r for r in ar if r['family'] == 'arc1d']
        per_seed_ok = [st.fmean(r['ok'] for r in ar if r['seed'] == s) for s in seeds]
        mean_disc = st.fmean({r['seed']: r['discovery_ops'] for r in ar}.values())
        mean_eval = st.fmean(r['eval_ops'] for r in ar)
        actual_spent_per_task = mean_disc / H + mean_eval
        arm_summary[a] = dict(
            seeds=len(seeds),
            n_evals=len(ar),
            pooled_solve=round(st.fmean(r['ok'] for r in ar), 4),
            solves=sum(r['ok'] for r in ar),
            solve_list=round(st.fmean(r['ok'] for r in li), 4),
            solve_arc1d=round(st.fmean(r['ok'] for r in ac), 4),
            seed_sd=round(st.stdev(per_seed_ok), 4) if len(per_seed_ok) > 1 else 0.0,
            wrong_total=sum(r['wrong'] for r in ar),
            wrong_rate=round(sum(r['wrong'] for r in ar) / len(ar), 4),
            reg_used_rate=round(st.fmean(r['reg_used'] for r in ar), 4),
            mean_discovery_ops=round(mean_disc, 1),
            amortized_discovery_per_task=round(mean_disc / H, 1),
            mean_eval_ops=round(mean_eval, 1),
            actual_spent_ops_per_task=round(actual_spent_per_task, 1),
        )

    # Gate F Improver-Level Discovery Metrics (direct mechanism test!)
    inv_metrics = {}
    for key, r1k, r2k, urk, lk in [
        ('C_G1_EXACT', 'C_G1_EXACT', None, None, 'C_G1_EXACT'),
        ('L_G2_RECURSIVE', 'L_G2_R1', 'L_G2_R2', 'L_G2_R2_used_reg', 'L_G2_RECURSIVE'),
        ('K_G2_NO_INHERIT_REGS', 'K_NO_REGS_R1', 'K_NO_REGS_R2', 'K_NO_REGS_R2_used_reg', 'K_G2_NO_INHERIT_REGS'),
        ('K2_G2_NO_INHERIT_STRAT', 'K2_NO_STRAT_R1', 'K2_NO_STRAT_R2', 'K2_NO_STRAT_R2_used_reg', 'K2_G2_NO_INHERIT_STRAT'),
        ('M_NONREC_COMPUTE', 'M_NONREC', None, None, 'M_NONREC_COMPUTE'),
        ('D_HAND_PLUS_G2', 'D_HAND_PLUS_R1', 'D_HAND_PLUS_R2', None, 'D_HAND_PLUS_G2'),
    ]:
        r1_cnts = [len(m['inventions'][r1k]) for m in metas]
        r2_cnts = [len(m['inventions'][r2k]) for m in metas] if r2k else [0] * len(metas)
        tot_cnts = [a + b for a, b in zip(r1_cnts, r2_cnts)]
        ur_cnts = [m['inventions'][urk] for m in metas] if urk else [0] * len(metas)
        disc_ops = [m['ledgers'][lk]['total_discovery_ops'] for m in metas]
        inv_only_ops = [m['ledgers'][lk]['probe_ops'] + m['ledgers'][lk]['invent_r1_ops'] + m['ledgers'][lk]['validate_r1_ops']
                        + m['ledgers'][lk]['invent_r2_ops'] + m['ledgers'][lk]['validate_r2_ops'] for m in metas]
        slot_freq = collections.Counter()
        r2_slot_freq = collections.Counter()
        for m in metas:
            for h, sl, expr in m['inventions'][r1k]:
                slot_freq[f'{h}[{sl}]:{expr}'] += 1
            if r2k:
                for h, sl, expr in m['inventions'][r2k]:
                    slot_freq[f'{h}[{sl}]:{expr}'] += 1
                    r2_slot_freq[f'{h}[{sl}]:{expr}'] += 1
        inv_metrics[key] = dict(
            mean_r1_exact=round(st.fmean(r1_cnts), 2),
            mean_r2_exact=round(st.fmean(r2_cnts), 2),
            mean_total_exact=round(st.fmean(tot_cnts), 2),
            r2_used_r1_reg_total=sum(ur_cnts),
            r2_total_found=sum(r2_cnts),
            mean_total_discovery_ops=round(st.fmean(disc_ops), 1),
            mean_inverse_only_ops=round(st.fmean(inv_only_ops), 1),
            ops_per_exact_inverse=round(st.fmean(inv_only_ops) / max(1e-9, st.fmean(tot_cnts)), 1),
            r2_inverses_discovered=dict(r2_slot_freq.most_common()),
            all_inverses_discovered=dict(slot_freq.most_common()),
        )

    # Paired Gate F improver-level contrast: exact inverses found by L_G2 vs M_NONREC and vs K_NO_REGS
    l_tot = [len(m['inventions']['L_G2_R1']) + len(m['inventions']['L_G2_R2']) for m in metas]
    k_tot = [len(m['inventions']['K_NO_REGS_R1']) + len(m['inventions']['K_NO_REGS_R2']) for m in metas]
    k2_tot = [len(m['inventions']['K2_NO_STRAT_R1']) + len(m['inventions']['K2_NO_STRAT_R2']) for m in metas]
    nr_tot = [len(m['inventions']['M_NONREC']) for m in metas]
    g1_tot = [len(m['inventions']['C_G1_EXACT']) for m in metas]

    improver_contrasts = {}
    for nm, a_v, b_v in [
        ('exact_inverses: L_G2 - C_G1', l_tot, g1_tot),
        ('exact_inverses: L_G2 - K_G2_NO_INHERIT_REGS', l_tot, k_tot),
        ('exact_inverses: L_G2 - M_NONREC_COMPUTE', l_tot, nr_tot),
        ('exact_inverses: K2_G2_NO_STRAT - K_G2_NO_INHERIT_REGS', k2_tot, k_tot),
        ('exact_inverses: K2_G2_NO_STRAT - M_NONREC_COMPUTE', k2_tot, nr_tot),
    ]:
        diff = [u - v for u, v in zip(a_v, b_v)]
        p1, p2 = paired_sign_flip_p(diff, seed=77)
        improver_contrasts[nm] = dict(
            mean_diff=round(st.fmean(diff), 3),
            seeds_pos=sum(x > 0 for x in diff),
            seeds_tie=sum(x == 0 for x in diff),
            seeds_neg=sum(x < 0 for x in diff),
            perm_p_one=round(p1, 6),
            perm_p_two=round(p2, 6),
        )

    # Downstream contrasts (both cluster-unweighted and pooled/seed-level)
    pairs = [
        ('L_G2_RECURSIVE - A_PLAIN', 'L_G2_RECURSIVE', 'A_PLAIN', 'primary'),
        ('L_G2_RECURSIVE - B_HAND', 'L_G2_RECURSIVE', 'B_HAND', 'primary'),
        ('L_G2_RECURSIVE - C_G1_EXACT', 'L_G2_RECURSIVE', 'C_G1_EXACT', 'primary'),
        ('L_G2_RECURSIVE - K_G2_NO_INHERIT_REGS', 'L_G2_RECURSIVE', 'K_G2_NO_INHERIT_REGS', 'primary'),
        ('L_G2_RECURSIVE - K2_G2_NO_INHERIT_STRAT', 'L_G2_RECURSIVE', 'K2_G2_NO_INHERIT_STRAT', 'ablation'),
        ('L_G2_RECURSIVE - M_NONREC_COMPUTE', 'L_G2_RECURSIVE', 'M_NONREC_COMPUTE', 'primary'),
        ('L_G2_RECURSIVE - F_UNSCREENED_M1', 'L_G2_RECURSIVE', 'F_UNSCREENED_M1', 'ablation'),
        ('L_G2_RECURSIVE - G_RANDOM_OPS', 'L_G2_RECURSIVE', 'G_RANDOM_OPS', 'control'),
        ('L_G2_RECURSIVE - H_RANDOM_SEARCH', 'L_G2_RECURSIVE', 'H_RANDOM_SEARCH', 'control'),
        ('L_G2_RECURSIVE - I_LIBLEARN', 'L_G2_RECURSIVE', 'I_LIBLEARN', 'control'),
        ('K2_G2_NO_INHERIT_STRAT - A_PLAIN', 'K2_G2_NO_INHERIT_STRAT', 'A_PLAIN', 'ablation'),
        ('K2_G2_NO_INHERIT_STRAT - B_HAND', 'K2_G2_NO_INHERIT_STRAT', 'B_HAND', 'ablation'),
        ('C_G1_EXACT - A_PLAIN', 'C_G1_EXACT', 'A_PLAIN', 'ablation'),
        ('C_G1_EXACT - F_UNSCREENED_M1', 'C_G1_EXACT', 'F_UNSCREENED_M1', 'ablation'),
        ('C_G1_EXACT - B_HAND', 'C_G1_EXACT', 'B_HAND', 'ablation'),
        ('D_HAND_PLUS_G2 - B_HAND', 'D_HAND_PLUS_G2', 'B_HAND', 'primary'),
        ('A_PLAIN_TWIN - A_PLAIN', 'A_PLAIN_TWIN', 'A_PLAIN', 'neg_control'),
        ('B_HAND_TWIN - B_HAND', 'B_HAND_TWIN', 'B_HAND', 'neg_control'),
    ]

    contrasts = {}
    for nm, a, b, grp in pairs:
        cd = collections.defaultdict(list)
        cfam = {}
        for (x, s, t), r in V.items():
            if x == a:
                cd[r['cluster']].append(r['ok'] - V[(b, s, t)]['ok'])
                cfam[r['cluster']] = r['family']
        c_means = {k: st.fmean(v) for k, v in cd.items()}
        xs = list(c_means.values())
        c_sd = st.stdev(xs) if len(xs) > 1 else 0.0
        c_sd_up = sd_upper(xs) if len(xs) > 1 else 0.0
        p1, p2 = paired_sign_flip_p(xs, seed=101)
        dz = (st.fmean(xs) / c_sd) if c_sd > 0 else 0.0

        s_diffs = [
            st.fmean(V[(a, s, t)]['ok'] - V[(b, s, t)]['ok'] for (x, s2, t) in V if x == a and s2 == s)
            for s in seeds
        ]
        sp1, sp2 = paired_sign_flip_p(s_diffs, seed=202)
        pooled_diff = arm_summary[a]['pooled_solve'] - arm_summary[b]['pooled_solve']
        spent_ratio = arm_summary[a]['actual_spent_ops_per_task'] / arm_summary[b]['actual_spent_ops_per_task']

        contrasts[nm] = dict(
            group=grp,
            clusters=len(xs),
            cluster_diff=round(st.fmean(xs), 4),
            cluster_ci95=boot_ci(xs, 3000, 7),
            cluster_sd=round(c_sd, 4),
            cluster_sd_upper80=round(c_sd_up, 4),
            cluster_dz=round(dz, 4),
            cluster_perm_p_one=round(p1, 6),
            cluster_perm_p_two=round(p2, 6),
            by_family={f: round(st.fmean(v for k, v in c_means.items() if cfam[k] == f), 4) for f in sorted(set(cfam.values()))},
            pooled_diff=round(pooled_diff, 4),
            seed_mean_diff=round(st.fmean(s_diffs), 4),
            seed_sd=round(st.stdev(s_diffs), 4) if len(s_diffs) > 1 else 0.0,
            seed_perm_p_one=round(sp1, 6),
            seeds_pos=sum(x > 0 for x in s_diffs),
            seeds_tie=sum(x == 0 for x in s_diffs),
            seeds_neg=sum(x < 0 for x in s_diffs),
            actual_spent_ops_ratio=round(spent_ratio, 4),
            clusters_needed_90pct_at_005=n_needed(c_sd, 0.05, 0.0125, 0.90, 'paired') if c_sd > 0 else 2,
            clusters_needed_90pct_pess=n_needed(c_sd_up, 0.05, 0.0125, 0.90, 'paired') if c_sd_up > 0 else 2,
        )

    prim_p = {k: v['cluster_perm_p_one'] for k, v in contrasts.items() if v['group'] == 'primary'}
    hp = holm(prim_p)
    for k in hp:
        contrasts[k]['holm_p_one'] = hp[k]

    out = dict(
        phase=metas[0]['phase'],
        seeds=seeds,
        n_seeds=len(seeds),
        n_rows=len(rows),
        wall_total_s=round(sum(m['wall_s'] for m in metas), 1),
        peak_rss_mb=round(max(m['peak_rss_kb'] for m in metas) / 1024.0, 1),
        arms=arm_summary,
        improver_metrics=inv_metrics,
        improver_contrasts=improver_contrasts,
        contrasts=contrasts,
    )
    json.dump(out, open(out_json_path, 'w'), indent=2)
    print(f"Wrote {out_json_path} ({out['phase']}, {out['n_seeds']} seeds, {out['n_rows']} rows, wall={out['wall_total_s']}s, peak_rss={out['peak_rss_mb']}MB)")
    print("\n=== ARMS (SOLVE + ACTUAL FULL-LEDGER SPENT OPS) ===")
    for a, d in arm_summary.items():
        print(f"  {a:24s} solve={d['pooled_solve']:.4f} (L={d['solve_list']:.4f}, A={d['solve_arc1d']:.4f}) wrong={d['wrong_total']:2d} disc_ops={d['mean_discovery_ops']:8.0f} actual_spent/task={d['actual_spent_ops_per_task']:7.1f}")
    print("\n=== GATE F IMPROVER-LEVEL METRICS ===")
    for k, d in inv_metrics.items():
        print(f"  {k:24s} R1={d['mean_r1_exact']:.2f} R2={d['mean_r2_exact']:.2f} TOT={d['mean_total_exact']:.2f} R2_used_R1_reg={d['r2_used_r1_reg_total']}/{d['r2_total_found']} inv_ops={d['mean_inverse_only_ops']:8.0f} ops/inv={d['ops_per_exact_inverse']:7.0f}")
    for k, d in improver_contrasts.items():
        print(f"  {k:44s} diff={d['mean_diff']:+.3f} ({d['seeds_pos']}+/{d['seeds_tie']}0/{d['seeds_neg']}-) p1={d['perm_p_one']:.4f}")
    print("\n=== DOWNSTREAM CONTRASTS ===")
    for k, v in contrasts.items():
        hs = f" holm={v['holm_p_one']:.4f}" if 'holm_p_one' in v else ''
        print(f"  {k:40s} c={v['cluster_diff']:+.4f} CI={v['cluster_ci95']} p1={v['cluster_perm_p_one']:.4f}{hs} | pool={v['pooled_diff']:+.4f} ({v['seeds_pos']}+/{v['seeds_tie']}0/{v['seeds_neg']}-) ratio={v['actual_spent_ops_ratio']:.3f} n90={v['clusters_needed_90pct_at_005']}")

if __name__ == '__main__':
    analyze_file(sys.argv[1], sys.argv[2])
