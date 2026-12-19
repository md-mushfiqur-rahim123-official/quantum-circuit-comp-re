#!/usr/bin/env python3
"""Free-win probe: wB-only Lambda reduction on AREEB's own C=45 point (no new circuits needed)."""
import sys, time
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import numpy as np
from scipy.optimize import minimize, linear_sum_assignment
from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors
from dfthcsos import verify as V

R, B, N = 9, 127, 76
FLOOR = 3.914898
d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
aw = np.asarray(d['angle_words'], np.int64)
w45 = np.asarray(d['W'], float)
H2I0 = np.asarray(d['H2_I'], float)
C = 45
u_all = reconstruct_u_vectors(aw / 64.0, tree) if False else reconstruct_u_vectors(aw / 64.0, np.asarray(d['tree_edges'], np.int64))
u1 = np.ascontiguousarray(u_all[:N])
u2 = u_all[N:].reshape(R, B, N)
inputs = V.load_inputs('/tmp/v86_dfthcsos.npz')
ref = inputs.ref
S = np.asarray(inputs.S, float); beta_1 = float(inputs.beta_1)
eta = ref['electrons']; ecore = float(ref['ecore']); E_upper = float(inputs.energy_upper)
h1_thc = np.asarray(ref['h1_thc'], float)
H1fix = h1_thc - 0.5 * eta * S + beta_1 * np.eye(N)
u2n = u2 / np.linalg.norm(u2, axis=2, keepdims=True)
P_u = np.einsum('rbp,rbq->rbpq', u2n, u2n)
X = np.einsum('rbpq,rbc->rcpq', P_u, w45)
sw = w45.sum(axis=1)
L1w = np.linalg.norm(w45, ord=1, axis=1)


def eval_wb(wB):
    Wup = wB - sw
    h1p = H1fix - np.einsum('rc,rcpq->pq', Wup, X)
    eps, Vv = np.linalg.eigh(h1p)
    lam1 = float(np.abs(eps).sum())
    lam_h2 = float(0.25 * ((L1w + np.abs(wB)) ** 2).sum())
    Eg = float(E_upper - (ecore - eta * beta_1 - (lam1 - eps.sum()) - 0.5 * (Wup ** 2).sum()))
    qi, ke = linear_sum_assignment(-np.abs(u1 @ Vv))
    mu = np.empty(N); mu[qi] = eps[ke]
    Rres = (np.einsum('j,jp,jq->pq', mu, u1, u1) + 0.5 * eta * S - beta_1 * np.eye(N)
            + np.einsum('rc,rcpq->pq', Wup, X) - h1_thc)
    return dict(Lam=lam1 + lam_h2, E_gap=Eg, err1=float(np.linalg.norm(Rres)),
                eps=eps, Vv=Vv, Rres=Rres, ke=ke)


def grads(o):
    eps, Vv, Rres, err1 = o['eps'], o['Vv'], o['Rres'], o['err1']
    Wup = o['Wup'] if 'Wup' in o else None
    Rh = Rres / err1
    P_abs = (Vv * np.sign(eps)) @ Vv.T
    Gg = (Vv * np.where(eps < 0, -2.0, 0.0)) @ Vv.T
    vXhX = np.einsum('pq,rcpq->rc', Rh, X)
    vRhv = np.einsum('jp,pq,jq->j', u1, Rh, u1)
    absX = np.einsum('pq,rcpq->rc', P_abs, X)
    gE_X = np.einsum('pq,rcpq->rc', Gg, X)
    c_k = np.empty(N); c_k[o['ke']] = vRhv
    uXu = np.einsum('pk,rcpq,qk->rck', Vv, X, Vv)
    uXu_ck = np.einsum('rck,k->rc', uXu, c_k)
    return dict(err1=-uXu_ck + vXhX, Eg=-gE_X + X.transpose(2, 3, 0, 1).reshape(N, N, -1).sum(-1) * 0 - Gg.sum() * 0)


