#!/usr/bin/env python3
"""Minimal kept-subset search per circuit.

Model: step t has controls u1[t],u2[t], value v[t]=u1&u2.
Kept subset S (order-respecting) is FEASIBLE iff:
  (a) for every kept t: u1[t], u2[t] in span(A, 1, {v[s]: s in S, s<t})
  (b) outputs in span(A, 1, {v[s]: s in S})
Greedy backward removal + passes; saves plan.
"""
import sys
import numpy as np

N = 1219


def rref_span_check(basis, tests):
    """basis: (m, N) bool array; tests: (k, N) bool.
    Returns bool (k,) -- True if test row in span(basis)."""
    B = basis.copy()
    T = tests.copy()
    r = 0
    rows = B.shape[0]
    for c in range(N):
        col = B[r:, c]
        p = np.nonzero(col)[0]
        if p.size == 0:
            continue
        p = p[0] + r
        if p != r:
            B[[r, p]] = B[[p, r]]
        # eliminate column c from all other basis rows and all tests
        sel_b = B[:, c].copy(); sel_b[r] = False
        B[sel_b] ^= B[r]
        sel_t = T[:, c].copy()
        T[sel_t] ^= B[r]
        r += 1
        if r == rows:
            break
    resid = T.sum(axis=1)
    return resid == 0


def optimize(k, out_json):
    d = np.load(f'/tmp/ld_k{k}.npz')
    u1, u2, v = d['u1'], d['u2'], d['v']
    meta = d['meta']
    n = v.shape[0]
    A = ((np.arange(N)[:, None] >> np.arange(11)[None, :]) & 1).astype(bool)
    ones = np.ones((N, 1), dtype=bool)
    FREE = np.vstack([A.T, ones.T])  # (12, N)

    aw = np.load('areeb_extract/dfthcsos/submission.npz', allow_pickle=True)['angle_words']
    aw = np.asarray(aw, np.int64)
    if k == 0:
        T = ((aw[:, 0:5][:, :, None] >> np.arange(7)[None, None, :]) & 1).reshape(N, 35).astype(bool).T
    else:
        T = (aw[:, 5*k:5*k+5] ^ aw[:, 5*k-5:5*k]).astype(np.int64)
        T = ((T[:, :, None] >> np.arange(7)[None, None, :]) & 1).reshape(N, 35).astype(bool).T

    # sanity: feasibility with all kept
    
    def out_ok(S):
        B = np.vstack([FREE, v[list(S)]]) if S else FREE
        return rref_span_check(B, T).all()

    def ctrl_ok(S, t_from=0):
        kept = sorted(S)
        for t in kept:
            prior = [s for s in kept if s < t]
            B = np.vstack([FREE, v[prior]]) if prior else FREE
            if not rref_span_check(B, np.vstack([u1[t], u2[t]])).all():
                return False, t
        return True, None

    S = set(range(n))
    ok, bad = ctrl_ok(S)
    assert ok, f'initial infeasible at {bad}'
    assert out_ok(S), 'outputs infeasible with all kept?!'

    changed = True
    rounds = 0
    while changed:
        changed = False
        rounds += 1
        for t in sorted(S, reverse=True):
            trial = S - {t}
            kept_after = sorted(trial)
            # check controls of kept steps after t (spans may shrink)
            badhit = None
            for s in kept_after:
                if s <= t:
                    continue
                prior = [r for r in kept_after if r < s]
                B = np.vstack([FREE, v[prior]]) if prior else FREE
                if not rref_span_check(B, np.vstack([u1[s], u2[s]])).all():
                    badhit = s
                    break
            if badhit is not None:
                continue
            if not out_ok(trial):
                continue
            S = trial
            changed = True
    n_keep = len(S)
    print(f'k={k}: {n} -> keep {n_keep} (rounds {rounds})', flush=True)
    import json
    with open(out_json, 'w') as f:
        json.dump({'k': k, 'n': n, 'keep': sorted(S)}, f)
    return n_keep


if __name__ == '__main__':
    ks = [int(x) for x in sys.argv[1:]] or list(range(15))
    tot = 0
    for k in ks:
        tot += optimize(k, f'/tmp/plan_k{k}.json')
    print('TOTAL kept:', tot, '(areeb 3220)')
