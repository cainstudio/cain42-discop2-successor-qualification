"""Domain-Agnostic DISCOP-2 Successor Core (for Gate E Cross-Domain Transfer).

Implements the exact same autonomous exact-inverse discovery and recursive Round-2
inverse synthesis algorithm over ANY user-supplied DomainDSL (strings, continuous
equations, integer lists, bitvectors) with ZERO domain-specific hardcoded inverses.

Human-authored vs. CAIN-autonomous boundary:
- Human-authored: this generic enumerator, injectivity-probe schema, round-trip
  validity schema (left-inverse e(h(v, S), v) == S and right-inverse h(v, e(y, v)) == y),
  and per-domain forward DSL primitives.
- CAIN-autonomous: deciding which forward combiners are injective, synthesizing exact
  inverse expressions in R1 and bidirectionally via R1 inverses in R2, validating via
  independent adversarial counterexamples, and applying discovered inverses to goal
  regression on unfamiliar tasks.
"""
import collections, math, random

class OpSpec:
    def __init__(self, name, arg_types, ret_type, fn):
        self.name = name
        self.arg_types = tuple(arg_types)
        self.ret_type = ret_type
        self.fn = fn

class DomainDSL:
    """Abstract interface a domain provides (forward primitives ONLY — zero inverses)."""
    name = "abstract"
    primary_type = "T"

    def ops(self):
        raise NotImplementedError

    def constants(self):
        """List of (type, value, repr_str)."""
        raise NotImplementedError

    def sample_inputs(self, rng, n):
        raise NotImplementedError

    def sample_aux(self, typ, primary_val, rng, adversarial=False):
        raise NotImplementedError

    def perturb(self, val, mode, rng):
        raise NotImplementedError

    def eq(self, a, b):
        return a == b

    def val_key(self, v):
        return v

    def valid_val(self, v):
        return v is not None

def eval_ast(ast, env, op_map, domain):
    """Evaluate AST node: ('var', idx) | ('const', val, repr) | ('app', op_name, args...).
    Returns (value_or_None, ops_spent)."""
    kind = ast[0]
    if kind == 'var':
        return env[ast[1]], 0
    if kind == 'const':
        return ast[1], 0
    op = op_map[ast[1]]
    args = []
    spent = 1
    for ch in ast[2:]:
        v, c = eval_ast(ch, env, op_map, domain)
        spent += c
        if not domain.valid_val(v):
            return None, spent
        args.append(v)
    try:
        out = op.fn(*args)
    except Exception:
        return None, spent
    if not domain.valid_val(out):
        return None, spent
    return out, spent

def show_ast(ast):
    kind = ast[0]
    if kind == 'var':
        return ['x', 'v', 'w'][ast[1]]
    if kind == 'const':
        return ast[2]
    return f"{ast[1]}({','.join(show_ast(c) for c in ast[2:])})"

def ast_size(ast):
    if ast[0] in ('var', 'const'):
        return 0
    return 1 + sum(ast_size(c) for c in ast[2:])

def _substitute_var0(ast, replacement):
    if ast[0] == 'var' and ast[1] == 0:
        return replacement
    if ast[0] in ('var', 'const'):
        return ast
    return ('app', ast[1]) + tuple(_substitute_var0(c, replacement) for c in ast[2:])

