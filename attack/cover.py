"""Greedy XOR set-cover: minimal monomial subset covering a word table.

Packed-bit greedy: gain of XORing monomial m into all 35 rows =
2*sum_r wt(R_r & m) - 35*wt(m).  Usage: ./.venv/bin/python cover.py
"""
import numpy as np, itertools, sys, time

NV = 1219
W = 20  # uint64 words for 1219 bits

def pack(V):
    """(rows, NV) uint8 -> (rows, W) uint64 little-endian bits."""
    Vp = np.zeros((V.shape[0], W), np.uint64)
    for i in range(NV):
        if (i & 63) == 0 and i:
            pass
        Vp[:, i >> 6] |= V[:, i].astype(np.uint64) << (i & 63)
    return Vp

POPCNT = np.array([bin(i).count('1') for i in range(1 << 16)], np.int64)

def wt(A):
    lo = (A & np.uint64(0xFFFF)).astype(np.int64)
    mid = ((A >> np.uint64(16)) & np.uint64(0xFFFF)).astype(np.int64)
    m2 = ((A >> np.uint64(32)) & np.uint64(0xFFFF)).astype(np.int64)
    hi = ((A >> np.uint64(48)) & np.uint64(0xFFFF)).astype(np.int64)
    return POPCNT[lo] + POPCNT[mid] + POPCNT[m2] + POPCNT[hi]

M = np.load('/tmp/k0_monos.npy').astype(np.uint8)
d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
aw = d['angle_words'][:, :5].astype(np.uint8)
T = np.concatenate([((aw >> t) & 1) for t in range(7)], axis=1).T.astype(np.uint8)
NSEL = 11
addrs = np.arange(NV, dtype=np.int64)
s = ((addrs[:, None] >> np.arange(NSEL)[None, :]) & 1).astype(np.uint8)
pool = [M] + [s[:, i][None, :] for i in range(NSEL)] \
     + [(s[:, i] & s[:, j])[None, :] for i, j in itertools.combinations(range(NSEL), 2)] \
     + [np.ones((1, NV), np.uint8)]
P = np.concatenate(pool, 0).astype(np.uint8)
Pp = pack(P)
wp = wt(Pp).sum(axis=1)  # (311,)
Rp = pack(T)
nrows = T.shape[0]
t0 = time.time()
picked = []
for it in range(4000):
    S = np.zeros((nrows, P.shape[0]), np.int64)
    for w in range(W):
        col = Rp[:, w][:, None] & Pp[None, :, w]  # (rows, 311)
        S += (POPCNT[col & np.uint64(0xFFFF)] + POPCNT[(col >> np.uint64(16)) & np.uint64(0xFFFF)]
              + POPCNT[(col >> np.uint64(32)) & np.uint64(0xFFFF)] + POPCNT[(col >> np.uint64(48)) & np.uint64(0xFFFF)])
    gain = 2 * S.sum(axis=0) - nrows * wp
    j = int(gain.argmax())
    if gain[j] <= 0:
        print(f'STUCK iter {it} residual {int(wt(Rp).sum(axis=1).sum())}')
        break
    picked.append(j)
    Rp ^= Pp[j][None, :]
    if it % 50 == 0:
        print(f'iter {it} picked {len(picked)} residual {int(wt(Rp).sum(axis=1).sum())}', flush=True)
    if not wt(Rp).sum():
        print(f'DONE iter {it}: picked {len(picked)} CCX vs areeb 244  ({time.time()-t0:.0f}s)')
        np.save('/tmp/k0_picked.npy', np.array(picked))
        break
