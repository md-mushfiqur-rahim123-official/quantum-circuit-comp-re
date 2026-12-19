#!/usr/bin/env python3
"""AND-closure greedy synthesizer for loader circuits.

Span B starts as the 12 free vectors (11 address bits + const-1), rows packed
as bool arrays over the 1219-point domain. Each step picks f,g in span(B)
(candidate pool: basis rows, outputs, pairwise sums) and adds v=f&g, greedily
minimizing rank([B;v;T]). Stops when T subset of span(B).
"""
import sys, time
import numpy as np

N = 1219


def rank_rows(M):
    """GF(2) rank of bool matrix (m, N)."""
    M = M.copy()
    r = 0
    m = M.shape[0]
    for c in range(N):
        if r == m:
            break
        col = M[r:, c]
        p = np.nonzero(col)[0]
        if p.size == 0:
            continue
        p += r
        if p[0] != r:
            M[[r, p[0]]] = M[[p[0], r]]
        sel = M[:, c].copy()
        sel[r] = False
        M[sel] ^= M[r]
        r += 1
    return r


def synth(T, max_steps=400, seed=0, verbose=True):
    A = ((np.arange(N)[:, None] >> np.arange(11)[None, :]) & 1).astype(bool)
    B = np.vstack([A.T, np.ones((1, N), dtype=bool)])  # 12 x N
    T = T.copy()
    r0 = rank_rows(np.vstack([B, T])) - rank_rows(B)
    if verbose:
        print(f'initial residual rank r={r0}', flush=True)
    rng = np.random.default_rng(seed)
    steps = 0
    while steps < max_steps:
        RB = rank_rows(B)
        RT = rank_rows(np.vstack([B, T]))
        if RT == RB:
            break
        # candidate pool
        basis = B  # B is kept in RREF-ish form? keep as-is
        pool = [B, T]
        P = np.vstack(pool)
        # pairwise sums of basis rows (extra candidates)
        nb = B.shape[0]
        sums = []
        idx = rng.permutation(nb)[:min(nb, 24)]
        for i in range(len(idx)):
            for j in range(i + 1, len(idx)):
                sums.append(B[idx[i]] ^ B[idx[j]])
        if sums:
            P = np.vstack([P, np.array(sums, dtype=bool)])
        best = None  # (score, v)
        t0 = time.time()
        for i in range(P.shape[0]):
            for j in range(i, P.shape[0]):
                v = P[i] & P[j]
                if not v.any():
                    continue
                r1 = rank_rows(np.vstack([B, v]))
                if r1 == RB:
                    continue  # already in span
                r2 = rank_rows(np.vstack([B, v, T]))
                score = (r2, r1)
                if best is None or score < best[0]:
                    best = (score, v)
        if best is None:
            if verbose:
                print('STUCK: no new product', flush=True)
            break
        B = np.vstack([B, best[1]])
        steps += 1
        if verbose and steps % 5 == 0:
            print(f'step {steps}: rank B={rank_rows(B)} rank BT={rank_rows(np.vstack([B,T]))} ({time.time()-t0:.1f}s/step)', flush=True)
    RB = rank_rows(B)
    RT = rank_rows(np.vstack([B, T]))
    print(f'DONE steps={steps} rankB={RB} rankBT={RT} residual={RT-RB}', flush=True)
    return B, steps


if __name__ == '__main__':
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    aw = np.load('areeb_extract/dfthcsos/submission.npz', allow_pickle=True)['angle_words']
    aw = np.asarray(aw, np.int64)
    if k == 0:
        TT = ((aw[:, 0:5][:, :, None] >> np.arange(7)[None, None, :]) & 1).reshape(N, 35).astype(bool)
    else:
        TT = (aw[:, 5*k:5*k+5] ^ aw[:, 5*k-5:5*k]).astype(np.int64)
        TT = ((TT[:, :, None] >> np.arange(7)[None, None, :]) & 1).reshape(N, 35).astype(bool)
    synth(TT.T, max_steps=400, seed=0)
