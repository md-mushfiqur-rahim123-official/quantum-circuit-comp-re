#!/usr/bin/env python3
"""Track C probe: wB-only optimization for the C=44 candidate (w44 + quantized u2 fixed).

Phase A: drive err1 under gate. Phase B: minimize Lambda with err1 & E_gap penalties.
Usage: ./.venv/bin/python gate_fit.py [ckpt_prefix]
"""
import sys, time
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import numpy as np
from scipy.optimize import minimize, linear_sum_assignment

R, B, N = 9, 127, 76
FLOOR = 3.914898

ck = np.load('/workspace/quantum/deep_ckpt.npz')
w44 = np.asarray(ck['w'], float)
d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
tree = np.asarray(d['tree_edges'], np.int64)
aw = np.asarray(d['angle_words'], np.int64)
H2I_ared = np.asarray(d['H2_I'], float)
C = w44.shape[2]

from encode_c44 import encode
u2c = np.asarray(ck['u'], float).reshape(-1, N)
wn = encode(u2c / np.linalg.norm(u2c, axis=1, keepdims=True))
from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors
u_all = reconstruct_u_vectors(np.concatenate([aw[:N], wn], 0) / 64.0, tree)
u1 = np.ascontiguousarray(u_all[:N])
u2 = u_all[N:].reshape(R, B, N)

from dfthcsos import verify as V
inputs = V.load_inputs('/tmp/v86_dfthcsos.npz')
ref = inputs.ref
S = np.asarray(inputs.S, float)
beta_1 = float(inputs.beta_1)
eta = ref['electrons']; ecore = float(ref['ecore']); E_upper = float(inputs.energy_upper)
h1_thc = np.asarray(ref['h1_thc'], float)
H1fix = h1_thc - 0.5 * eta * S + beta_1 * np.eye(N)

u2n = u2 / np.linalg.norm(u2, axis=2, keepdims=True)
P_u = np.einsum('rbp,rbq->rbpq', u2n, u2n)
X = np.einsum('rbpq,rbc->rcpq', P_u, w44)
sw = w44.sum(axis=1)
L1w = np.linalg.norm(w44, ord=1, axis=1)

LOG = open('/workspace/quantum/gate_fit.log', 'a', buffering=1)


def eval_wb(wB):
    Wup = wB - sw
    h1p = H1fix - np.einsum('rc,rcpq->pq', Wup, X)
    eps, Vv = np.linalg.eigh(h1p)
    lam1 = float(np.abs(eps).sum())
    lam_h2 = float(0.25 * ((L1w + np.abs(wB)) ** 2).sum())
    E_gap = float(E_upper - (ecore - eta * beta_1 - (lam1 - eps.sum()) - 0.5 * (Wup ** 2).sum()))
    qi, ke = linear_sum_assignment(-np.abs(u1 @ Vv))
    mu = np.empty(N); mu[qi] = eps[ke]
    Rres = (np.einsum('j,jp,jq->pq', mu, u1, u1) + 0.5 * eta * S - beta_1 * np.eye(N)
            + np.einsum('rc,rcpq->pq', Wup, X) - h1_thc)
    err1 = float(np.linalg.norm(Rres))
    return dict(Lam=lam1 + lam_h2, lam1=lam1, lam_h2=lam_h2, E_gap=E_gap, err1=err1,
                eps=eps, Vv=Vv, Rres=Rres, qi=qi, ke=ke, Wup=Wup)


def grads(wB, o):
    eps, Vv, Rres, err1 = o['eps'], o['Vv'], o['Rres'], o['err1']
    Wup = o['Wup']
    Rh = Rres / err1
    P_abs = (Vv * np.sign(eps)) @ Vv.T
    Gg = (Vv * np.where(eps < 0, -2.0, 0.0)) @ Vv.T
    u2flat = (u2 / np.linalg.norm(u2, axis=2, keepdims=True)).reshape(R * B, N)
    M2e = ((u2flat @ Vv) ** 2).reshape(R, B, N)
    vXhX = np.einsum('pq,rcpq->rc', Rh, X)
    vRhv = np.einsum('jp,pq,jq->j', u1, Rh, u1)
    absX = np.einsum('pq,rcpq->rc', P_abs, X)
    gE_X = np.einsum('pq,rcpq->rc', Gg, X)
    c_k = np.empty(N); c_k[o['ke']] = vRhv
    uXu = np.einsum('pk,rcpq,qk->rck', Vv, X, Vv)
    uXu_ck = np.einsum('rck,k->rc', uXu, c_k)
    L = L1w + np.abs(wB)
    g = dict(
        lam=0.5 * L * np.sign(wB) - absX,
        err1=-uXu_ck + vXhX,
        Eg=-gE_X + Wup,
    )
    return g


