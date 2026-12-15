#!/usr/bin/env python3
"""DISCOP-2 Successor 15-Arm Causal, Compute-Parity & Recursive-Improvement Study.

Runs strictly on development/validation splits of BIG-bench List Functions + 1D-ARC.
Zero protected external test tasks are accessed or present.
Records complete provenance, itemized actual spent ops, wall time, peak RSS, and raw
per-task JSONL rows.

Usage:
  run_causal_study.py <phase_tag> <first_seed> <n_seeds> <eval_budget> <out_jsonl>
"""
import json, os, random, resource, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '../src')))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '../../discop1-pilot/src')))

import eng2, successor
import invent as discop1_invent  # used ONLY for frozen predecessor/random/macro baselines

H = 1360  # Preregistered confirmatory study amortization horizon (consistent with DISCOP-1)

def rand_tree(rng, ty, sz, holes):
    if sz == 0:
        h = [j for j, t in enumerate(holes) if t == ty]
        return [200 + rng.choice(h)] if h and (ty == eng2.L or rng.random() < 0.7) else ([100 + rng.randrange(10)] if ty == eng2.I else None)
    fs = [f for f in range(eng2.NF) if eng2.R[f] == ty]
    f = rng.choice(fs)
    rest = sz - 1
    if eng2.AR[f] == 1:
        a = rand_tree(rng, eng2.A[f], rest, holes)
        return None if a is None else [f] + a
    q = rng.randint(0, rest)
    a = rand_tree(rng, eng2.A[f], q, holes)
    b = rand_tree(rng, eng2.B[f], rest - q, holes)
    return None if a is None or b is None else [f] + a + b

def random_ops_matched(regs, rng):
    out = []
    for h, sl, vt, expr in regs:
        hl = (eng2.L,) if vt < 0 else (eng2.L, vt)
        for _ in range(3000):
            x = rand_tree(rng, eng2.L, max(1, eng2.size(expr)), hl)
            if x and 200 in x and eng2.size(x) > 0:
                out.append((h, sl, vt, x))
                break
    return out

def rand_program_search(t, budget, rng):
    tr, te = eng2.split(t)
    sp = 0
    while sp < budget:
        p = rand_tree(rng, eng2.L, rng.choice((1, 2, 2, 3, 3, 4, 4, 5, 6)), (eng2.L,))
        if not p:
            continue
        sp += eng2.size(p)
        if all(eng2.run(p, a) == b for a, b in tr):
            return dict(ok=all(eng2.run(p, a) == b for a, b in te), found=True, ops=sp, reg=0, pool=0)
    return dict(ok=False, found=False, ops=sp, reg=0, pool=0)

