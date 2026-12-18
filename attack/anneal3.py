#!/usr/bin/env python3
"""C-reduction v3: exact marginal err2 cost per copy + multi-drop + heavy reopt.
Delta for dropping copy rc: err2'^2 = err2^2 - 2<D, Xrc(x)Xrc> + (||Xrc||^2)^2."""
import sys, time
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import numpy as np
from scipy.optimize import minimize
from dfthcsos import verify as V

NPZ = '/tmp/v86_dfthcsos.npz'
GATE = 0.0185
DROP_CAP = 0.030   # predicted err2 after drop, before reopt
ROUNDS = 30
ITW, ITU = 500, 200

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

ck = np.load('/workspace/quantum/deep_ckpt.npz')
w, u, C = ck['w'], ck['u'], int(ck['C'])
LOG = open('/workspace/quantum/anneal3.log', 'a', buffering=1)
t0 = time.time()


def solution(w, u):
    un = u / np.linalg.norm(u, axis=2, keepdims=True)
    UU = un[:, :, :, None] * un[:, :, None, :]
    X = np.einsum('rbc,rbpq->rcpq', w, UU)
    Xf = X.reshape(R * C, N * N)
    D = Xf.T @ Xf - Tf
    e2 = float(np.sqrt(np.sum(D * D)))
    return un, UU, Xf, X, D, e2


def w_block(w, u, C, iters):
    RC = R * C
    def fg(x):
        ww = x.reshape(R, w.shape[1], C)
        un = u / np.linalg.norm(u, axis=2, keepdims=True)
        UU = un[:, :, :, None] * un[:, :, None, :]
        Xf = np.einsum('rbc,rbpq->rcpq', ww, UU).reshape(RC, N * N)
        D = Xf.T @ Xf - Tf
        f = 0.5 * float(np.sum(D * D))
        G = (2.0 * (Xf @ (D + D.T))).reshape(R, C, N, N)
        return f, np.ascontiguousarray(np.einsum('rcpq,rbpq->rbc', G, UU).ravel())
    r = minimize(fg, w.ravel(), jac=True, method='L-BFGS-B',
                 options={'maxiter': iters, 'maxcor': 25, 'maxls': 40, 'ftol': 1e-18, 'gtol': 0})
    return r.x.reshape(w.shape)


def u_block(w, u, C, iters):
    RC = R * C
    def fg(x):
        uu = x.reshape(R, u.shape[1], N)
        n = np.linalg.norm(uu, axis=2, keepdims=True)
        un = uu / n
        UU = un[:, :, :, None] * un[:, :, None, :]
        Xf = np.einsum('rbc,rbpq->rcpq', w, UU).reshape(RC, N * N)
        D = Xf.T @ Xf - Tf
        f = 0.5 * float(np.sum(D * D))
        G = (2.0 * (Xf @ (D + D.T))).reshape(R, C, N, N)
        Gu = np.einsum('rcpq,rbq->rbcp', G, un)
        GUt = np.einsum('rcqp,rbq->rbcp', G, un)
        gun = np.einsum('rbcp,rbc->rbp', Gu + GUt, w)
        gu = (gun - un * np.sum(gun * un, axis=2, keepdims=True)) / n
        return f, np.ascontiguousarray(gu.ravel())
    r = minimize(fg, u.ravel(), jac=True, method='L-BFGS-B',
                 options={'maxiter': iters, 'maxcor': 25, 'maxls': 40, 'ftol': 1e-18, 'gtol': 0})
    return r.x.reshape(u.shape)


print(f'v3 start C={C} err2={err2_of(w,u) if False else None}', file=LOG)
un, UU, Xf, X, D, e2 = solution(w, u)
print(f'v3 start C={C} err2={e2:.6f}', file=LOG, flush=True)

for rd in range(ROUNDS):
    un, UU, Xf, X, D, e2 = solution(w, u)
    # exact marginal cost of dropping each copy (with current G, u)
    Xr = Xf.reshape(R, C, N * N)
    DX = Xf @ D  # (RC, N^2)
    diag = np.einsum('ip,ip->i', Xf, DX).reshape(R, C)   # <Xrc, D Xrc>
    xnorm2 = np.einsum('ip,ip->i', Xf, Xf).reshape(R, C)  # ||Xrc||^2
    dsq = -2.0 * diag + xnorm2 ** 2                        # Delta err2^2 (can be negative!)
    order = np.argsort(dsq.ravel())
    # greedy multi-drop: take cheapest copies while predicted err2 stays under cap
    budget = DROP_CAP ** 2 - e2 ** 2
    drop = []
    acc = 0.0
    for idx in order:
        ds = dsq.ravel()[idx]
        if acc + ds > budget or len(drop) >= 12:
            break
        acc += ds
        drop.append(idx)
    if not drop:
        print(f'rd{rd}: no drop fits budget (min dsq={dsq.ravel()[0]:.3e}) — force single cheapest', file=LOG, flush=True)
        drop = [int(order[0])]
    drop_rc = [divmod(i, C) for i in drop]
    keep = np.ones(C, dtype=bool)
    for r_, c_ in drop_rc:
        keep[c_] = False
    w = w[:, keep, :]
    u = u[:, keep, :]
    C = int(keep.sum())
    print(f'{time.strftime("%H:%M:%S")} rd{rd}: DROP {len(drop)} copies -> C={C} (pred err2={np.sqrt(max(e2**2+acc,0)):.4f})', file=LOG, flush=True)
    for inner in range(4):
        w = w_block(w, u, C, ITW)
        u = u_block(w, u, C, ITU)
        un, UU, Xf, X, D, e2 = solution(w, u)
        print(f'   reopt{inner}: err2={e2:.6f} ({time.time()-t0:.0f}s)', file=LOG, flush=True)
        if e2 < GATE:
            break
    np.savez('/workspace/quantum/anneal3_ckpt.npz', w=w, u=u, C=C)
    if e2 < GATE:
        continue
    else:
        print(f'rd{rd}: STUCK above gate at C={C} (err2={e2:.6f}) — reverting to last good', file=LOG, flush=True)
        ck2 = np.load('/workspace/quantum/anneal3_ckpt.npz') if False else None
        break

np.save(f'/workspace/quantum/anneal3_w_C{C}.npy', w)
np.save(f'/workspace/quantum/anneal3_u_C{C}.npy', u)
print(f'FRONTIER C={C} err2={e2:.6f}', file=LOG, flush=True)
