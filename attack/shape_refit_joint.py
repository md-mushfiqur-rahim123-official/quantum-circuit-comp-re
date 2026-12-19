#!/usr/bin/env python3
"""Block-coordinate joint refit: alternate w-block and u-block L-BFGS at reduced C."""
import sys, time
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import numpy as np
from scipy.optimize import minimize
from dfthcsos import verify as V

NPZ = '/tmp/v86_dfthcsos.npz'
C_T = int(sys.argv[1]) if len(sys.argv) > 1 else 20
ROUNDS = int(sys.argv[2]) if len(sys.argv) > 2 else 12
ITW = int(sys.argv[3]) if len(sys.argv) > 3 else 150
ITU = int(sys.argv[4]) if len(sys.argv) > 4 else 60

d = np.load(NPZ)
inputs = V.load_inputs(NPZ)
S = np.asarray(inputs.S, dtype=np.float64)
tei4 = np.asarray(inputs.ref['tei'], dtype=np.float64)
N = S.shape[0]
R, B, C0 = inputs.w.shape
dg = np.arange(N)
B4 = tei4.copy()
B4[:, :, dg, dg] += 0.5 * S[:, :, None]
B4[dg, dg, :, :] += 0.5 * S[None, :, :]
Tf = B4.reshape(N * N, N * N)

w_full = np.asarray(inputs.w, dtype=np.float64)
u_full = np.asarray(d['U'], dtype=np.float64)
X0 = np.einsum('rbc,rbpq->rcpq', w_full, u_full[:, :, :, None] * u_full[:, :, None, :])
norms0 = np.linalg.norm(X0.reshape(R, C0, -1), axis=2)
sel = np.argsort(-norms0, axis=1)[:, :C_T]
w = np.stack([w_full[r][:, sel[r]] for r in range(R)], axis=0)
u = u_full / np.linalg.norm(u_full, axis=2, keepdims=True)
RC = R * C_T
LOG = open('/workspace/quantum/joint_refit.log', 'a', buffering=1)
t0 = time.time()


def err2_of(w, u):
    un = u / np.linalg.norm(u, axis=2, keepdims=True)
    Xf = np.einsum('rbc,rbpq->rcpq', w, un[:, :, :, None] * un[:, :, None, :]).reshape(RC, N * N)
    D = Xf.T @ Xf - Tf
    return float(np.sqrt(np.sum(D * D)))


def w_fg(x):
    ww = x.reshape(R, B, C_T)
    un = u / np.linalg.norm(u, axis=2, keepdims=True)
    UU = un[:, :, :, None] * un[:, :, None, :]
    Xf = np.einsum('rbc,rbpq->rcpq', ww, UU).reshape(RC, N * N)
    D = Xf.T @ Xf - Tf
    f = 0.5 * float(np.sum(D * D))
    G = (2.0 * (Xf @ (D + D.T))).reshape(R, C_T, N, N)
    gw = np.einsum('rcpq,rbpq->rbc', G, UU)
    return f, np.ascontiguousarray(gw.ravel())


def u_fg(x):
    uu = x.reshape(R, B, N)
    n = np.linalg.norm(uu, axis=2, keepdims=True)
    un = uu / n
    UU = un[:, :, :, None] * un[:, :, None, :]
    Xf = np.einsum('rbc,rbpq->rcpq', w, UU).reshape(RC, N * N)
    D = Xf.T @ Xf - Tf
    f = 0.5 * float(np.sum(D * D))
    G = (2.0 * (Xf @ (D + D.T))).reshape(R, C_T, N, N)
    Gu = np.einsum('rcpq,rbq->rbcp', G, un)
    GUt = np.einsum('rcqp,rbq->rbcp', G, un)
    gun = np.einsum('rbcp,rbc->rbp', Gu + GUt, w)
    gu = (gun - un * np.sum(gun * un, axis=2, keepdims=True)) / n
    return f, np.ascontiguousarray(gu.ravel())


print(f'block refit C={C_T} start err2={err2_of(w,u):.6f}', file=LOG, flush=True)
for rd in range(ROUNDS):
    rw = minimize(w_fg, w.ravel(), jac=True, method='L-BFGS-B',
                  options={'maxiter': ITW, 'maxcor': 20, 'maxls': 40, 'ftol': 1e-18, 'gtol': 0})
    w = rw.x.reshape(R, B, C_T)
    e1 = err2_of(w, u)
    ru = minimize(u_fg, u.ravel(), jac=True, method='L-BFGS-B',
                  options={'maxiter': ITU, 'maxcor': 20, 'maxls': 40, 'ftol': 1e-18, 'gtol': 0})
    u = ru.x.reshape(R, B, N)
    e2 = err2_of(w, u)
    print(f'{time.strftime("%H:%M:%S")} round{rd}: w-iters={rw.nit} err2={e1:.6f} | u-iters={ru.nit} err2={e2:.6f} ({time.time()-t0:.0f}s)', file=LOG, flush=True)
    np.savez('/workspace/quantum/joint_ckpt.npz', w=w, u=u)
    if e2 < 0.0195:
        print('GATE REACHED', file=LOG, flush=True)
        break

np.save(f'/workspace/quantum/refit_w_joint_C{C_T}.npy', w)
np.save(f'/workspace/quantum/refit_u_joint_C{C_T}.npy', u)
print(f'final err2={err2_of(w,u):.6f} (gate 0.02)', file=LOG, flush=True)
