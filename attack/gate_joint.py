#!/usr/bin/env python3
"""Track C engine v3: joint (w, wB, u2) gate-constrained lambda_eff minimization.

F = le + K*[relu(e1-T1)^2 + relu(e2-T2)^2 + relu(FLOOR+m-Eg)^2]
Separate per-piece gradient sets, combined in objective. FD-verify: gate_joint.py fd [C]
"""
import sys, time
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import numpy as np
from scipy.optimize import minimize, linear_sum_assignment
from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors
from dfthcsos import verify as V

R, B, N = 9, 127, 76
FLOOR = 3.914898
T1 = T2 = 0.0195
MODE = sys.argv[1] if len(sys.argv) > 1 else 'run'
C = int(sys.argv[2]) if len(sys.argv) > 2 else 44

d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
tree = np.asarray(d['tree_edges'], np.int64)
aw = np.asarray(d['angle_words'], np.int64)
u_all0 = reconstruct_u_vectors(aw / 64.0, tree)
u1 = np.ascontiguousarray(u_all0[:N])
inputs = V.load_inputs('/tmp/v86_dfthcsos.npz')
ref = inputs.ref
S = np.asarray(inputs.S, float)
beta_1 = float(inputs.beta_1)
eta = ref['electrons']; ecore = float(ref['ecore']); E_upper = float(inputs.energy_upper)
h1_thc = np.asarray(ref['h1_thc'], float)
tei = np.asarray(ref['tei'], float)
dg = np.arange(N)
Tt2 = tei.copy()
Tt2[:, :, dg, dg] += 0.5 * S[:, :, None]
Tt2[dg, dg, :, :] += 0.5 * S[None, :, :]
Tt2 = Tt2.reshape(N * N, N * N)
H1fix = h1_thc - 0.5 * eta * S + beta_1 * np.eye(N)
LOG = open('/workspace/quantum/gate_joint.log', 'a', buffering=1)

ck = np.load('/workspace/quantum/deep_ckpt.npz')
W0 = np.asarray(ck['w'], float).copy()
U0 = np.asarray(ck['u'], float).copy()
WB0 = np.delete(np.asarray(d['H2_I'], float), 39, axis=1).copy()
if C == 45:
    W0 = np.asarray(d['W'], float).copy()
    U0 = u_all0[N:].reshape(R, B, N).copy()
    WB0 = np.asarray(d['H2_I'], float).copy()


def chain_u(dX, w, un, n):
    dPU = np.einsum('rcpq,rbc->rbpq', dX, w)
    gun_n = np.einsum('rbpq,rbq->rbp', dPU + dPU.transpose(0, 1, 3, 2), un)
    return (gun_n - un * np.sum(gun_n * un, axis=2, keepdims=True)) / n


def core(w, wB, u2, want_grad=False):
    n = np.linalg.norm(u2, axis=2, keepdims=True)
    un = u2 / n
    UU = np.einsum('rbp,rbq->rbpq', un, un)
    X = np.einsum('rbpq,rbc->rcpq', UU, w)
    sw = w.sum(axis=1)
    Wup = wB - sw
    h1p = H1fix - np.einsum('rc,rcpq->pq', Wup, X)
    eps, Vv = np.linalg.eigh(h1p)
    lam1 = float(np.abs(eps).sum())
    L = np.linalg.norm(w, ord=1, axis=1) + np.abs(wB)
    Lam = lam1 + float(0.25 * (L ** 2).sum())
    E_gap = float(E_upper - (ecore - eta * beta_1 - (lam1 - eps.sum()) - 0.5 * (Wup ** 2).sum()))
    le = float(np.sqrt(max(E_gap * (2 * Lam - E_gap), 1e-12)))
    qi, ke = linear_sum_assignment(-np.abs(u1 @ Vv))
    mu = np.empty(N); mu[qi] = eps[ke]
    Rres = (np.einsum('j,jp,jq->pq', mu, u1, u1) + 0.5 * eta * S - beta_1 * np.eye(N)
            + np.einsum('rc,rcpq->pq', Wup, X) - h1_thc)
    err1 = float(np.linalg.norm(Rres))
    Xf = X.reshape(R * C, N * N)
    Dm = Xf.T @ Xf - Tt2
    err2 = float(np.sqrt(np.sum(Dm * Dm)))
    out = dict(le=le, Lam=Lam, E_gap=E_gap, err1=err1, err2=err2)
    if not want_grad:
        return out

    df_dLam = E_gap / le
    df_dEg = (Lam - E_gap) / le
    P_abs = (Vv * np.sign(eps)) @ Vv.T
    Gg = (Vv * np.where(eps < 0, -2.0, 0.0)) @ Vv.T
    Rh = Rres / err1
    vRhv = np.einsum('jp,pq,jq->j', u1, Rh, u1)
    c_k = np.empty(N); c_k[ke] = vRhv
    Mc = (Vv * c_k) @ Vv.T
    Mc = 0.5 * (Mc + Mc.T)
    absX = np.einsum('pq,rcpq->rc', P_abs, X)
    uXu = np.einsum('pk,rcpq,qk->rck', Vv, X, Vv)
    uXu_ck = np.einsum('rck,k->rc', uXu, c_k)
    vXhX = np.einsum('pq,rcpq->rc', Rh, X)
    gE_X = np.einsum('pq,rcpq->rc', Gg, X)

    grads = {}
    # ---- lambda_eff ----
    G_lam = df_dLam * P_abs + df_dEg * Gg
    dX = -Wup[:, :, None, None] * G_lam[None, None]
    dWup_lam = -np.einsum('pq,rcpq->rc', G_lam, X)
    gw = np.einsum('rcpq,rbpq->rbc', dX, UU) - dWup_lam[:, None, :]
    gwB = dWup_lam.copy()
    gw += df_dLam * 0.5 * L[:, None, :] * np.sign(w)
    gwB += df_dLam * 0.5 * L * np.sign(wB)
    gw += -df_dEg * Wup[:, None, :]
    gwB += df_dEg * Wup
    grads['le'] = (gw, gwB, chain_u(dX, w, un, n))
    # ---- err1 ----
    dX = Wup[:, :, None, None] * (Rh - Mc)[None, None]
    dWup = vXhX - uXu_ck
    gw = np.einsum('rcpq,rbpq->rbc', dX, UU) - dWup[:, None, :]
    gwB = dWup.copy()
    grads['e1'] = (gw, gwB, chain_u(dX, w, un, n))
    # ---- err2 ----
    dX = (4.0 * (Xf @ Dm)).reshape(R, C, N, N)
    gw = np.einsum('rcpq,rbpq->rbc', dX, UU)
    gwB = np.zeros((R, C))
    grads['e2'] = (gw, gwB, chain_u(dX, w, un, n))
    # ---- E_gap ----
    dX = -Wup[:, :, None, None] * Gg[None, None]
    dWup = -gE_X
    gw = np.einsum('rcpq,rbpq->rbc', dX, UU) - dWup[:, None, :] - Wup[:, None, :]
    gwB = dWup + Wup
    grads['Eg'] = (gw, gwB, chain_u(dX, w, un, n))
    out['grads'] = grads
    return out