def solve_domain(domain, examples, arg_types, regs=(), budget=12000, max_cost=4):
    """Bottom-up observational-equivalence enumerator with optional bidirectional
    goal regression using discovered exact inverses `regs`.
    Every primitive evaluation on the batch costs 1 op; returns (ast_or_None, stats).
    """
    op_list = domain.ops()
    op_map = {o.name: o for o in op_list}
    nex = len(examples)
    ops_n = 0

    # Pool by (type, cost): list of (ast, tuple_of_outputs, key)
    pool = collections.defaultdict(list)
    seen = {}  # (type, key) -> ast

    # Goals for bidirectional regression: list of dict(vals, key, parent, reg, v_ast, depth)
    target_vals = tuple(y for _, y in examples)
    target_key = tuple(domain.val_key(y) for y in target_vals)
    goals = [dict(vals=target_vals, key=target_key, parent=-1, reg=None, v_ast=None, depth=0, done=0)]
    goal_keys = {target_key: 0}

    def reconstruct(g_idx, leaf_ast):
        cur = leaf_ast
        while goals[g_idx]['parent'] >= 0:
            g = goals[g_idx]
            h_name, sl, _ = g['reg'][:3]
            h_op = op_map[h_name]
            if len(h_op.arg_types) == 1:
                cur = ('app', h_name, cur)
            elif sl == 0:
                cur = ('app', h_name, cur, g['v_ast'])
            else:
                cur = ('app', h_name, g['v_ast'], cur)
            g_idx = g['parent']
        return cur

    def add_entry(typ, cost, ast, vals):
        k = tuple(domain.val_key(v) for v in vals)
        if (typ, k) in seen:
            return None
        seen[(typ, k)] = ast
        pool[(typ, cost)].append((ast, vals, k))
        if typ == domain.primary_type and k in goal_keys:
            g_idx = goal_keys[k]
            return reconstruct(g_idx, ast), (g_idx > 0)
        return None

    # Cost 1: input variables & domain constants
    for j, t in enumerate(arg_types):
        vals = tuple(inp[j] for inp, _ in examples)
        hit = add_entry(t, 1, ('var', j), vals)
        if hit:
            return hit[0], dict(ops=ops_n, reg=hit[1], pool=len(seen), goals=len(goals))
    for t, cv, crepr in domain.constants():
        vals = tuple(cv for _ in range(nex))
        add_entry(t, 1, ('const', cv, crepr), vals)

    rops = 0
    for c in range(2, max_cost + 1):
        # Goal regression using supplied exact inverses (capped at 40% ops)
        if regs:
            for gi in range(len(goals)):
                g = goals[gi]
                if g['depth'] >= 2:
                    continue
                for reg in regs:
                    h_name, sl, vt, inv_ast = reg
                    inv_sz = max(1, ast_size(inv_ast))
                    h_op = op_map[h_name]
                    if vt is None:
                        if g['done'] > 0:
                            continue
                        v_cands = [(None, None)]
                    else:
                        v_cands = []
                        for vc in range(1, min(c, 3)):
                            if g['done'] >= c - 1 and vc < c - 1:
                                continue
                            for va, vv, _ in pool[(vt, vc)]:
                                v_cands.append((va, vv))
                    for va, vv in v_cands:
                        if ops_n >= budget or rops * 10 > 4 * (ops_n + 1000):
                            break
                        ops_n += inv_sz
                        rops += inv_sz
                        sub_vals = []
                        ok = True
                        for x in range(nex):
                            env = (g['vals'][x],) if vt is None else (g['vals'][x], vv[x])
                            sv, _ = eval_ast(inv_ast, env, op_map, domain)
                            if not domain.valid_val(sv):
                                ok = False
                                break
                            sub_vals.append(sv)
                        if not ok:
                            continue
                        # Verify forward soundness h(v, sub) == goal
                        ops_n += 1
                        rops += 1
                        for x in range(nex):
                            try:
                                if vt is None:
                                    check_y = h_op.fn(sub_vals[x])
                                elif sl == 0:
                                    check_y = h_op.fn(sub_vals[x], vv[x])
                                else:
                                    check_y = h_op.fn(vv[x], sub_vals[x])
                            except Exception:
                                ok = False
                                break
                            if not domain.valid_val(check_y) or not domain.eq(check_y, g['vals'][x]):
                                ok = False
                                break
                        if not ok:
                            continue
                        sk = tuple(domain.val_key(v) for v in sub_vals)
                        if sk in goal_keys or len(goals) >= 512:
                            continue
                        new_gi = len(goals)
                        goals.append(dict(vals=tuple(sub_vals), key=sk, parent=gi, reg=reg, v_ast=va, depth=g['depth'] + 1, done=0))
                        goal_keys[sk] = new_gi
                        if (domain.primary_type, sk) in seen:
                            return reconstruct(new_gi, seen[(domain.primary_type, sk)]), dict(ops=ops_n, reg=True, pool=len(seen), goals=len(goals))
                g['done'] = c - 1

        # Forward bottom-up enumeration at cost c
        for op in op_list:
            ar = len(op.arg_types)
            if ar == 1:
                for a_ast, a_vals, _ in pool[(op.arg_types[0], c - 1)]:
                    if ops_n >= budget:
                        return None, dict(ops=ops_n, reg=False, pool=len(seen), goals=len(goals))
                    ops_n += 1
                    outs = []
                    ok = True
                    for x in range(nex):
                        try:
                            v = op.fn(a_vals[x])
                        except Exception:
                            ok = False
                            break
                        if not domain.valid_val(v):
                            ok = False
                            break
                        outs.append(v)
                    if ok:
                        hit = add_entry(op.ret_type, c, ('app', op.name, a_ast), tuple(outs))
                        if hit:
                            return hit[0], dict(ops=ops_n, reg=hit[1], pool=len(seen), goals=len(goals))
            elif ar == 2:
                for ca in range(1, c - 1):
                    cb = c - 1 - ca
                    for a_ast, a_vals, _ in pool[(op.arg_types[0], ca)]:
                        for b_ast, b_vals, _ in pool[(op.arg_types[1], cb)]:
                            if ops_n >= budget:
                                return None, dict(ops=ops_n, reg=False, pool=len(seen), goals=len(goals))
                            ops_n += 1
                            outs = []
                            ok = True
                            for x in range(nex):
                                try:
                                    v = op.fn(a_vals[x], b_vals[x])
                                except Exception:
                                    ok = False
                                    break
                                if not domain.valid_val(v):
                                    ok = False
                                    break
                                outs.append(v)
                            if ok:
                                hit = add_entry(op.ret_type, c, ('app', op.name, a_ast, b_ast), tuple(outs))
                                if hit:
                                    return hit[0], dict(ops=ops_n, reg=hit[1], pool=len(seen), goals=len(goals))
    return None, dict(ops=ops_n, reg=False, pool=len(seen), goals=len(goals))

