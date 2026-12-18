#!/usr/bin/env python3
"""Annealed C-reduction: start from areeb's exact C=45 fit (err2=0.02), drop the
least-important copy, re-optimize w (+u lightly), repeat until err2 budget gone.
Finds the smallest feasible C (max T x Q prize)."""
import sys, time
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import numpy as np
from scipy.optimize import minimize
from dfthcsos import verify as V

NPZ = '/tmp/v86_dfthcsos.npz'
GATE = 0.0190
ITW = int(sys.argv[1]) if len(sys.argv) > 1 else 120
ITU = int(sys.argv[2]) if len(sys.argv) > 2 else 40

d = np.load(NPZ)
inputs = V.load_inputs(NPZ)
S = np.asarray(inputs.S, dtype=np.float64)
tei4 = np.asarray(inputs.ref['tei'], dtype=np.float64)
N = S.shape[0]
R, B, C = inputs.w.shape
dg = np.arange(N)
B4 = tei4.copy()
B4[:, :, dg, dg] += 0.5 * S[:, :, None]
B4[dg, dg, :, :] += 0.5 * S[None, :, :]
Tf = B4.reshape(N * N, N * N)
w = np.asarray(inputs.w, dtype=np.float64)
u = np.asarray(d['U'], dtype=np.float64)
u /= np.linalg.norm(u, axis=2, keepdims=True)
RC = R * C
LOG = open('/workspace/quantum/anneal.log', 'a', buffering=1)
t0 = time.time()


def err2_of(w, u, c=C):
    un = u / np.linalg.norm(u, axis=2, keepdims=True)
    Xf = np.einsum('rbc,rbpq->rcpq', w[:, :, :c], un[:, :, :, None] * un[:, :, None, :]).reshape(R * c, N * N)
    D = Xf.T @ Xf - Tf
    return float(np.sqrt(np.sum(D * D)))


def w_fg(x, c):
    ww = x.reshape(R, B, c)
    un = u / np.linalg.norm(u, axis=2, keepdims=True)
    UU = un[:, :, :, None] * un[:, :, None, :]
    Xf = np.einsum('rbc,rbpq->rcpq', ww, UU).reshape(R * c, N * N)
    D = Xf.T @ Xf - Tf
    f = 0.5 * float(np.sum(D * D))
    G = (2.0 * (Xf @ (D + D.T))).reshape(R, c, N, N)
    gw = np.einsum('rcpq,rbpq->rbc', G, UU)
    return f, np.ascontiguousarray(gw.ravel())


def u_fg(x, c):
    uu = x.reshape(R, B, N)
    n = np.linalg.norm(uu, axis=2, keepdims=True)
    un = uu / n
    UU = un[:, :, :, None] * un[:, :, None, :]
    Xf = np.einsum('rbc,rbpq->rcpq', w[:, :, :c], UU).reshape(R * c, N * N)
    D = Xf.T @ Xf - Tf
    f = 0.5 * float(np.sum(D * D))
    G = (2.0 * (Xf @ (D + D.T))).reshape(R, c, N, N)
    Gu = np.einsum('rcpq,rbq->rbcp', G, un)
    GUt = np.einsum('rcqp,rbq->rbcp', G, un)
    gun = np.einsum('rbcp,rbc->rbp', Gu + GUt, w[:, :, :c])
    gu = (gun - un * np.sum(gun * un, axis=2, keepdims=True)) / n
    return f, np.ascontiguousarray(gu.ravel())


print(f'anneal start: C={C} err2={err2_of(w,u):.11f}', file=LOG, flush=True)
while C > 5:
    # importance of each copy: err2 increase if zeroed (via dX=0 -> remove its X contribution)
    un = u / np.linalg.norm(u, axis=2, keepdims=True)
    UU = un[:, :, :, None] * un[:, :, None, :]
    Xf = np.einsum('rbc,rbpq->rcpq', w, UU).reshape(RC, N * N)
    Xr = Xf.reshape(R, C, N * N)
    # copy contribution norm
    imp = np.linalg.norm(Xr, axis=2)  # (R,C)
    # drop globally least-important (R,C) slot
    flat = np.argmin(imp)
    r, c = divmod(flat, C)
    w = np.delete(w, c, axis=2)
    C -= 1
    RC = R * C
    rw = minimize(lambda x: w_fg(x, C), w.ravel(), jac=True, method='L-BFGS-B',
                  options={'maxiter': ITW, 'maxcor': 20, 'maxls': 40, 'ftol': 1e-18, 'gtol': 0})
    w = rw.x.reshape(R, B, C)
    e1 = err2_of(w, u, C)
    ru = minimize(lambda x: u_fg(x, C), u.ravel(), jac=True, method='L-BFGS-B',
                  options={'maxiter': ITU, 'maxcor': 20, 'maxls': 40, 'ftol': 1e-18, 'gtol': 0})
    u = ru.x.reshape(R, B, N)
    e2 = err2_of(w, u, C)
    print(f'{time.strftime("%H:%M:%S")} C={C}: drop r{r}c{c} | w err2={e1:.6f} | u err2={e2:.6f} ({time.time()-t0:.0f}s)', file=LOG, flush=True)
    np.savez('/workspace/quantum/anneal_ckpt.npz', w=w, u=u, C=C)
    if e2 > GATE:
        C += 1
        ck = np.load('/workspace/quantum/anneal_ckpt.npz')
        w, u, C = ck['w'], ck['u'], int(ck['C'])
        print(f'BUDGET OUT at C={C+1}; feasible frontier C={C} (ckpt err2={err2_of(w,u,C):.6f})', file=LOG, flush=True)
        break

np.save(f'/workspace/quantum/anneal_w_C{C}.npy', w)
np.save(f'/workspace/quantum/anneal_u_C{C}.npy', u)
print(f'FRONTIER: C={C} err2={err2_of(w,u,C):.6f} — saved anneal_w/u_C{C}.npy', file=LOG, flush=True)
