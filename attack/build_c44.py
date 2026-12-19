#!/usr/bin/env python3
"""Build C=44 candidate (deep_ckpt w,u) with quantized theta words; evaluate ALL official gates.

Drop mapping: anneal.log 'C=44: drop r8c39' -> areeb column 39 of row 8 removed.
H2_I: areeb's H2_I column 39 deleted (axis=1). u1: areeb rows :76 unchanged.
"""
import sys
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import numpy as np
from scipy.optimize import linear_sum_assignment
from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors

sys.path.insert(0, '/workspace/quantum')
from encode_c44 import encode  # runs sanity checks on import

ck = np.load('/workspace/quantum/deep_ckpt.npz')
w44 = ck['w']; u2c = ck['u']; C = int(ck['C'])
assert C == 44

d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
tree = np.asarray(d['tree_edges'], np.int64)
aw_ared = np.asarray(d['angle_words'], np.int64)
H2I_ared = np.asarray(d['H2_I'], float)
N = 76

u2flat = u2c.reshape(-1, N)
words_new = encode(u2flat / np.linalg.norm(u2flat, axis=1, keepdims=True))
aw_new = np.concatenate([aw_ared[:N], words_new], axis=0)
u_all = reconstruct_u_vectors(aw_new / 64.0, tree)
u1 = u_all[:N]
u2q = u_all[N:].reshape(9, 127, N)

H2I44 = np.delete(H2I_ared, 39, axis=1)
print('words_new range', words_new.min(), words_new.max(), 'changed frac vs areeb:',
      (words_new != aw_ared[N:]).mean())

# ---- gates ----
from dfthcsos import verify as V
inputs = V.load_inputs('/tmp/v86_dfthcsos.npz')
ref = inputs.ref
S = np.asarray(inputs.S, float); beta_1 = float(inputs.beta_1)
eta = ref['electrons']; ecore = float(ref['ecore']); E_upper = float(inputs.energy_upper)
h1_thc = np.asarray(ref['h1_thc'], float); tei = np.asarray(ref['tei'], float)
dg = np.arange(N)
Tt = tei.copy(); Tt[:, :, dg, dg] += 0.5 * S[:, :, None]; Tt[dg, dg, :, :] += 0.5 * S[None, :, :]

u2n = u2q / np.linalg.norm(u2q, axis=2, keepdims=True)
P_u = np.einsum('rbp,rbq->rbpq', u2n, u2n, optimize=True)
X = np.einsum('rbpq,rbc->rcpq', P_u, w44, optimize=True)
sw = w44.sum(axis=1)
Wup = H2I44 - sw
H1fix = h1_thc - 0.5 * eta * S + beta_1 * np.eye(N)
h1p = H1fix - np.einsum('rc,rcpq->pq', Wup, X, optimize=True)
eps, Vv = np.linalg.eigh(h1p)
lam1 = float(np.abs(eps).sum())
lam_h2 = float(0.25 * ((np.linalg.norm(w44, ord=1, axis=1) + np.abs(H2I44)) ** 2).sum())
Lam = lam1 + lam_h2
E_SOS = ecore - eta * beta_1 - (lam1 - eps.sum()) - 0.5 * (Wup ** 2).sum()
E_gap = float(E_upper - E_SOS)
lam_eff = float(np.sqrt(max(E_gap * (2 * Lam - E_gap), 1e-12)))

qi, ke = linear_sum_assignment(-np.abs(u1 @ Vv))
mu = np.empty(N); mu[qi] = eps[ke]
Rres = (np.einsum('j,jp,jq->pq', mu, u1, u1, optimize=True) + 0.5 * eta * S
        - beta_1 * np.eye(N) + np.einsum('rc,rcpq->pq', Wup, X, optimize=True) - h1_thc)
err1 = float(np.linalg.norm(Rres))
h2 = np.einsum('rcpq,rcst->pqst', X, X, optimize=True)
err2 = float(np.linalg.norm((h2 - Tt).ravel()))

print('GATE      value          threshold   pass')
for nm, val, thr, ok in [('err1', err1, '<0.020', err1 < 0.020),
                         ('err2', err2, '<0.020', err2 < 0.020),
                         ('Lambda', Lam, '>49.0', Lam > 49.0),
                         ('E_gap', E_gap, '>3.914898', E_gap > 3.914898)]:
    print(f'{nm:9s} {val:.9f}  {thr:10s}  {"PASS" if ok else "FAIL"}')
print('areeb ref:  err1=0.020000 err2=0.020000 Lam=282.4328 E_gap=3.9148980 lam_eff=46.86219')
print(f'C=44: lam_eff={lam_eff:.6f}  (areeb 46.86219) -> cost ratio proxy (lam_eff)^: see below')
np.savez('/workspace/quantum/cand_c44.npz', w=w44, H2_I=H2I44, angle_words=aw_new,
         tree=tree, u_all=u_all)
