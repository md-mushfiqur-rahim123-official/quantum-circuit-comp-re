#!/usr/bin/env python3
"""Probe: how far is areeb's theta table from a global degree-2 poly in address bits?

theta[a,j] (1219x75 ints) ~ F[a,:] @ c[:,j], F = 243 deg<=2 literal-monomials of 11 address bits.
Float LSQ per column -> residual in lattice units (1 step = 1/64 of pi... word units).
Also: best low-support fits (greedy column subset) to gauge sparsity vs error trade.
"""
import sys, itertools, time
import numpy as np

d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
aw = np.asarray(d['angle_words'], np.int64)  # (1219, 75)
NV, NJ = aw.shape
NSEL = 11

addrs = np.arange(NV, dtype=np.int64)
S = ((addrs[:, None] >> np.arange(NSEL)[None, :]) & 1).astype(np.float64)

feats = [np.ones(NV)]
for i in range(NSEL):
    feats += [S[:, i], 1 - S[:, i]]
for i, j in itertools.combinations(range(NSEL), 2):
    a, b = S[:, i], S[:, j]
    feats += [a * b, a * (1 - b), (1 - a) * b, (1 - a) * (1 - b)]
F = np.stack(feats, 1)  # (1219, 243)
NF = F.shape[1]
print('features:', NF, 'samples:', NV, flush=True)

# float LSQ per column
Fp = np.linalg.pinv(F)
C = Fp @ aw.astype(np.float64)          # (243, 75)
R = F @ C - aw                           # residual (1219, 75)
res_word = np.abs(R)
print(f'LSQ residual: max={res_word.max():.3f} mean={res_word.mean():.3f} word-units (1 word = 1/64 pi)')
print(f'frac entries off by >0.5 word: {(res_word > 0.5).mean():.4f}')
print(f'frac entries off by >2 word: {(res_word > 2).mean():.4f}')

# support structure of LSQ solution
sup = (np.abs(C) > 0.5).sum(axis=0)
print('LSQ support per column: mean=%.1f max=%d min=%d' % (sup.mean(), sup.max(), sup.min()))

# per-rank view: residuals within each rank block
u2res = res_word[76:].reshape(9, 127, 75)
print('u1-region residual mean=%.3f | u2-region mean=%.3f' % (res_word[:76].mean(), res_word[76:].mean()))

# greedy sparse fit on one column (j=0): forward selection, 40 terms
t0 = time.time()
j = 0
y = aw[:, j].astype(np.float64)
sel = []
for step in range(60):
    best = None
    for m in range(NF):
        if m in sel:
            continue
        cand = sel + [m]
        cf, *_ = np.linalg.lstsq(F[:, cand], y, rcond=None)
        r = np.linalg.norm(F[:, cand] @ cf - y)
        if best is None or r < best[0]:
            best = (r, m)
    sel.append(best[1])
    if step % 10 == 9:
        print(f'col{j}: {step+1} terms -> residual L2={best[0]:.1f} ({time.time()-t0:.0f}s)', flush=True)
