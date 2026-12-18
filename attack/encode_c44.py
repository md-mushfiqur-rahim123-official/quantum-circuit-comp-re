#!/usr/bin/env python3
"""Encode continuous u2 rows into quantized theta words on areeb's tree (backward Givens pass).

Sanity: re-encode areeb's own U2 -> words close to his; then encode deep_ckpt C=44 u2
and evaluate official err2/err1/Lambda/E_gap gates from the QUANTIZED words.
"""
import sys
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import numpy as np
from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors

d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
tree = np.asarray(d['tree_edges'], np.int64)
aw = np.asarray(d['angle_words'], np.int64)
N = 76
NE = tree.shape[0]

# validity: each node is a child at most once
childs = tree[:, 1]
assert len(set(childs.tolist())) == NE, 'not a valid child order'


def encode(V):
    """V: (m, 76) target rows (any scale). Returns integer words (m, 75)."""
    V = np.array(V, float)
    m = V.shape[0]
    th = np.zeros((m, NE))
    for i in range(NE - 1, -1, -1):
        p, c = tree[i]
        a, b = V[:, p], V[:, c]
        ang = np.arctan2(b, a)          # (-pi, pi]
        neg = ang < 0
        ang[neg] += 2 * np.pi           # -> [0, 2pi), theta/pi in [0,2)
        th[:, i] = ang / np.pi
        nrm = np.hypot(a, b)
        V[:, p] = nrm
        V[:, c] = 0.0
    assert np.allclose(V[:, 0], 1.0, atol=1e-8), 'residual: ' + str(np.abs(V[:, 0] - 1).max())
    words = np.rint(th * 64.0).astype(np.int64) % 128
    assert words.min() >= 0 and words.max() <= 127, (words.min(), words.max())
    return words


# ---- sanity 1: re-encode areeb's own u2 rows ----
U2_ared = reconstruct_u_vectors(aw / 64.0, tree)[N:]
w_mine = encode(U2_ared)
U2_rt = reconstruct_u_vectors(w_mine / 64.0, tree)
print('sanity areeb: words diff frac=%.4f  U2 roundtrip maxdiff=%.2e' %
      ((w_mine != aw[N:]).mean(), np.abs(U2_ared - U2_rt).max()))

# ---- sanity 2: exact areeb theta vs mine (dequantized comparison) ----
th_areeb_f = aw[N:] / 64.0
th_mine_f = encode(U2_ared) / 64.0
dd = np.minimum(np.abs(th_areeb_f - th_mine_f), 2 - np.abs(th_areeb_f - th_mine_f))
print('sanity areeb: theta maxdiff=%.4f mean=%.4f' % (dd.max(), dd.mean()))