# NOTE: Eg gradient wrt wB: E_gap = E_upper - ecore + eta*b1 + (lam1 - sum eps) + 0.5*sum Wup^2
# d(lam1)/dwB_rc = -<P_abs, X_rc>; d(sum eps)/dwB = -<Gg basis...> ; d(0.5 sum Wup^2) = Wup
def grads_full(o):
    eps, Vv, Rres, err1 = o['eps'], o['Vv'], o['Rres'], o['err1']
    Rh = Rres / err1
    P_abs = (Vv * np.sign(eps)) @ Vv.T
    Gg = (Vv * np.where(eps < 0, -2.0, 0.0)) @ Vv.T
    vXhX = np.einsum('pq,rcpq->rc', Rh, X)
    vRhv = np.einsum('jp,pq,jq->j', u1, Rh, u1)
    absX = np.einsum('pq,rcpq->rc', P_abs, X)
    gE_X = np.einsum('pq,rcpq->rc', Gg, X)
    c_k = np.empty(N); c_k[o['ke']] = vRhv
    uXu = np.einsum('pk,rcpq,qk->rck', Vv, X, Vv)
    uXu_ck = np.einsum('rck,k->rc', uXu, c_k)
    wB = o['_wB']
    L = L1w + np.abs(wB)
    g_lam = 0.5 * L * np.sign(wB) - absX
    g_err1 = -uXu_ck + vXhX
    g_Eg = -gE_X + (o['Wup'])
    return g_lam, g_err1, g_Eg


def eval_full(wB):
    Wup = wB - sw
    o = eval_wb(wB)
    o['Wup'] = Wup
    o['_wB'] = wB
    return o


o0 = eval_full(H2I0)
le0 = float(np.sqrt(o0['E_gap'] * (2 * o0['Lam'] - o0['E_gap'])))
print(f'AREEB start: Lam={o0["Lam"]:.4f} err1={o0["err1"]:.8f} E_gap={o0["E_gap"]:.6f} lam_eff={le0:.5f}', flush=True)

x = H2I0.copy()
t0 = time.time()
best = None
for ph in range(10):
    w1 = 10.0 ** (2 * ph)
    def fg(wb):
        wb2 = wb.reshape(R, C)
        oo = eval_full(wb2)
        g_lam, g_err1, g_Eg = grads_full(oo)
        p1 = max(0.0, oo['err1'] - 0.0199)
        pE = max(0.0, FLOOR + 0.0002 - oo['E_gap'])
        f = oo['Lam'] + w1 * 1e2 * (p1 ** 2 + pE ** 2)
        g = g_lam + w1 * 1e2 * (2 * p1 * g_err1 if p1 > 0 else 0.0) \
            - w1 * 1e2 * (2 * pE * g_Eg if pE > 0 else 0.0)
        return f, np.ascontiguousarray(g.ravel())
    rw = minimize(fg, x.ravel(), jac=True, method='L-BFGS-B',
                  options={'maxiter': 250, 'maxcor': 20, 'ftol': 1e-16, 'gtol': 0})
    x = rw.x.reshape(R, C)
    o = eval_full(x)
    le = float(np.sqrt(max(o['E_gap'] * (2 * o['Lam'] - o['E_gap']), 1e-12)))
    ok = o['err1'] < 0.01995 and o['E_gap'] > FLOOR
    print(f'ph{ph} w1={w1:.0e}: Lam={o["Lam"]:.4f} err1={o["err1"]:.6f} E_gap={o["E_gap"]:.5f} '
          f'lam_eff={le:.5f} FEASIBLE={ok} nit={rw.nit} ({time.time()-t0:.0f}s)', flush=True)
    if ok and (best is None or o['Lam'] < best[0]):
        best = (o['Lam'], x.copy(), o['err1'], o['E_gap'], le)
        np.save('/workspace/quantum/wB_areeb_best.npy', x)
if best:
    print(f'BEST: Lam={best[0]:.4f} err1={best[2]:.6f} E_gap={best[3]:.5f} lam_eff={best[4]:.5f}', flush=True)
else:
    print('NO feasible wB improvement found', flush=True)
