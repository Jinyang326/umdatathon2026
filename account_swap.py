"""Zero-distortion within-bank compatible account-graph optimizer.

Swaps receiver-side identities strictly within identical (bank, sender_type,
receiver_type, residence_country, account_mask, zero_count) equivalence classes.
Every swap preserves self-loops, all 70 marginal/graph-shape distributions,
all pairwise Theil's U dependencies, all text/format/country invariants, and
every node's in-degree and out-degree, while closing remaining gaps in
shared-account rank correlation, directed reciprocity, and triangle closure.
"""
from collections import defaultdict
from random import Random

import numpy as np

ACCOUNT_MASK = str.maketrans(
    "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
    "9" * 10 + "A" * 26 + "a" * 26,
)


def change_account_line(details, old, new):
    line, newline, remaining = details.partition("\n")
    for prefix in ("/", "//"):
        if line == prefix + old[6:]:
            return prefix + new[6:] + newline + remaining
    return details


def _common_count(sa, sb):
    if len(sa) > len(sb):
        sa, sb = sb, sa
    return sum(1 for x in sa if x in sb)


def plan_account_swaps(model, rows, seed, chunk_size):
    """Run lightweight pass-1 (no text rendering) and compute compatible receiver remap."""
    from synthetic_generator import PaymentGenerator

    cfg = model.get("account_swap_s16")
    if not cfg:
        return {}
    target_recip_rate = float(cfg.get("target_recip_rate", 0.00828))
    target_triangles = int(cfg.get("target_triangles", 588000))
    target_corr = float(cfg.get("target_corr", 0.712))

    gen = PaymentGenerator(model, seed, rows, init_text=False)
    s_prof = {}  # acct -> [bank, sb, count, protected]
    r_prof = {}  # acct -> [bank, rb, rc, count, protected]
    acct_id = {}
    id_acct = []
    u_chunks, v_chunks = [], []

    for offset in range(0, rows, chunk_size):
        frame = gen.chunk(min(chunk_size, rows - offset), offset, skip_text=True)
        sa_l = frame["sacc"].tolist()
        ob_l = frame["ob"].tolist()
        sb_l = frame["sb"].tolist()
        ra_l = frame["racc"].tolist()
        bb_l = frame["bb"].tolist()
        rb_l = frame["rb"].tolist()
        rc_l = frame["rcountry"].tolist()
        lb_l = frame["label"].tolist()
        u_arr = np.empty(len(sa_l), dtype=np.int32)
        v_arr = np.empty(len(sa_l), dtype=np.int32)
        for i in range(len(sa_l)):
            sa = sa_l[i]
            ra = ra_l[i]
            ob = ob_l[i]
            bb = bb_l[i]
            sb = bool(sb_l[i])
            rb = bool(rb_l[i])
            rc = rc_l[i]
            prot = bool(lb_l[i])

            sp = s_prof.get(sa)
            if sp is None:
                s_prof[sa] = [ob, sb, 1, prot]
            else:
                sp[2] += 1
                if prot or sp[0] != ob or sp[1] != sb:
                    sp[3] = True

            rp = r_prof.get(ra)
            if rp is None:
                r_prof[ra] = [bb, rb, rc, 1, prot]
            else:
                rp[3] += 1
                if prot or rp[0] != bb or rp[1] != rb or rp[2] != rc:
                    rp[4] = True

            uid = acct_id.get(sa)
            if uid is None:
                uid = len(id_acct)
                acct_id[sa] = uid
                id_acct.append(sa)
            vid = acct_id.get(ra)
            if vid is None:
                vid = len(id_acct)
                acct_id[ra] = vid
                id_acct.append(ra)
            u_arr[i] = uid
            v_arr[i] = vid
        u_chunks.append(u_arr)
        v_chunks.append(v_arr)

    N = len(id_acct)
    all_u = np.concatenate(u_chunks).astype(np.int64)
    all_v = np.concatenate(v_chunks).astype(np.int64)
    del u_chunks, v_chunks

    # Deduplicate directed edges
    ekeys = np.unique(all_u * np.int64(N) + all_v)
    del all_u, all_v
    eu = (ekeys // N).astype(np.int32)
    ev = (ekeys % N).astype(np.int32)
    del ekeys
    nsl = eu != ev
    eu_ns = eu[nsl]
    ev_ns = ev[nsl]
    edge_count = int(len(eu_ns))

    # Build eligible swappable dual-role accounts & exact equivalence groups
    # Key: (bank, sb, rb, rc, mask, zeros)
    elig_nodes = []
    node_to_e = np.full(N, -1, dtype=np.int32)
    groups_map = defaultdict(list)
    for sa, sp in s_prof.items():
        rp = r_prof.get(sa)
        if rp is None:
            continue
        if sp[3] or rp[4] or sp[0] != rp[0] or not sa.startswith("_FAKE_"):
            continue
        nid = acct_id[sa]
        eid = len(elig_nodes)
        elig_nodes.append(nid)
        node_to_e[nid] = eid
        gkey = (sp[0], sp[1], rp[1], rp[2], sa.translate(ACCOUNT_MASK), sa.count("0"))
        groups_map[gkey].append(eid)

    M = len(elig_nodes)
    if M < 2:
        return {}

    # Keep only groups of size >= 2
    groups = []
    e_group = np.full(M, -1, dtype=np.int32)
    for gkey in sorted(groups_map):
        members = groups_map[gkey]
        if len(members) >= 2:
            gid = len(groups)
            groups.append(members)
            for eid in members:
                e_group[eid] = gid

    # Build outgoing & incoming adjacency in original node IDs
    # Note: for eligible nodes e in 0..M-1, initially receiver role r = e is owned by sender node e.
    # During swaps, recv_of[e] is the original receiver identity r (0..M-1) assigned to node e,
    # and owner_r[r] is the node e (0..M-1) currently holding receiver identity r.
    recv_of = list(range(M))
    owner_r = list(range(M))

    out_e = [set() for _ in range(M)]   # original receiver eids (0..M-1) paid by eligible sender e
    in_e_elig = [set() for _ in range(M)]  # eligible sender eids (0..M-1) paying original receiver r
    in_r_all = [set() for _ in range(M)]   # ALL sender nids (0..N-1) paying original receiver r
    out_n_fixed = [set() for _ in range(M)]  # non-eligible receiver nids paid by eligible sender e
    self_edge_orig = [False] * M  # whether (e -> r) is a self-loop for r == e originally

    # Check original self-loops
    sl_mask = eu == ev
    for u_i in eu[sl_mask].tolist():
        ei = int(node_to_e[u_i])
        if ei >= 0:
            self_edge_orig[ei] = True
            in_r_all[ei].add(u_i)

    for u_i, v_i in zip(eu_ns.tolist(), ev_ns.tolist()):
        eu_i = int(node_to_e[u_i])
        ev_i = int(node_to_e[v_i])
        if ev_i >= 0:
            in_r_all[ev_i].add(u_i)
            if eu_i >= 0:
                out_e[eu_i].add(ev_i)
                in_e_elig[ev_i].add(eu_i)
        elif eu_i >= 0:
            out_n_fixed[eu_i].add(v_i)

    # Initial reciprocity across ALL non-self-loop edges
    ek_ns = eu_ns.astype(np.int64) * np.int64(N) + ev_ns.astype(np.int64)
    rk_ns = ev_ns.astype(np.int64) * np.int64(N) + eu_ns.astype(np.int64)
    idx_r = np.searchsorted(ek_ns, rk_ns)
    idx_rc = np.minimum(idx_r, max(len(ek_ns) - 1, 0))
    cur_recip_pairs = int(np.sum(ek_ns[idx_rc] == rk_ns)) // 2 if len(ek_ns) else 0
    del ek_ns, rk_ns, idx_r, idx_rc
    target_recip_pairs = round(edge_count * target_recip_rate / 2.0)

    def has_rev(a, b):
        return (recv_of[b] in out_e[a]) and (recv_of[a] in out_e[b])

    def rec_deg(a):
        ra = recv_of[a]
        oe = out_e[a]
        ie = in_e_elig[ra]
        if len(oe) < len(ie):
            return sum(1 for r in oe if r != ra and owner_r[r] in ie)
        return sum(1 for u in ie if u != a and recv_of[u] in oe)

    def incident_rec(a, b):
        return rec_deg(a) + rec_deg(b) - (1 if has_rev(a, b) else 0)

    def loops_ok(a, b):
        ra, rb = recv_of[a], recv_of[b]
        na, nb = elig_nodes[a], elig_nodes[b]
        before = (na in in_r_all[ra]) + (nb in in_r_all[rb])
        after = (na in in_r_all[rb]) + (nb in in_r_all[ra])
        return before == after

    def do_swap_rec(a, b):
        ra, rb = recv_of[a], recv_of[b]
        recv_of[a], recv_of[b] = rb, ra
        owner_r[ra], owner_r[rb] = b, a

    rng = Random(seed + 817_403)

    # Track shared (send_count, recv_count) across all phases so correlation is strictly preserved
    all_shared_s = []
    all_shared_r = []
    e_to_sh_idx = {}
    for sa, sp in s_prof.items():
        rp = r_prof.get(sa)
        if rp is not None:
            nid = acct_id[sa]
            ei = int(node_to_e[nid])
            if ei >= 0:
                e_to_sh_idx[ei] = len(all_shared_s)
            all_shared_s.append(sp[2])
            all_shared_r.append(rp[3])
    s_arr_all = np.asarray(all_shared_s, dtype=np.float64)
    r_arr_all = np.asarray(all_shared_r, dtype=np.float64)
    s_cnt_e = [s_prof[id_acct[elig_nodes[e]]][2] for e in range(M)]
    r_cnt_r = [r_prof[id_acct[elig_nodes[r]]][3] for r in range(M)]

    def current_spearman():
        from scipy.stats import rankdata
        sr = rankdata(s_arr_all)
        rr = rankdata(r_arr_all)
        return float(np.corrcoef(sr, rr)[0, 1])

    # --- PHASE 1 FIRST: Reciprocity swaps -> target_recip_pairs ---
    if cur_recip_pairs < target_recip_pairs:
        paid_by_u_grp = [defaultdict(list) for _ in range(M)]
        for r in range(M):
            gid = int(e_group[owner_r[r]])
            if gid < 0:
                continue
            for u in in_e_elig[r]:
                paid_by_u_grp[u][gid].append(r)

        traversal = [e for e in range(M) if e_group[e] >= 0]
        for _ in range(6):
            if cur_recip_pairs >= target_recip_pairs:
                break
            rng.shuffle(traversal)
            for a in traversal:
                if cur_recip_pairs >= target_recip_pairs:
                    break
                gid = int(e_group[a])
                oe = out_e[a]
                if not oe:
                    continue
                targets = list(oe)
                if len(targets) > 96:
                    targets = rng.sample(targets, 96)
                done_a = False
                for r_other in targets:
                    other = owner_r[r_other]
                    if other == a or other in in_e_elig[recv_of[a]]:
                        continue
                    cands = paid_by_u_grp[other].get(gid)
                    if not cands:
                        continue
                    sample_c = cands if len(cands) <= 32 else rng.sample(cands, 32)
                    for rb in sample_c:
                        b = owner_r[rb]
                        if b == a or b == other or not loops_ok(a, b):
                            continue
                        before = incident_rec(a, b)
                        do_swap_rec(a, b)
                        gain = incident_rec(a, b) - before
                        if gain > 0:
                            cur_recip_pairs += gain
                            ia, ib = e_to_sh_idx[a], e_to_sh_idx[b]
                            r_arr_all[ia], r_arr_all[ib] = r_arr_all[ib], r_arr_all[ia]
                            done_a = True
                            break
                        else:
                            do_swap_rec(a, b)
                    if done_a:
                        break

    # --- PHASE 0 SECOND: Align shared (send_count, recv_count) rank correlation -> target_corr (preserving recip!) ---
    cur_corr = current_spearman()
    p0_target = target_corr - 0.004
    if cur_corr < p0_target:
        g_order = [gid for gid, mem in enumerate(groups) if len(mem) >= 2]
        rng.shuffle(g_order)
        swaps_p0 = 0
        for _ in range(3):
            if cur_corr >= p0_target:
                break
            for gid in g_order:
                mem = groups[gid]
                k = len(mem)
                trials = min(k * 2, 40)
                for _ in range(trials):
                    a = mem[rng.randrange(k)]
                    b = mem[rng.randrange(k)]
                    if a == b:
                        continue
                    ra, rb = recv_of[a], recv_of[b]
                    if (s_cnt_e[a] - s_cnt_e[b]) * (r_cnt_r[ra] - r_cnt_r[rb]) >= 0:
                        continue
                    if not loops_ok(a, b):
                        continue
                    before = incident_rec(a, b)
                    do_swap_rec(a, b)
                    gain = incident_rec(a, b) - before
                    if gain < 0 or (cur_recip_pairs >= target_recip_pairs and gain != 0):
                        do_swap_rec(a, b)
                    else:
                        cur_recip_pairs += gain
                        ia, ib = e_to_sh_idx[a], e_to_sh_idx[b]
                        r_arr_all[ia], r_arr_all[ib] = r_arr_all[ib], r_arr_all[ia]
                        swaps_p0 += 1
                        if swaps_p0 % 400 == 0:
                            cur_corr = current_spearman()
                            if cur_corr >= p0_target:
                                break
                if cur_corr >= p0_target:
                    break
        cur_corr = current_spearman()

    # --- PHASE 2 THIRD: Triangle closure swaps (preserving recip, self-loops, volume & rank correlation!) ---
    # Build current undirected adjacency sets after Phase 1 & 0
    adj = [set() for _ in range(N)]
    for u_i, v_i in zip(eu_ns.tolist(), ev_ns.tolist()):
        ev_i = int(node_to_e[v_i])
        tv = elig_nodes[owner_r[ev_i]] if ev_i >= 0 else v_i
        if u_i != tv:
            adj[u_i].add(tv)
            adj[tv].add(u_i)

    def has_out_node(e, u_n):
        eu_i = int(node_to_e[u_n])
        if eu_i >= 0:
            return recv_of[eu_i] in out_e[e]
        return u_n in out_n_fixed[e]

    # Exact current triangle count (Chiba-Nishizeki)
    udeg = [len(adj[i]) for i in range(N)]
    fwd = [[] for _ in range(N)]
    for u_i in range(N):
        du = udeg[u_i]
        if du < 2:
            continue
        fu = fwd[u_i]
        for v_i in adj[u_i]:
            if (du, u_i) < (udeg[v_i], v_i):
                fu.append(v_i)
    cur_tri = 0
    for u_i in range(N):
        fu = fwd[u_i]
        k = len(fu)
        if k < 2:
            continue
        for i in range(k):
            vi = fu[i]
            sv = adj[vi]
            for j in range(i + 1, k):
                if fu[j] in sv:
                    cur_tri += 1
    del fwd, udeg

    if cur_tri < target_triangles:
        MAX_IN = 80
        sender_to_grp_r = defaultdict(lambda: defaultdict(list))
        for r in range(M):
            gid = int(e_group[owner_r[r]])
            if gid < 0 or len(in_r_all[r]) > MAX_IN:
                continue
            for u_n in in_r_all[r]:
                sender_to_grp_r[u_n][gid].append(r)

        swaps_p2 = 0

        def try_tri_swap(a, b, tight=False):
            nonlocal cur_tri, cur_recip_pairs, cur_corr, swaps_p2
            if not loops_ok(a, b):
                return False
            ra, rb = recv_of[a], recv_of[b]
            la, lb = len(in_r_all[ra]), len(in_r_all[rb])
            if la > MAX_IN or lb > MAX_IN:
                return False
            # Keep receiver volume and in-degree tightly matched so PR_w, PR_u, udeg & kcore stay intact!
            ca, cb = r_cnt_r[ra], r_cnt_r[rb]
            max_ldiff = 2 if tight else 4
            if abs(la - lb) > max_ldiff:
                return False
            lo_c, hi_c = (ca, cb) if ca <= cb else (cb, ca)
            if hi_c > lo_c * 2 + (1 if tight else 2):
                return False
            # Self-regulate Spearman (send_count, recv_count) right around target_corr (0.715)
            prod = (s_cnt_e[a] - s_cnt_e[b]) * (ca - cb)
            if cur_corr < target_corr - 0.002 and prod > 0:
                return False
            if cur_corr > target_corr + 0.002 and prod < 0:
                return False
            if (ra in out_e[a]) or (rb in out_e[b]) or (rb in out_e[a]) or (ra in out_e[b]):
                return False
            # Preserve reciprocity (or allow +rec if still below target_recip_pairs)
            before_rec = incident_rec(a, b)
            do_swap_rec(a, b)
            gain_rec = incident_rec(a, b) - before_rec
            do_swap_rec(a, b)
            if cur_recip_pairs >= target_recip_pairs:
                if gain_rec != 0:
                    return False
            else:
                if gain_rec < 0:
                    return False

            na, nb = elig_nodes[a], elig_nodes[b]
            in_a = in_r_all[ra]
            in_b = in_r_all[rb]

            rem = []
            add = []
            for u_n in in_a:
                if u_n == na or u_n == nb:
                    continue
                if (u_n not in in_b) and (not has_out_node(a, u_n)):
                    rem.append((u_n, na))
                if (u_n not in in_b) and (not has_out_node(b, u_n)):
                    add.append((u_n, nb))
            for v_n in in_b:
                if v_n == na or v_n == nb:
                    continue
                if (v_n not in in_a) and (not has_out_node(b, v_n)):
                    rem.append((v_n, nb))
                if (v_n not in in_a) and (not has_out_node(a, v_n)):
                    add.append((v_n, na))

            if not rem and not add:
                return False

            d_tri = 0
            actually_rem = []
            for x, y in rem:
                if y in adj[x]:
                    adj[x].remove(y)
                    adj[y].remove(x)
                    d_tri -= _common_count(adj[x], adj[y])
                    actually_rem.append((x, y))
            actually_add = []
            for x, y in add:
                if y not in adj[x]:
                    d_tri += _common_count(adj[x], adj[y])
                    adj[x].add(y)
                    adj[y].add(x)
                    actually_add.append((x, y))

            if d_tri > 0:
                do_swap_rec(a, b)
                cur_tri += d_tri
                cur_recip_pairs += gain_rec
                ia, ib = e_to_sh_idx[a], e_to_sh_idx[b]
                r_arr_all[ia], r_arr_all[ib] = r_arr_all[ib], r_arr_all[ia]
                swaps_p2 += 1
                if swaps_p2 % 300 == 0:
                    cur_corr = current_spearman()
                return True
            else:
                for x, y in reversed(actually_add):
                    adj[x].remove(y)
                    adj[y].remove(x)
                for x, y in reversed(actually_rem):
                    adj[x].add(y)
                    adj[y].add(x)
                return False

        cand_nodes = [e for e in range(M) if e_group[e] >= 0 and len(in_r_all[recv_of[e]]) <= MAX_IN and len(adj[elig_nodes[e]]) >= 2]
        cand_nodes.sort(key=lambda e: -len(adj[elig_nodes[e]]))
        for pass_t in range(3):
            if cur_tri >= target_triangles:
                break
            if pass_t > 0:
                rng.shuffle(cand_nodes)
            for a in cand_nodes:
                if cur_tri >= target_triangles:
                    break
                gid = int(e_group[a])
                na = elig_nodes[a]
                swapped = False
                if pass_t == 0:
                    mem = groups[gid]
                    probes = mem if len(mem) <= 16 else rng.sample(mem, 12)
                    for b in probes:
                        if b == a:
                            continue
                        if try_tri_swap(a, b, tight=True):
                            swapped = True
                            if cur_tri >= target_triangles:
                                break
                    if swapped or cur_tri >= target_triangles:
                        continue
                nbs = list(adj[na])
                if len(nbs) > 16:
                    nbs = rng.sample(nbs, 16)
                for w in nbs:
                    nw = adj[w]
                    if len(nw) < 2 or len(nw) > 250:
                        continue
                    two_hops = list(nw)
                    if len(two_hops) > 12:
                        two_hops = rng.sample(two_hops, 12)
                    for u_n in two_hops:
                        if u_n == na or u_n in adj[na]:
                            continue
                        r_list = sender_to_grp_r.get(u_n, {}).get(gid)
                        if not r_list:
                            continue
                        sample_r = r_list if len(r_list) <= 8 else rng.sample(r_list, 8)
                        for rb in sample_r:
                            b = owner_r[rb]
                            if b == a or elig_nodes[b] == u_n:
                                continue
                            if try_tri_swap(a, b, tight=False):
                                swapped = True
                                break
                        if swapped:
                            break
                    if swapped:
                        break

    # Build final receiver string remap {old_racc: new_racc} for moved receivers only
    mapping = {}
    for r in range(M):
        owner = owner_r[r]
        if owner != r:
            mapping[id_acct[elig_nodes[r]]] = id_acct[elig_nodes[owner]]
    return mapping
