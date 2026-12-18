#!/usr/bin/env python3
"""C-reduction v4: u FIXED (areeb's circuits unchanged), drop copies from w only.
Exact marginal err2 cost per copy -> greedy multi-drop -> heavy w-only reopt."""
import sys, time
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import numpy as np
from scipy.optimize import minimize
from dfthcsos import verify as V

NPZ = '/tmp/v86_dfthcsos.npz'
GATE = 0.0190
DROP_CAP = 0.026
ROUNDS = 40
ITW = 900

d = np.load(NPZ)
inputs = V.load_inputs(NPZ)
S = np.asarray(inputs.S, dtype=np.float64)
tei4 = np.asarray(inputs.ref['tei'], dtype=np.float64)
N = S.shape[0]
R = 9
dg = np.arange(N)
B4 = tei4.copy()
B4[:, :, dg, dg] += 0.5 * S[:, :, None]
B4[dg, dg, :, :] += 0.5 * S[None, :, :]
Tf = B4.reshape(N * N, N * N)

u = np.asarray(d['U'], dtype=np.float64)
u /= np.linalg.norm(u, axis=2, keepdims=True)
UU = u[:, :, :, None] * u[:, :, None, :]     # (R,B,N,N) fixed forever

ck = np.load('/workspace/quantum/deep_ckpt.npz')
w, C = ck['w'], int(ck['C'])                 # (R,B,C) from the C=44 gate-passing point
LOG = open('/workspace/quantum/anneal4.log', 'a', buffering=1)
t0 = time.time()


def solve(w):
    Cc = w.shape[2]
    Xf = np.einsum('rbc,rbpq->rcpq', w, UU).reshape(R * Cc, N * N)
    D = Xf.T @ Xf - Tf
    return Xf, D, float(np.sqrt(np.sum(D * D)))


def w_fg(x, Cc):
    ww = x.reshape(R, w.shape[1], Cc)
    Xf = np.einsum('rbc,rbpq->rcpq', ww, UU).reshape(R * Cc, N * N)
    D = Xf.T @ Xf - Tf
    f = 0.5 * float(np.sum(D * D))
    G = (2.0 * (Xf @ (D + D.T))).reshape(R, Cc, N, N)
    return f, np.ascontiguousarray(np.einsum('rcpq,rbpq->rbc', G, UU).ravel())


Xf, D, e2 = solve(w)
print(f'v4 start C={C} err2={e2:.6f} (u fixed, circuits unchanged)', file=LOG, flush=True)
best = (C, e2, w.copy())

for rd in range(ROUNDS):
    Cc = w.shape[2]
    Xf, D, e2 = solve(w)
    DX = Xf @ D
    diag = np.einsum('ip,ip->i', Xf, DX).reshape(R, Cc)
    xnorm2 = np.einsum('ip,ip->i', Xf, Xf).reshape(R, Cc)
    dsq = -2.0 * diag + xnorm2 ** 2
    order = np.argsort(dsq.ravel())
    budget = DROP_CAP ** 2 - e2 ** 2
    drop, acc = [], 0.0
    for idx in order:
        ds = dsq.ravel()[idx]
        if acc + ds > budget or len(drop) >= 10:
            break
        acc += ds
        drop.append(int(idx))
    if not drop:
        print(f'rd{rd}: nothing affordable (cheapest dsq={dsq.ravel()[0]:.3e})', file=LOG, flush=True)
        break
    drop_c = sorted({c for _, c in (divmod(i, Cc) for i in drop)})
    keep = np.ones(Cc, dtype=bool)
    keep[drop_c] = False
    w = w[:, :, keep]
    C = w.shape[2]
    print(f'{time.strftime("%H:%M:%S")} rd{rd}: drop {len(drop_c)} copies -> C={C}', file=LOG, flush=True)
    r = minimize(lambda x: w_fg(x, C), w.ravel(), jac=True, method='L-BFGS-B',
                 options={'maxiter': ITW, 'maxcor': 25, 'maxls': 40, 'ftol': 1e-18, 'gtol': 0})
    w = r.x.reshape(w.shape)
    _, _, e2 = solve(w)
    print(f'   w-reopt({r.nit} it): err2={e2:.6f} ({time.time()-t0:.0f}s)', file=LOG, flush=True)
    if e2 < GATE:
        best = (C, e2, w.copy())
        np.savez('/workspace/quantum/anneal4_ckpt.npz', w=w, C=C)
        continue
    else:
        print(f'rd{rd}: gate lost at C={C} (err2={e2:.6f}); frontier C={best[0]} err2={best[1]:.6f}', file=LOG, flush=True)
        np.save(f'/workspace/quantum/anneal4_w_C{best[0]}.npy', best[2])
        break
else:
    np.save(f'/workspace/quantum/anneal4_w_C{C}.npy', w)
    print(f'ALL ROUNDS DONE frontier C={C} err2={e2:.6f}', file=LOG, flush=True)