wB0 = np.delete(H2I_ared, 39, axis=1)
o = eval_wb(wB0)
print(f'start: Lam={o["Lam"]:.3f} err1={o["err1"]:.4f} E_gap={o["E_gap"]:.4f}', file=LOG, flush=True)

x = wB0.copy()
t0 = time.time()
for phase in range(12):
    o = eval_wb(x)
    e1, eg, Lam = o['err1'], o['E_gap'], o['Lam']
    if phase < 6:
        obj = lambda wb: (lambda oo: oo['err1'] ** 2 + 1e-4 * oo['Lam'])(eval_wb(wb))
    else:
        w1 = 10 ** (2 * (phase - 5))
        def obj(wb):
            oo = eval_wb(wb)
            pen = (max(0.0, oo['err1'] - 0.0195) ** 2 * w1 * 1e4
                   + max(0.0, FLOOR + 0.0003 - oo['E_gap']) ** 2 * w1 * 1e4)
            return oo['Lam'] + pen
    g = lambda wb: (lambda oo, gg: (gg['err1'].ravel() * 2 * oo['err1'] + 1e-4 * gg['lam'].ravel())
                    if phase < 6 else None)(eval_wb(wb), None)
    # numeric-safe: use analytic grads via wrapper
    def f_and_g(wb):
        wb = wb.reshape(R, C)
        oo = eval_wb(wb)
        gg = grads(wb, oo)
        if phase < 6:
            f = oo['err1'] ** 2 + 1e-4 * oo['Lam']
            gr = 2 * oo['err1'] * gg['err1'] + 1e-4 * gg['lam']
        else:
            pen1 = max(0.0, oo['err1'] - 0.0195)
            penE = max(0.0, FLOOR + 0.0003 - oo['E_gap'])
            f = oo['Lam'] + w1 * 1e4 * pen1 ** 2 + w1 * 1e4 * penE ** 2
            gr = gg['lam'] + w1 * 1e4 * (2 * pen1 * gg['err1'] if pen1 > 0 else 0) \
                 + w1 * 1e4 * (-2 * penE * gg['Eg'] if penE > 0 else 0)
        return f, np.ascontiguousarray(gr.ravel())

    rw = minimize(f_and_g, x.ravel(), jac=True, method='L-BFGS-B',
                  options={'maxiter': 300, 'maxcor': 20, 'ftol': 1e-16, 'gtol': 0})
    x = rw.x.reshape(R, C)
    o = eval_wb(x)
    print(f'{time.strftime("%H:%M:%S")} ph{phase} w1={w1 if phase>=6 else 0:.0e}: '
          f'Lam={o["Lam"]:.3f} err1={o["err1"]:.5f} E_gap={o["E_gap"]:.4f} nit={rw.nit} ({time.time()-t0:.0f}s)',
          file=LOG, flush=True)
    np.save('/workspace/quantum/wB_c44.npy', x)

o = eval_wb(x)
lam_eff = float(np.sqrt(max(o['E_gap'] * (2 * o['Lam'] - o['E_gap']), 1e-12)))
print(f'FINAL: Lam={o["Lam"]:.3f} err1={o["err1"]:.5f} E_gap={o["E_gap"]:.4f} lam_eff={lam_eff:.4f} '
      f'(areeb: 282.43 / 0.0200 / 3.9149 / 46.862)', file=LOG, flush=True)
print('FINAL', o['Lam'], o['err1'], o['E_gap'], lam_eff, flush=True)