def pack3(w, wB, u2):
    return np.concatenate([w.ravel(), wB.ravel(), u2.ravel()])


def unpack3(x):
    i = 0
    ww = x[i:i + R * B * C].reshape(R, B, C); i += R * B * C
    wb = x[i:i + R * C].reshape(R, C); i += R * C
    uu = x[i:i + R * B * N].reshape(R, B, N)
    return ww, wb, uu


def objective(x, K):
    w_, wB_, u2_ = unpack3(x)
    o = core(w_, wB_, u2_, want_grad=True)
    p1 = max(0.0, o['err1'] - T1)
    p2 = max(0.0, o['err2'] - T2)
    pE = max(0.0, FLOOR + 0.002 - o['E_gap'])
    F = o['le'] + K * (p1 ** 2 + p2 ** 2 + pE ** 2)
    g = [o['grads']['le'][0].ravel().copy(), o['grads']['le'][1].ravel().copy(),
         o['grads']['le'][2].ravel().copy()]
    if p1 > 0:
        c = 2 * K * p1
        g[0] += c * o['grads']['e1'][0].ravel()
        g[1] += c * o['grads']['e1'][1].ravel()
        g[2] += c * o['grads']['e1'][2].ravel()
    if p2 > 0:
        c = 2 * K * p2
        g[0] += c * o['grads']['e2'][0].ravel()
        g[2] += c * o['grads']['e2'][2].ravel()
    if pE > 0:
        c = 2 * K * pE
        g[0] -= c * o['grads']['Eg'][0].ravel()
        g[1] -= c * o['grads']['Eg'][1].ravel()
        g[2] -= c * o['grads']['Eg'][2].ravel()
    return F, np.ascontiguousarray(np.concatenate(g))


def main():
    x = pack3(W0, WB0, U0)
    K = 1e2
    t0 = time.time()
    for rd in range(14):
        o = core(W0, WB0, U0)
        print(f'{time.strftime("%H:%M:%S")} rd{rd} K={K:.0e}: le={o["le"]:.4f} Lam={o["Lam"]:.3f} '
              f'e1={o["err1"]:.5f} e2={o["err2"]:.5f} Eg={o["E_gap"]:.4f} ({time.time()-t0:.0f}s)',
              file=LOG, flush=True)
        np.savez(f'/workspace/quantum/gate_ckpt_C{C}.npz', w=W0, wB=WB0, u2=U0, C=C)
        rw = minimize(objective, x, args=(K,), jac=True, method='L-BFGS-B',
                      options={'maxiter': 300, 'maxcor': 30, 'ftol': 1e-16, 'gtol': 0})
        x = rw.x
        W0[:], WB0[:], U0[:] = unpack3(x)
        K *= 10
    o = core(W0, WB0, U0)
    print(f'FINAL: le={o["le"]:.4f} e1={o["err1"]:.5f} e2={o["err2"]:.5f} Eg={o["E_gap"]:.4f}',
          file=LOG, flush=True)


def fd_check():
    rng = np.random.default_rng(3)
    x = pack3(W0, WB0, U0)
    K = 1e3
    f0, g0 = objective(x, K)
    idxs = rng.choice(x.size, 10, replace=False)
    h = 1e-6
    bad = 0
    for i in idxs:
        xp = x.copy(); xp[i] += h
        xm = x.copy(); xm[i] -= h
        fd = (objective(xp, K)[0] - objective(xm, K)[0]) / (2 * h)
        rel = abs(fd - g0[i]) / max(1e-6, abs(fd), abs(g0[i]))
        flag = 'OK ' if rel < 2e-3 else 'BAD'
        bad += flag == 'BAD'
        print(f'{flag} i={i}: fd={fd:+.6e} an={g0[i]:+.6e} rel={rel:.1e}', flush=True)
    print('FD:', 'PASS' if bad == 0 else f'{bad} BAD', flush=True)


if __name__ == '__main__':
    if MODE == 'fd':
        fd_check()
    else:
        main()
