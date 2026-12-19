#!/usr/bin/env python3
"""Quadratic-form loader synthesis for dfthcsos angle circuits.

Every delta f_k(a) is a GF(2) quadratic form in the 11 address bits (verified:
35/35 bits per circuit, 15/15 circuits). Circuit program:
  X const_q                     (constant 1)
  CCX sel_i sel_j s_ij          for each needed pair product
  CX sources -> word bits       (fanout, free)
  HMR each s_ij with Z-ancilla phase correction, X-off const
Cost: #needed pairs CCX per circuit (areeb: ~215).
"""
import sys, itertools, json
import numpy as np

N = 1219
NVARS = 11


def feature_matrix():
    A = ((np.arange(N)[:, None] >> np.arange(NVARS)[None, :]) & 1).astype(np.int64)
    cols = [np.ones(N, dtype=np.int64)]
    cols += [A[:, i].copy() for i in range(NVARS)]
    pairs = list(itertools.combinations(range(NVARS), 2))
    cols += [A[:, i] * A[:, j] for i, j in pairs]
    return np.stack(cols, 1) % 2, pairs


def rref(M):
    M = M.copy() % 2
    r = 0
    rows, ncols = M.shape
    piv = []
    for c in range(ncols):
        p = None
        for i in range(r, rows):
            if M[i, c]:
                p = i
                break
        if p is None:
            continue
        M[[r, p]] = M[[p, r]]
        for i in range(rows):
            if i != r and M[i, c]:
                M[i] ^= M[r]
        piv.append(c)
        r += 1
    return M, piv, r


def min_support_solve(F, t, Frref=None, pivF=None, r=None):
    """All solutions of F x = t (F: (N,67), t: (N,)); return min-support x."""
    M = np.hstack([F, t.reshape(-1, 1)]) % 2
    R, piv_aug, r = rref(M)
    pivF = [c for c in piv_aug if c < F.shape[1]]
    fcols = [c for c in range(F.shape[1]) if c not in set(pivF)]
    Et = R[:, -1].copy()
    if Et[r:].any():
        return None
    x0 = np.zeros(F.shape[1], dtype=np.int64)
    for i in range(r):
        x0[pivF[i]] = Et[i]
    nulls = []
    for fc in fcols:
        z = np.zeros(F.shape[1], dtype=np.int64)
        z[fc] = 1
        for i in range(r):
            if R[i, fc]:
                z[pivF[i]] = 1
        nulls.append(z)
    sols = [x0]
    for z in nulls:
        sols = sols + [s ^ z for s in sols]
    for s in sols:
        assert not ((F @ s % 2) ^ (t % 2)).any(), 'bad solution'
    best = min(sols, key=lambda x: int(x.sum()))
    return best


def synthesize_circuit(k, pairs, F):
    aw = np.load('areeb_extract/dfthcsos/submission.npz', allow_pickle=True)['angle_words']
    aw = np.asarray(aw, np.int64)
    if k == 0:
        TT = ((aw[:, 0:5][:, :, None] >> np.arange(7)[None, None, :]) & 1).reshape(N, 35).astype(np.int64)
    else:
        TT = (aw[:, 5*k:5*k+5] ^ aw[:, 5*k-5:5*k]).astype(np.int64)
        TT = ((TT[:, :, None] >> np.arange(7)[None, None, :]) & 1).reshape(N, 35).astype(np.int64)
    coefs = []
    for j in range(35):
        x = min_support_solve(F, TT[:, j])
        assert x is not None, f'k={k} bit={j} inconsistent'
        coefs.append(x)
    C = np.stack(coefs, 1)  # (67, 35)
    used_pairs = [m for m in range(67) if C[m].any()]
    n_pair = sum(1 for m in used_pairs if m >= 12)
    return C, used_pairs, n_pair


def emit_kmx(k, C, used_pairs, pairs, out_path):
    """Emit .kmx text for circuit k. Qubit map: sel=q0..q10, word_j=q11+7j.., pair scratches from q46, const=q_last-1, one=q_last."""
    npairs = sum(1 for m in used_pairs if m >= 12)
    q_const = 46 + npairs
    q_one = q_const + 1
    L = []
    # register decls (same as areeb's)
    L.append('APPEND_TO_REGISTER q%d r0' % 0)  # will fix below: kickmix needs proper decls
    return None  # placeholder - built inline in main


if __name__ == '__main__':
    F, pairs = feature_matrix()
    tot = 0
    summary = []
    for k in range(15):
        C, used_pairs, n_pair = synthesize_circuit(k, pairs, F)
        summary.append({'k': k, 'pairs': n_pair, 'linear_used': int(sum(1 for m in used_pairs if 1 <= m < 12)), 'const': int(C[0].any())})
        tot += n_pair
        np.savez_compressed(f'/tmp/poly2_k{k}.npz', C=C, used=np.array(used_pairs))
    print(json.dumps(summary, indent=0))
    print('TOTAL pair-CCX per pass:', tot, '(areeb 3220)')
