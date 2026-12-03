"""Zero-distortion within-(bb, rb, rc) account-graph optimizer for s21.

Runs a lightweight Pass-1 (skip_text=True) to inspect the exact 1,000,000-row
transaction graph, then computes row-level receiver (rid, is_core_rid) overrides
applied before account & text rendering in Pass-2:
  - Phase 0 : Dual-role receiver identity alignment (shared Spearman corr -> 0.715)
              strictly within (bank, sb, rb, rc, account_mask, zero_count).
  - Phase C : Directed reciprocity closure (recip -> 0.829%) via degree-preserving
              w==1 double-edge swaps strictly within identical (bb, rb, rc).
  - Phase A : Assortative WCC & 2-node/3-node component rewiring (WCC, giant share,
              iso_pairs, 3-node WCC, corr(log_out, log_in)) via w==1 (bb, rb, rc) swaps.
  - Phase B2: Low-degree (deg 2..3) excess clustering trim (avg_clust -> ~0.00533)
              via w==1 (bb, rb, rc) swaps.
  - Phase B1: Hub-to-hub (deg >= 20) triangle closure (triangles -> ~589,000,
              transitivity -> ~0.0083) via w==1 (bb, rb, rc) swaps.

Every double-edge swap preserves node count N, shared count, unique edge count E,
edge-weight multiset, every node's exact in-degree and out-degree, all bank routes,
all 70 marginal/graph-shape distributions, all 552 Theil's U pairs, and 100%
account/details/IBAN-mod97 consistency.
"""
from collections import defaultdict
from random import Random

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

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


def _triangle_stats(adj, N):
    """Exact total triangles and average clustering via Chiba-Nishizeki."""
    fwd = [[] for _ in range(N)]
    for x in range(N):
        dx = len(adj[x])
        if dx < 2:
            continue
        fx = fwd[x]
        for y in adj[x]:
            if (dx, x) < (len(adj[y]), y):
                fx.append(y)
    tri_node = np.zeros(N, dtype=np.int64)
    tot_tri = 0
    for x in range(N):
        fx = fwd[x]
        k = len(fx)
        if k < 2:
            continue
        for i in range(k):
            vi = fx[i]
            svi = adj[vi]
            for j in range(i + 1, k):
                vj = fx[j]
                if vj in svi:
                    tot_tri += 1
                    tri_node[x] += 1
                    tri_node[vi] += 1
                    tri_node[vj] += 1
    deg = np.fromiter((len(nb) for nb in adj), dtype=np.float64, count=N)
    denom = deg * (deg - 1.0)
    avg_c = float(np.where(deg >= 2.0, (2.0 * tri_node) / np.maximum(denom, 1.0), 0.0).mean())
    return tot_tri, avg_c


def _triangle_count_only(adj, N):
    """Fast exact triangle count via Chiba-Nishizeki."""
    fwd = [[] for _ in range(N)]
    for x in range(N):
        dx = len(adj[x])
        if dx < 2:
            continue
        fx = fwd[x]
        for y in adj[x]:
            if (dx, x) < (len(adj[y]), y):
                fx.append(y)
    tot_tri = 0
    for x in range(N):
        fx = fwd[x]
        k = len(fx)
        if k < 2:
            continue
        for i in range(k):
            vi = fx[i]
            svi = adj[vi]
            for j in range(i + 1, k):
                if fx[j] in svi:
                    tot_tri += 1
    return tot_tri