def discover_domain_inverses(domain, rng, budget_r1=4000, budget_r2=12000, max_cost=4):
    """Autonomous 2-round exact-inverse discovery over ANY DomainDSL (zero hardcoded inverses)."""
    op_list = domain.ops()
    op_map = {o.name: o for o in op_list}
    vals = domain.sample_inputs(rng, 40)
    slots = [
        (o.name, sl, None if len(o.arg_types) == 1 else o.arg_types[1 - sl])
        for o in op_list if o.ret_type == domain.primary_type
        for sl, at in enumerate(o.arg_types) if at == domain.primary_type
    ]
    probe_ops = 0
    inv_ops = {'R1': 0, 'R2': 0}
    val_ops = {'R1': 0, 'R2': 0}

    def eval_comb(h_name, sl, vt, S, v):
        op = op_map[h_name]
        try:
            res = op.fn(S) if vt is None else (op.fn(S, v) if sl == 0 else op.fn(v, S))
        except Exception:
            return None
        return res if domain.valid_val(res) else None

    def probe_inj(h_name, sl, vt):
        nonlocal probe_ops
        valid = 0
        for i in range(24):
            S1 = rng.choice(vals)
            S2 = domain.perturb(S1, i % 6, rng)
            if domain.eq(S1, S2):
                continue
            v = None if vt is None else domain.sample_aux(vt, S1, rng, adversarial=False)
            y1 = eval_comb(h_name, sl, vt, S1, v)
            y2 = eval_comb(h_name, sl, vt, S2, v)
            probe_ops += 2
            if not domain.valid_val(y1) or not domain.valid_val(y2):
                continue
            valid += 1
            if domain.eq(y1, y2):
                return False
        return valid >= 4

    def validate(h_name, sl, vt, inv_ast, rtag):
        tot = lok = rok = nt = 0
        sz = max(1, ast_size(inv_ast))
        for i in range(48):
            S = rng.choice(vals)
            v = None if vt is None else domain.sample_aux(vt, S, rng, adversarial=(i < 16))
            y = eval_comb(h_name, sl, vt, S, v)
            val_ops[rtag] += 1
            if not domain.valid_val(y):
                continue
            env = (y,) if vt is None else (y, v)
            pred, _ = eval_ast(inv_ast, env, op_map, domain)
            val_ops[rtag] += sz
            tot += 1
            if domain.valid_val(pred):
                if domain.eq(pred, S):
                    lok += 1
                if not domain.eq(pred, y):
                    nt += 1
                re_y = eval_comb(h_name, sl, vt, pred, v)
                val_ops[rtag] += 1
                if domain.valid_val(re_y) and domain.eq(re_y, y):
                    rok += 1
        return (tot >= 15 and lok / tot >= 0.98 and rok / tot >= 0.98 and nt / tot >= 0.50), dict(
            tot=tot, left_acc=round(lok / tot, 4) if tot else 0.0, right_acc=round(rok / tot, 4) if tot else 0.0
        )

    injective_slots = []
    rejected_noninj = []
    for h_name, sl, vt in slots:
        if probe_inj(h_name, sl, vt):
            injective_slots.append((h_name, sl, vt))
        else:
            rejected_noninj.append((h_name, sl))

    def run_round(rtag, driver_regs, target_slots, budget):
        found = []
        prov = []
        for h_name, sl, vt in target_slots:
            ex = []
            for _ in range(200):
                S = rng.choice(vals)
                v = None if vt is None else domain.sample_aux(vt, S, rng)
                y = eval_comb(h_name, sl, vt, S, v)
                inv_ops[rtag] += 1
                if domain.valid_val(y) and not domain.eq(y, S):
                    ex.append(((y,) if vt is None else (y, v), S))
                if len(ex) == 8:
                    break
            if len(ex) < 6:
                continue
            arg_t = (domain.primary_type,) if vt is None else (domain.primary_type, vt)
            ast, st = solve_domain(domain, ex, arg_t, regs=driver_regs, budget=budget, max_cost=max_cost)
            inv_ops[rtag] += st['ops']
            if ast is None:
                prov.append(dict(round=rtag, combiner=h_name, slot=sl, decision='NOT_FOUND', ops=st['ops']))
                continue
            ok, vinfo = validate(h_name, sl, vt, ast, rtag)
            prov.append(dict(round=rtag, combiner=h_name, slot=sl, expr=show_ast(ast),
                             decision='ACCEPTED_EXACT' if ok else 'REJECTED_INEXACT',
                             ops=st['ops'], used_reg=st['reg'], validation=vinfo))
            if ok:
                found.append((h_name, sl, vt, ast))
        return found, prov

    r1_regs, r1_prov = run_round('R1', (), injective_slots, budget_r1)
    have = {(h, sl) for h, sl, _, _ in r1_regs}
    rem = [s for s in injective_slots if (s[0], s[1]) not in have]
    r2_regs, r2_prov = run_round('R2', r1_regs, rem, budget_r2)

    return dict(
        domain=domain.name,
        total_slots=len(slots),
        injective_slots=[(h, sl) for h, sl, _ in injective_slots],
        rejected_noninjective=rejected_noninj,
        r1_inverses=[(h, sl, show_ast(a)) for h, sl, _, a in r1_regs],
        r2_inverses=[(h, sl, show_ast(a)) for h, sl, _, a in r2_regs],
        r2_used_r1_reg=sum(1 for p in r2_prov if p.get('decision') == 'ACCEPTED_EXACT' and p.get('used_reg')),
        ops=dict(probe=probe_ops, invent_r1=inv_ops['R1'], val_r1=val_ops['R1'],
                 invent_r2=inv_ops['R2'], val_r2=val_ops['R2']),
        provenance=r1_prov + r2_prov,
    ), (r1_regs + r2_regs)
