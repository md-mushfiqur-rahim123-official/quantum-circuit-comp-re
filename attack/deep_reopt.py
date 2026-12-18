#!/usr/bin/env python3
"""Deep reopt at fixed C from anneal checkpoint: can heavy w+u blocks recover the gate?"""
import sys, time
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import numpy as np
from scipy.optimize import minimize
from dfthcsos import verify as V

NPZ = '/tmp/v86_dfthcsos.npz'
GATE = 0.0190
ROUNDS = int(sys.argv[1]) if len(sys.argv) > 1 else 6
ITW = int(sys.argv[2]) if len(sys.argv) > 2 else 400
ITU = int(sys.argv[3]) if len(sys.argv) > 3 else 150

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

ck = np.load('/workspace/quantum/anneal_ckpt.npz')
w, u, C = ck['w'], ck['u'], int(ck['C'])
RC = R * C
LOG = open('/workspace/quantum/deep_reopt.log', 'a', buffering=1)
t0 = time.time()


def err2_of(w, u):
    un = u / np.linalg.norm(u, axis=2, keepdims=True)
    Xf = np.einsum('rbc,rbpq->rcpq', w, un[:, :, :, None] * un[:, :, None, :]).reshape(RC, N * N)
    D = Xf.T @ Xf - Tf
    return float(np.sqrt(np.sum(D * D)))


def w_fg(x):
    ww = x.reshape(R, w.shape[1], C)
    un = u / np.linalg.norm(u, axis=2, keepdims=True)
    UU = un[:, :, :, None] * un[:, :, None, :]
    Xf = np.einsum('rbc,rbpq->rcpq', ww, UU).reshape(RC, N * N)
    D = Xf.T @ Xf - Tf
    f = 0.5 * float(np.sum(D * D))
    G = (2.0 * (Xf @ (D + D.T))).reshape(R, C, N, N)
    return f, np.ascontiguousarray(np.einsum('rcpq,rbpq->rbc', G, UU).ravel())


def u_fg(x):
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


print(f'deep reopt C={C} start err2={err2_of(w,u):.6f}', file=LOG, flush=True)
for rd in range(ROUNDS):
    rw = minimize(w_fg, w.ravel(), jac=True, method='L-BFGS-B',
                  options={'maxiter': ITW, 'maxcor': 25, 'maxls': 40, 'ftol': 1e-18, 'gtol': 0})
    w = rw.x.reshape(w.shape)
    e1 = err2_of(w, u)
    ru = minimize(u_fg, u.ravel(), jac=True, method='L-BFGS-B',
                  options={'maxiter': ITU, 'maxcor': 25, 'maxls': 40, 'ftol': 1e-18, 'gtol': 0})
    u = ru.x.reshape(u.shape)
    e2 = err2_of(w, u)
    print(f'{time.strftime("%H:%M:%S")} rd{rd}: w err2={e1:.6f} | u err2={e2:.6f} ({time.time()-t0:.0f}s)', file=LOG, flush=True)
    np.savez('/workspace/quantum/deep_ckpt.npz', w=w, u=u, C=C)
    if e2 < GATE:
        print('GATE REACHED', file=LOG, flush=True)
        break
np.save('/workspace/quantum/deep_w.npy', w)
np.save('/workspace/quantum/deep_u.npy', u)
print(f'final err2={err2_of(w,u):.6f}', file=LOG, flush=True)