def plan_account_swaps(model, rows, seed, chunk_size):
    """Run lightweight Pass-1 (skip_text=True) and return (ov_rows, ov_rids, ov_core)."""
    from synthetic_generator import PaymentGenerator

    cfg = model.get("account_swap_s16")
    if not cfg:
        return None
    target_recip_rate = float(cfg.get("target_recip_rate", 0.00829))
    target_triangles = int(cfg.get("target_triangles", 589000))
    target_corr = float(cfg.get("target_corr", 0.715))
    target_n2 = int(cfg.get("target_n2", 19668))
    target_n3 = int(cfg.get("target_n3", 1868))
    target_avg_c_pre = float(cfg.get("target_avg_c_pre", 0.00505))
    min_hub_deg = int(cfg.get("min_hub_deg", 20))

    gen = PaymentGenerator(model, seed, rows, init_text=False)
    s_prof = {}  # acct -> [bank, sb, count, protected]
    r_prof = {}  # acct -> [bank, rb, rc, count, protected, rid_u64, is_core]
    acct_id = {}
    id_acct = []
    bkey_id = {}

    u_all = np.empty(rows, dtype=np.int32)
    v_all = np.empty(rows, dtype=np.int32)
    rid_all = np.empty(rows, dtype=np.uint64)
    core_all = np.empty(rows, dtype=bool)
    b_all = np.empty(rows, dtype=np.int32)
    ord_all = np.empty(rows, dtype=bool)

    for offset in range(0, rows, chunk_size):
        sz = min(chunk_size, rows - offset)
        frame = gen.chunk(sz, offset, skip_text=True)
        sa_l = frame["sacc"].tolist()
        ob_l = frame["ob"].tolist()
        sb_l = frame["sb"].tolist()
        ra_l = frame["racc"].tolist()
        bb_l = frame["bb"].tolist()
        rb_l = frame["rb"].tolist()
        rc_l = frame["rcountry"].tolist()
        lb_l = frame["label"].tolist()
        rid_c = frame["rid_u64"].to_numpy(dtype=np.uint64)
        core_c = frame["is_core_r"].to_numpy(dtype=bool)
        rid_all[offset : offset + sz] = rid_c
        core_all[offset : offset + sz] = core_c
        rid_l = rid_c.tolist()
        core_l = core_c.tolist()

        for i in range(sz):
            gi = offset + i
            sa = sa_l[i]
            ra = ra_l[i]
            ob = ob_l[i]
            bb = bb_l[i]
            sb = bool(sb_l[i])
            rb = bool(rb_l[i])
            rc = rc_l[i]
            prot = bool(lb_l[i])
            ord_all[gi] = not prot

            bk = (bb, rb, rc)
            bi = bkey_id.get(bk)
            if bi is None:
                bi = len(bkey_id)
                bkey_id[bk] = bi
            b_all[gi] = bi

            sp = s_prof.get(sa)
            if sp is None:
                s_prof[sa] = [ob, sb, 1, prot]
            else:
                sp[2] += 1
                if prot or sp[0] != ob or sp[1] != sb:
                    sp[3] = True

            rp = r_prof.get(ra)
            if rp is None:
                r_prof[ra] = [bb, rb, rc, 1, prot, rid_l[i], core_l[i]]
            else:
                rp[3] += 1
                if prot or rp[0] != bb or rp[1] != rb or rp[2] != rc or rp[5] != rid_l[i] or rp[6] != core_l[i]:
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
            u_all[gi] = uid
            v_all[gi] = vid

    N = len(id_acct)
    v_mut = v_all.copy()
    rid_mut = rid_all.copy()
    core_mut = core_all.copy()
    rng = Random(seed + 817_403)

    # ==========================================================================
    # PHASE 0: Dual-role receiver identity swap for shared Spearman corr -> 0.715
    # ==========================================================================
    elig_nodes = []
    node_to_e = np.full(N, -1, dtype=np.int32)
    groups_map = defaultdict(list)
    dual_rid = []
    dual_core = []
    for sa, sp in s_prof.items():
        rp = r_prof.get(sa)
        if rp is None:
            continue
        if sp[3] or rp[4] or sp[0] != rp[0] or not sa.startswith("_FAKE_"):
            continue
        nid = acct_id[sa]
        eid = len(elig_nodes)
        elig_nodes.append(nid)
        dual_rid.append(rp[5])
        dual_core.append(rp[6])
        node_to_e[nid] = eid
        gkey = (sp[0], sp[1], rp[1], rp[2], sa.translate(ACCOUNT_MASK))
        groups_map[gkey].append(eid)

    M = len(elig_nodes)
    if M >= 2:
        groups = [members for _, members in sorted(groups_map.items()) if len(members) >= 2]
        # Track incoming senders of each eligible receiver for self-loop check
        in_r_set = [set() for _ in range(M)]
        for ui, vi in zip(u_all.tolist(), v_mut.tolist()):
            ei = int(node_to_e[vi])
            if ei >= 0:
                in_r_set[ei].add(ui)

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
        recv_of = list(range(M))
        owner_r = list(range(M))

        def current_spearman():
            from scipy.stats import rankdata
            return float(np.corrcoef(rankdata(s_arr_all), rankdata(r_arr_all))[0, 1])

        def loops_ok(a, b):
            ra_i, rb_i = recv_of[a], recv_of[b]
            na, nb = elig_nodes[a], elig_nodes[b]
            before = (na in in_r_set[ra_i]) + (nb in in_r_set[rb_i])
            after = (na in in_r_set[rb_i]) + (nb in in_r_set[ra_i])
            return before == after

        cur_corr = current_spearman()
        if cur_corr < target_corr:
            rng.shuffle(groups)
            swaps_p0 = 0
            for _ in range(4):
                if cur_corr >= target_corr:
                    break
                for mem in groups:
                    k = len(mem)
                    trials = min(k * 3, 64)
                    for _ in range(trials):
                        a = mem[rng.randrange(k)]
                        b = mem[rng.randrange(k)]
                        if a == b:
                            continue
                        ra_i, rb_i = recv_of[a], recv_of[b]
                        if (s_cnt_e[a] - s_cnt_e[b]) * (r_cnt_r[ra_i] - r_cnt_r[rb_i]) >= 0:
                            continue
                        if not loops_ok(a, b):
                            continue
                        recv_of[a], recv_of[b] = rb_i, ra_i
                        owner_r[ra_i], owner_r[rb_i] = b, a
                        ia, ib = e_to_sh_idx[a], e_to_sh_idx[b]
                        r_arr_all[ia], r_arr_all[ib] = r_arr_all[ib], r_arr_all[ia]
                        swaps_p0 += 1
                        if swaps_p0 % 250 == 0:
                            cur_corr = current_spearman()
                            if cur_corr >= target_corr:
                                break
                    if cur_corr >= target_corr:
                        break
            # Apply moved dual-role receiver identities straight to v_mut, rid_mut, core_mut!
            remap_node = {}
            for r_i in range(M):
                ow = owner_r[r_i]
                if ow != r_i:
                    remap_node[elig_nodes[r_i]] = (elig_nodes[ow], dual_rid[ow], dual_core[ow])
            if remap_node:
                for gi in range(rows):
                    hit = remap_node.get(int(v_mut[gi]))
                    if hit is not None:
                        v_mut[gi] = hit[0]
                        rid_mut[gi] = hit[1]
                        core_mut[gi] = hit[2]

    del s_prof, r_prof, acct_id, id_acct

    # ==========================================================================
    # Build exact post-Phase-0 graph structures for zero-distortion w==1 swaps
    # ==========================================================================
    ek_all = u_all.astype(np.int64) * np.int64(N) + v_mut.astype(np.int64)
    uniq_e, inv_e, cnt_e = np.unique(ek_all, return_inverse=True, return_counts=True)
    eu = (uniq_e // N).astype(np.int32)
    ev = (uniq_e % N).astype(np.int32)
    nsl = eu != ev
    eu_ns = eu[nsl]
    ev_ns = ev[nsl]
    edge_count = int(len(eu_ns))

    out_d = np.bincount(eu_ns, minlength=N)
    in_d = np.bincount(ev_ns, minlength=N)

    # Current reciprocity
    ek_ns = uniq_e[nsl]
    rk_ns = ev_ns.astype(np.int64) * np.int64(N) + eu_ns.astype(np.int64)
    idx_r = np.minimum(np.searchsorted(ek_ns, rk_ns), max(len(ek_ns) - 1, 0))
    cur_recip = int(np.sum(ek_ns[idx_r] == rk_ns)) // 2 if len(ek_ns) else 0
    del ek_ns, rk_ns, idx_r

    # Undirected adjacency & current WCC n2 / n3
    a1 = np.minimum(eu_ns, ev_ns)
    a2 = np.maximum(eu_ns, ev_ns)
    uk = np.unique(a1.astype(np.int64) * np.int64(N) + a2.astype(np.int64))
    ua = (uk // N).astype(np.int32)
    ub = (uk % N).astype(np.int32)
    del a1, a2, uk

    mat = csr_matrix(
        (np.ones(len(ua) * 2, dtype=np.int8), (np.concatenate([ua, ub]), np.concatenate([ub, ua]))),
        shape=(N, N),
    )
    _, cc_labels = connected_components(mat, directed=False)
    del mat
    cc_sizes = np.bincount(cc_labels)
    cur_n2 = int(np.sum(cc_sizes == 2))
    cur_n3 = int(np.sum(cc_sizes == 3))
    del cc_labels, cc_sizes

    dir_out = [set() for _ in range(N)]
    for x, y in zip(eu_ns.tolist(), ev_ns.tolist()):
        dir_out[x].add(y)
    adj = [set() for _ in range(N)]
    for x, y in zip(ua.tolist(), ub.tolist()):
        adj[x].add(y)
        adj[y].add(x)
    del eu, ev, eu_ns, ev_ns, ua, ub

    is_w1 = (cnt_e[inv_e] == 1) & (u_all != v_mut) & ord_all
    w1_rows = np.flatnonzero(is_w1)
    del ek_all, uniq_e, inv_e, cnt_e, is_w1

    used_row = set()

    def do_edge_swap(r1, r2, u1, v1, u2, v2, update_adj_u2v1=True):
        dir_out[u1].remove(v1)
        dir_out[u1].add(v2)
        dir_out[u2].remove(v2)
        dir_out[u2].add(v1)
        adj[u1].remove(v1)
        adj[v1].remove(u1)
        adj[u2].remove(v2)
        adj[v2].remove(u2)
        adj[u1].add(v2)
        adj[v2].add(u1)
        if update_adj_u2v1:
            adj[u2].add(v1)
            adj[v1].add(u2)
        v_mut[r1], v_mut[r2] = v2, v1
        rid_mut[r1], rid_mut[r2] = rid_mut[r2], rid_mut[r1]
        core_mut[r1], core_mut[r2] = core_mut[r2], core_mut[r1]

    # ==========================================================================
    # PHASE C: Directed reciprocity closure (w==1 swaps within (bb, rb, rc))
    # ==========================================================================
    target_recip = round(edge_count * target_recip_rate / 2.0)
    if cur_recip < target_recip:
        w1_by_b_u = defaultdict(lambda: defaultdict(list))
        w1_by_b = defaultdict(list)
        for r_i in w1_rows.tolist():
            u = int(u_all[r_i])
            v = int(v_mut[r_i])
            if u in dir_out[v]:
                continue
            b = int(b_all[r_i])
            w1_by_b_u[b][u].append(r_i)
            w1_by_b[b].append(r_i)
        b_keys_c = list(w1_by_b.keys())
        rng.shuffle(b_keys_c)
        for b in b_keys_c:
            if cur_recip >= target_recip:
                break
            rs = w1_by_b[b]
            if len(rs) < 2:
                continue
            bu = w1_by_b_u[b]
            for r1 in rs:
                if cur_recip >= target_recip:
                    break
                if r1 in used_row:
                    continue
                u1 = int(u_all[r1])
                v1 = int(v_mut[r1])
                if u1 in dir_out[v1]:
                    continue
                for u2 in dir_out[v1]:
                    if u2 == u1 or (v1 in dir_out[u2]):
                        continue
                    cands = bu.get(u2)
                    if not cands:
                        continue
                    for r2 in cands:
                        if r2 in used_row or r2 == r1:
                            continue
                        v2 = int(v_mut[r2])
                        if v2 == v1 or v2 == u1 or (v2 in dir_out[u1]) or (u2 in dir_out[v2]):
                            continue
                        # (u2, v1) already undirected neighbor since v1->u2!
                        do_edge_swap(r1, r2, u1, v1, u2, v2, update_adj_u2v1=False)
                        used_row.add(r1)
                        used_row.add(r2)
                        cur_recip += 1 + (1 if u1 in dir_out[v2] else 0)
                        break
                    if r1 in used_row:
                        break
        del w1_by_b_u, w1_by_b

    # ==========================================================================
    # PHASE A: Assortative WCC & 2-node/3-node component rewiring
    # ==========================================================================
    need_n2 = max(0, target_n2 - cur_n2)
    need_n3 = max(0, target_n3 - cur_n3)
    if need_n2 > 0 or need_n3 > 0:
        leaf_s_by_b = defaultdict(list)
        leaf_r_by_b = defaultdict(list)
        deg2_s_by_b = defaultdict(list)
        for r_i in w1_rows.tolist():
            if r_i in used_row:
                continue
            u = int(u_all[r_i])
            v = int(v_mut[r_i])
            b = int(b_all[r_i])
            du = len(adj[u])
            dv = len(adj[v])
            if du == 1 and dv >= 4 and out_d[u] == 1 and in_d[u] == 0:
                leaf_s_by_b[b].append(r_i)
            elif dv == 1 and du >= 4 and in_d[v] == 1 and out_d[v] == 0:
                leaf_r_by_b[b].append(r_i)
            elif du == 2 and dv >= 4:
                for w in adj[u]:
                    if w != v and len(adj[w]) == 1:
                        deg2_s_by_b[b].append(r_i)
                        break

        iso_swaps = 0
        common_b = sorted(set(leaf_s_by_b) & set(leaf_r_by_b))
        rng.shuffle(common_b)
        for _ in range(3):
            if iso_swaps >= need_n2:
                break
            for b in common_b:
                if iso_swaps >= need_n2:
                    break
                ls = leaf_s_by_b[b]
                lr = leaf_r_by_b[b]
                rng.shuffle(ls)
                rng.shuffle(lr)
                j = 0
                for r1 in ls:
                    if iso_swaps >= need_n2 or j >= len(lr):
                        break
                    if r1 in used_row:
                        continue
                    u1 = int(u_all[r1])
                    v1 = int(v_mut[r1])
                    while j < len(lr):
                        r2 = lr[j]
                        j += 1
                        if r2 in used_row:
                            continue
                        u2 = int(u_all[r2])
                        v2 = int(v_mut[r2])
                        if u2 == v1 or (v1 in dir_out[u2]) or (u2 in dir_out[v1]):
                            continue
                        do_edge_swap(r1, r2, u1, v1, u2, v2, update_adj_u2v1=True)
                        used_row.add(r1)
                        used_row.add(r2)
                        iso_swaps += 1
                        break

        tri3_swaps = 0
        common_b3 = sorted(set(deg2_s_by_b) & set(leaf_r_by_b))
        rng.shuffle(common_b3)
        for b in common_b3:
            if tri3_swaps >= need_n3:
                break
            ds = [r for r in deg2_s_by_b[b] if r not in used_row]
            lr = [r for r in leaf_r_by_b[b] if r not in used_row]
            if not ds or not lr:
                continue
            rng.shuffle(ds)
            rng.shuffle(lr)
            j = 0
            for r1 in ds:
                if tri3_swaps >= need_n3 or j >= len(lr):
                    break
                u1 = int(u_all[r1])
                v1 = int(v_mut[r1])
                while j < len(lr):
                    r2 = lr[j]
                    j += 1
                    u2 = int(u_all[r2])
                    v2 = int(v_mut[r2])
                    if u2 == v1 or (v1 in dir_out[u2]) or (u2 in dir_out[v1]):
                        continue
                    do_edge_swap(r1, r2, u1, v1, u2, v2, update_adj_u2v1=True)
                    used_row.add(r1)
                    used_row.add(r2)
                    tri3_swaps += 1
                    break
        del leaf_s_by_b, leaf_r_by_b, deg2_s_by_b

    # ==========================================================================
    # PHASE B2: Trim excess deg=2..3 clustering so avg_clust lands on Swift 0.00533
    # ==========================================================================
    cur_tri, cur_avg_c = _triangle_stats(adj, N)
    if cur_avg_c > target_avg_c_pre:
        donor_by_b = defaultdict(list)
        low_tri_edges = []
        for r_i in w1_rows.tolist():
            if r_i in used_row:
                continue
            u = int(u_all[r_i])
            v = int(v_mut[r_i])
            if u in dir_out[v]:
                continue
            du = len(adj[u])
            dv = len(adj[v])
            b = int(b_all[r_i])
            if du >= 8 and dv >= 8:
                donor_by_b[b].append(r_i)
            elif (2 <= du <= 3) or (2 <= dv <= 3):
                if _common_count(adj[u], adj[v]) > 0:
                    low_tri_edges.append(r_i)
        rng.shuffle(low_tri_edges)
        need_drop = (cur_avg_c - target_avg_c_pre) * N
        dropped_c = 0.0
        for r1 in low_tri_edges:
            if dropped_c >= need_drop:
                break
            if r1 in used_row:
                continue
            u1 = int(u_all[r1])
            v1 = int(v_mut[r1])
            b = int(b_all[r1])
            c_old = _common_count(adj[u1], adj[v1])
            if c_old == 0:
                continue
            donors = donor_by_b.get(b)
            if not donors:
                continue
            for _ in range(min(8, len(donors))):
                r2 = donors[rng.randrange(len(donors))]
                if r2 in used_row:
                    continue
                u2 = int(u_all[r2])
                v2 = int(v_mut[r2])
                if u2 == u1 or u2 == v1 or v2 == u1 or v2 == v1:
                    continue
                if (v2 in dir_out[u1]) or (u1 in dir_out[v2]) or (v1 in dir_out[u2]) or (u2 in dir_out[v1]):
                    continue
                if _common_count(adj[u1], adj[v2]) > 0:
                    continue
                du1 = len(adj[u1])
                dv1 = len(adj[v1])
                est_dc = (
                    (2.0 * c_old / (du1 * (du1 - 1)) if 2 <= du1 <= 4 else 0.0)
                    + (2.0 * c_old / (dv1 * (dv1 - 1)) if 2 <= dv1 <= 4 else 0.0)
                )
                if est_dc <= 0.0:
                    continue
                do_edge_swap(r1, r2, u1, v1, u2, v2, update_adj_u2v1=True)
                used_row.add(r1)
                used_row.add(r2)
                dropped_c += est_dc
                break
        del donor_by_b, low_tri_edges
        cur_tri = _triangle_count_only(adj, N)

    # ==========================================================================
    # PHASE B1: Hub-to-hub (deg >= min_hub_deg) triangle closure -> 589,000
    # ==========================================================================
    if cur_tri < target_triangles:
        hub_edges_by_b = defaultdict(list)
        sender_hub_by_b = defaultdict(lambda: defaultdict(list))
        for r_i in w1_rows.tolist():
            if r_i in used_row:
                continue
            u = int(u_all[r_i])
            v = int(v_mut[r_i])
            if len(adj[u]) >= min_hub_deg and len(adj[v]) >= min_hub_deg and (u not in dir_out[v]):
                b = int(b_all[r_i])
                hub_edges_by_b[b].append(r_i)
                sender_hub_by_b[u][b].append(r_i)

        cand_rows = [r for _, rs in hub_edges_by_b.items() if len(rs) >= 2 for r in rs]
        rng.shuffle(cand_rows)
        for pass_idx in range(4):
            if cur_tri >= target_triangles:
                break
            if pass_idx > 0:
                rng.shuffle(cand_rows)
            for r1 in cand_rows:
                if cur_tri >= target_triangles:
                    break
                u1 = int(u_all[r1])
                v1 = int(v_mut[r1])
                b = int(b_all[r1])
                if u1 in dir_out[v1]:
                    continue
                nbs_v1 = list(adj[v1])
                if len(nbs_v1) > 20:
                    nbs_v1 = rng.sample(nbs_v1, 20)
                best_r2 = -1
                best_gain = 0
                checked = 0
                for w in nbs_v1:
                    if w == u1:
                        continue
                    nw = adj[w]
                    if len(nw) > 140:
                        continue
                    two = list(nw)
                    if len(two) > 16:
                        two = rng.sample(two, 16)
                    for u2 in two:
                        if u2 == u1 or u2 == v1 or (v1 in dir_out[u2]) or (u2 in dir_out[v1]):
                            continue
                        r2_list = sender_hub_by_b.get(u2, {}).get(b)
                        if not r2_list:
                            continue
                        for r2 in r2_list[:4]:
                            v2 = int(v_mut[r2])
                            if (
                                v2 == v1
                                or v2 == u1
                                or (v2 in dir_out[u1])
                                or (u1 in dir_out[v2])
                                or (u2 in dir_out[v2])
                            ):
                                continue
                            checked += 1
                            adj[u1].remove(v1)
                            adj[v1].remove(u1)
                            adj[u2].remove(v2)
                            adj[v2].remove(u2)
                            rem_t = _common_count(adj[u1], adj[v1]) + _common_count(adj[u2], adj[v2])
                            adj[u1].add(v2)
                            adj[v2].add(u1)
                            add_t = _common_count(adj[u1], adj[v2])
                            adj[u2].add(v1)
                            adj[v1].add(u2)
                            add_t += _common_count(adj[u2], adj[v1])
                            adj[u2].remove(v1)
                            adj[v1].remove(u2)
                            adj[u1].remove(v2)
                            adj[v2].remove(u1)
                            adj[u2].add(v2)
                            adj[v2].add(u2)
                            adj[u1].add(v1)
                            adj[v1].add(u1)
                            gain = add_t - rem_t
                            if gain > best_gain:
                                best_gain = gain
                                best_r2 = r2
                        if best_gain >= 4 or checked >= 12:
                            break
                    if best_gain >= 4 or checked >= 12:
                        break
                if best_r2 >= 0 and best_gain > 0:
                    r2 = best_r2
                    u2 = int(u_all[r2])
                    v2 = int(v_mut[r2])
                    do_edge_swap(r1, r2, u1, v1, u2, v2, update_adj_u2v1=True)
                    cur_tri += best_gain

    changed = np.flatnonzero((rid_mut != rid_all) | (core_mut != core_all)).astype(np.int32)
    if len(changed) == 0:
        return None
    return (changed, rid_mut[changed].copy(), core_mut[changed].copy())