def run_seed(phase_tag, seed, eval_budget, tasks):
    t0 = time.time()
    rng = random.Random(f'discop2|{phase_tag}|{seed}')
    li = [t for t in tasks if t['family'] == 'list']
    rng.shuffle(li)
    # Disjoint per-seed partitions: R1 (60), R2 (60), EV_list (130) + 18 arc1d = 148 eval tasks
    R1, R2, EV_list = li[:60], li[60:120], li[120:]
    by_arc = {}
    for t in tasks:
        if t['family'] == 'arc1d':
            by_arc.setdefault(t['cluster'], []).append(t)
    EV = EV_list + [rng.choice(v) for _, v in sorted(by_arc.items())]

    INV_R1 = 15000   # Round-1 per-slot exact-inverse budget
    INV_R2 = 20000   # Round-2 per-slot recursive exact-inverse budget (MADD/ROT found in 6k-12k ops)
    STRAT_B = 10000  # Strategy priority learning per-task budget (12 tasks)

    # 1. C_G1_EXACT: Round-1 exactness-screened autonomous invention (no HAND)
    g1_ops, g1_r1, g1_led, g1_meta = successor.run_successor_g1(
        R1, random.Random(f'{seed}|g1'), INV_R1, base_regs=(), use_exact_screen=True, legacy_mode1=False
    )

    # 2. L_G2_RECURSIVE: Full recursive Round-2 successor (inherit_regs=True, inherit_strategy=True)
    g2_ops, g2_r1, g2_r2, g2_led, g2_meta = successor.run_successor_g2(
        R1, R2, random.Random(f'{seed}|g2'), INV_R1, INV_R2, STRAT_B, seed,
        base_regs=(), inherit_regs=True, inherit_strategy=True
    )

    # 3. K_G2_NO_INHERIT_REGS: Ablation removing R1 regs from R2 inverse synthesis
    k1_ops, k1_r1, k1_r2, k1_led, k1_meta = successor.run_successor_g2(
        R1, R2, random.Random(f'{seed}|g2'), INV_R1, INV_R2, STRAT_B, seed,
        base_regs=(), inherit_regs=False, inherit_strategy=True
    )

    # 4. K2_G2_NO_INHERIT_STRAT: Ablation keeping R1 regs in R2 synthesis, removing priority strategy
    k2_ops, k2_r1, k2_r2, k2_led, k2_meta = successor.run_successor_g2(
        R1, R2, random.Random(f'{seed}|g2'), INV_R1, INV_R2, STRAT_B, seed,
        base_regs=(), inherit_regs=True, inherit_strategy=False
    )

    # 5. M_NONREC_COMPUTE: Compute-matched non-recursive control (single forward-only round at INV_R1+INV_R2)
    nr_ops, nr_r1, nr_led, nr_meta = successor.run_successor_g1(
        R1 + R2, random.Random(f'{seed}|nr'), INV_R1 + INV_R2, base_regs=(), use_exact_screen=True, legacy_mode1=False
    )

    # 6. D_HAND_PLUS_G2: Frozen HAND + autonomous Round-2 exactness-screened inventions
    dh_ops, dh_r1, dh_r2, dh_led, dh_meta = successor.run_successor_g2(
        R1, R2, random.Random(f'{seed}|dh'), INV_R1, INV_R2, STRAT_B, seed,
        base_regs=eng2.HAND, inherit_regs=True, inherit_strategy=True
    )

    # 7. F_UNSCREENED_M1 (and J_DISCOP1_PREDECESSOR): Legacy unscreened mode=1 (no exactness filter)
    un_ops, un_r1, un_led, un_meta = successor.run_successor_g1(
        R1, random.Random(f'{seed}|un'), 2 * eval_budget, base_regs=(), use_exact_screen=False, legacy_mode1=True
    )

    # 8. G_RANDOM_OPS: Matched random valid regression operators (same count/size/types as G2)
    rand_regs = random_ops_matched(g2_r1 + g2_r2, random.Random(f'{seed}|randops'))
    rand_ops = eng2.Ops((), rand_regs)

    # 9. I_LIBLEARN: Standard compression-based macro library learning (Stitch-style)
    lib_led = successor.Ledger()
    sols = []
    for t in R1:
        r = eng2.attempt(t, eng2.Ops(), eval_budget, seed)
        lib_led.invent_r1_ops += r['ops']
        if r['ok']:
            sols.append(r['sol'])
    mined_macros = discop1_invent.mine(sols, 8)
    lib_ops = eng2.Ops(mined_macros, ())

    arms = {
        'A_PLAIN': (eng2.Ops(), 0),
        'A_PLAIN_TWIN': (eng2.Ops(), 0),
        'B_HAND': (eng2.Ops((), eng2.HAND), 0),
        'B_HAND_TWIN': (eng2.Ops((), eng2.HAND), 0),
        'C_G1_EXACT': (g1_ops, g1_led.total_discovery_ops),
        'D_HAND_PLUS_G2': (dh_ops, dh_led.total_discovery_ops),
        'F_UNSCREENED_M1': (un_ops, un_led.total_discovery_ops),
        'G_RANDOM_OPS': (rand_ops, g2_led.total_discovery_ops),
        'I_LIBLEARN': (lib_ops, lib_led.total_discovery_ops),
        'K_G2_NO_INHERIT_REGS': (k1_ops, k1_led.total_discovery_ops),
        'K2_G2_NO_INHERIT_STRAT': (k2_ops, k2_led.total_discovery_ops),
        'L_G2_RECURSIVE': (g2_ops, g2_led.total_discovery_ops),
        'M_NONREC_COMPUTE': (nr_ops, nr_led.total_discovery_ops),
    }

    rows = []
    for arm_name, (ops, disc_ops) in arms.items():
        s_off = seed * 7 + (99991 if arm_name.endswith('TWIN') else 1)
        for t in EV:
            r = eng2.attempt(t, ops, eval_budget, s_off)
            rows.append(dict(
                phase=phase_tag, seed=seed, arm=arm_name, task=t['id'], cluster=t['cluster'],
                family=t['family'], ok=int(r['ok']), wrong=int(r['found'] and not r['ok']),
                eval_ops=r['ops'], reg_used=int(r['reg']), pool=r['pool'],
                discovery_ops=disc_ops, eval_budget=eval_budget,
            ))

    # 10. H_RANDOM_SEARCH: Compute-matched random well-typed program search
    rs_rng = random.Random(f'{seed}|randsearch')
    for t in EV:
        r = rand_program_search(t, eval_budget, rs_rng)
        rows.append(dict(
            phase=phase_tag, seed=seed, arm='H_RANDOM_SEARCH', task=t['id'], cluster=t['cluster'],
            family=t['family'], ok=int(r['ok']), wrong=int(r['found'] and not r['ok']),
            eval_ops=r['ops'], reg_used=0, pool=0, discovery_ops=0, eval_budget=eval_budget,
        ))

    def desc_regs(regs):
        return [(eng2.NAMES[h], sl, eng2.show(e)) for h, sl, _, e in regs]

    meta = dict(
        meta=1, phase=phase_tag, seed=seed, eval_budget=eval_budget, H=H,
        n_eval_tasks=len(EV),
        wall_s=round(time.time() - t0, 2),
        peak_rss_kb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        ledgers=dict(
            C_G1_EXACT=g1_led.to_dict(),
            L_G2_RECURSIVE=g2_led.to_dict(),
            K_G2_NO_INHERIT_REGS=k1_led.to_dict(),
            K2_G2_NO_INHERIT_STRAT=k2_led.to_dict(),
            M_NONREC_COMPUTE=nr_led.to_dict(),
            D_HAND_PLUS_G2=dh_led.to_dict(),
            F_UNSCREENED_M1=un_led.to_dict(),
            I_LIBLEARN=lib_led.to_dict(),
        ),
        inventions=dict(
            C_G1_EXACT=desc_regs(g1_r1),
            L_G2_R1=desc_regs(g2_r1),
            L_G2_R2=desc_regs(g2_r2),
            L_G2_R2_used_reg=g2_meta['r2_used_r1_reg_count'],
            K_NO_REGS_R1=desc_regs(k1_r1),
            K_NO_REGS_R2=desc_regs(k1_r2),
            K_NO_REGS_R2_used_reg=k1_meta['r2_used_r1_reg_count'],
            K2_NO_STRAT_R1=desc_regs(k2_r1),
            K2_NO_STRAT_R2=desc_regs(k2_r2),
            K2_NO_STRAT_R2_used_reg=k2_meta['r2_used_r1_reg_count'],
            M_NONREC=desc_regs(nr_r1),
            D_HAND_PLUS_R1=desc_regs(dh_r1),
            D_HAND_PLUS_R2=desc_regs(dh_r2),
            F_UNSCREENED=desc_regs(un_r1),
            I_LIBLEARN_macros=[eng2.show(m[0]) for m in mined_macros],
        ),
        provenance_L_G2=dict(r1=g2_meta['r1_prov'], r2=g2_meta['r2_prov'], strat=g2_meta['strat_info']),
    )
    return meta, rows

