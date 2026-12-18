#!/usr/bin/env python3
"""Track B feasibility probe: min-support GF(2) fit of the C=44 delta tables.

Per circuit k (15): delta = words_k ^ words_{k-1} over 35 bits (5 regs x 7 bits).
Pool: 1 + literals(+/-) + quads(+/-) [+ selective cubics later].
Report per-circuit min-support (greedy prune) vs areeb's 244 CCX.
"""
import sys, itertools, time
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import numpy as np

NSEL = 11
NV = 1219
BROT, J, NCIRC = 7, 5, 15

ck = np.load('/workspace/quantum/theta_ckpt.npz')
words = np.asarray(ck['words'], np.int64)  # (1219,75)

addrs = np.arange(NV, dtype=np.int64)
S = ((addrs[:, None] >> np.arange(NSEL)[None, :]) & 1).astype(np.uint8)

# feature pool: const, literals +/-, quads +/-
feats = [np.ones(NV, np.uint8)]
for i in range(NSEL):
    feats.append(S[:, i])
    feats.append(1 - S[:, i])
QU = list(itertools.combinations(range(NSEL), 2))
for i, j in QU:
    a, b = S[:, i], S[:, j]
    feats += [a & b, a & (1 - b), (1 - a) & b, (1 - a) & (1 - b)]
F = np.stack(feats, 1)  # (1219, 1+22+220=243)
NF = F.shape[1]
print('pool size', NF, flush=True)


def gf2_fit(y, pool):
    """Least-squares-ish GF(2): RREF solve; return support or None if inconsistent."""
    A = np.concatenate([pool, y[:, None]], 1).astype(np.uint8)
    m, nc = A.shape
    row, piv = 0, []
    for col in range(nc - 1):
        selr = next((r for r in range(row, m) if A[r, col]), None)
        if selr is None:
            continue
        A[[row, selr]] = A[[selr, row]]
        rr = A[row]
        for r in range(m):
            if r != row and A[r, col]:
                A[r] ^= rr
        piv.append(col)
        row += 1
    if np.any(A[row:, -1]):
        return None
    x = np.zeros(nc - 1, np.uint8)
    for ri, col in enumerate(piv):
        x[col] = A[ri, -1]
    return x


def prune(x, y, pool, passes=2):
    """Greedy support prune: drop features, re-solve on remaining pool."""
    sup = set(np.nonzero(x)[0].tolist())
    for _ in range(passes):
        dropped = False
        for f in sorted(sup):
            keep = np.zeros(NF, bool)
            keep[list(sup - {f})] = True
            xx = gf2_fit(y, pool[:, keep])
            if xx is not None:
                sup = sup - {f}
                dropped = True
        if not dropped:
            break
    return sup


t0 = time.time()
prev = np.zeros((NV, J * BROT), np.uint8)
tot = 0
for k in range(NCIRC):
    w_k = np.zeros((NV, J * BROT), np.uint8)
    for j in range(J):
        col = words[:, k * J + j]
        for t in range(BROT):
            w_k[:, j * BROT + t] = ((col >> t) & 1).astype(np.uint8)
    delta = w_k ^ prev
    prev = w_k
    sup_sz = []
    incons = 0
    for c in range(J * BROT):
        x = gf2_fit(delta[:, c], F)
        if x is None:
            incons += 1
            sup_sz.append(np.inf)
            continue
        sup = prune(x, delta[:, c], F)
        sup_sz.append(len(sup))
    ok = [s for s in sup_sz if np.isfinite(s)]
    tot += int(np.sum(ok))
    print(f'k={k:2d} support sum={int(np.sum(ok)):4d} max={max(ok) if ok else 0:3d} '
          f'inconsistent_bits={incons} ({time.time()-t0:.0f}s)', flush=True)
print(f'TOTAL CCX estimate: {tot} vs areeb 3220 (k0=244)')