def main():
    phase_tag = sys.argv[1]
    s0 = int(sys.argv[2])
    n = int(sys.argv[3])
    bud = int(sys.argv[4])
    outp = sys.argv[5]
    os.makedirs(os.path.dirname(os.path.abspath(outp)), exist_ok=True)
    tasks = eng2.load_dev_tasks()
    for sd in range(s0, s0 + n):
        meta, rows = run_seed(phase_tag, sd, bud, tasks)
        with open(outp, 'a') as f:
            f.write(json.dumps(meta) + '\n')
            for r in rows:
                f.write(json.dumps(r) + '\n')
        cnts = {}
        for r in rows:
            cnts[r['arm']] = cnts.get(r['arm'], 0) + r['ok']
        print(
            f"[{phase_tag}] seed={sd} wall={meta['wall_s']}s "
            f"L_G2(r1={len(meta['inventions']['L_G2_R1'])},r2={len(meta['inventions']['L_G2_R2'])},reg_used={meta['inventions']['L_G2_R2_used_reg']}) "
            f"K_NOR(r2={len(meta['inventions']['K_NO_REGS_R2'])}) "
            f"NR={len(meta['inventions']['M_NONREC'])} | "
            + " ".join(f"{k}={cnts[k]}" for k in ('A_PLAIN', 'B_HAND', 'C_G1_EXACT', 'K2_G2_NO_INHERIT_STRAT', 'L_G2_RECURSIVE', 'K_G2_NO_INHERIT_REGS', 'M_NONREC_COMPUTE', 'D_HAND_PLUS_G2', 'F_UNSCREENED_M1')),
            flush=True,
        )

if __name__ == '__main__':
    main()
