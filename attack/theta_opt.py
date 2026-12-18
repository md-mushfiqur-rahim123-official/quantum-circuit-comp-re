#!/usr/bin/env python3
"""Theta-space optimizer (Track A).

Stage 1: per-row lattice projection — hill-climb each row's 75 integer words to
         minimize ||u_row(theta) - u_target||^2 (target = deep_ckpt continuous u2).
Stage 2: w-block L-BFGS refit against quantized u2q.
Loop, checkpoint theta_ckpt.npz, log theta_opt.log. Reports official-style err2 each cycle.
"""
import sys, time
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import numpy as np
from scipy.optimize import minimize
from dfthcsos.scoreinfra.dfthc_math import reconstruct_u_vectors

d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
tree = np.asarray(d['tree_edges'], np.int64)
aw_ared = np.asarray(d['angle_words'], np.int64)
N = 76
R, B = 9, 127
NE = tree.shape[0]
P, CH = tree[:, 0], tree[:, 1]

ck0 = np.load('/workspace/quantum/deep_ckpt.npz')
w = np.asarray(ck0['w'], float)
u_target = np.asarray(ck0['u'], float).reshape(-1, N)
u_target = u_target / np.linalg.norm(u_target, axis=1, keepdims=True)

from dfthcsos import verify as V
inputs = V.load_inputs('/tmp/v86_dfthcsos.npz')
ref = inputs.ref
S = np.asarray(inputs.S, float)
tei = np.asarray(ref['tei'], float)
dg = np.arange(N)
Tf2 = (tei.copy())
Tf2[:, :, dg, dg] += 0.5 * S[:, :, None]
Tf2[dg, dg, :, :] += 0.5 * S[None, :, :]
Tf2 = Tf2.reshape(N * N, N * N)

LOG = open('/workspace/quantum/theta_opt.log', 'a', buffering=1)
t0 = time.time()


def rebuild_row(wds):
    """u vector from one row of integer words via the tree chain."""
    v = np.zeros(N)
    v[0] = 1.0
    for i in range(NE):
        p, c = tree[i]
        th = np.pi * (wds[i] / 64.0)
        cs, sn = np.cos(th), np.sin(th)
        vp, vc = v[p], v[c]
        v[p] = cs * vp - sn * vc
        v[c] = sn * vp + cs * vc
    return v


def row_obj(wds, tgt):
    v = rebuild_row(wds)
    return float(np.sum((v - tgt) ** 2))


def project_row(wds0, tgt, sweeps=3):
    wds = wds0.copy()
    best = row_obj(wds, tgt)
    for _ in range(sweeps):
        any_impr = False
        for i in range(NE):
            for delta in (1, -1, 2, -2):
                cand = wds.copy()
                cand[i] = (cand[i] + delta) % 128
                o = row_obj(cand, tgt)
                if o < best - 1e-15:
                    best, wds = o, cand
                    any_impr = True
        if not any_impr:
            break
    return wds, best


def err2_of(w, u2q):
    un = u2q / np.linalg.norm(u2q, axis=2, keepdims=True)
    UU = np.einsum('rbp,rbq->rbpq', un, un)
    Xf = np.einsum('rbc,rbpq->rcpq', w, UU).reshape(R * w.shape[2], N * N)
    Dm = Xf.T @ Xf - Tf2
    return float(np.sqrt(np.sum(Dm * Dm)))


def u2q_of(words):
    ua = reconstruct_u_vectors(words / 64.0, tree)[N:]
    return ua.reshape(R, B, N)


# init words from exact backward-pass encode of target
from encode_c44 import encode
words = np.concatenate([aw_ared[:N], encode(u_target)], 0)

e0 = err2_of(w, u2q_of(words))
print(f'{time.strftime("%H:%M:%S")} init err2={e0:.6f} (rounded encode)', file=LOG, flush=True)

for cyc in range(30):
    # stage 1: per-row projection
    tot = 0.0
    for k in range(R * B):
        wds, o = project_row(words[N + k], u_target[k], sweeps=2)
        words[N + k] = wds
        tot += o
    u2q = u2q_of(words)
    e1 = err2_of(w, u2q)
    print(f'{time.strftime("%H:%M:%S")} cyc{cyc} stage1: rowsq={tot:.4f} err2={e1:.6f} ({time.time()-t0:.0f}s)',
          file=LOG, flush=True)
    # stage 2: w refit
    un = u2q / np.linalg.norm(u2q, axis=2, keepdims=True)
    UU = np.einsum('rbp,rbq->rbpq', un, un)

    def w_fg(x):
        ww = x.reshape(R, B, w.shape[2])
        Xf = np.einsum('rbc,rbpq->rcpq', ww, UU).reshape(R * w.shape[2], N * N)
        Dm = Xf.T @ Xf - Tf2
        f = 0.5 * float(np.sum(Dm * Dm))
        G = (2.0 * (Xf @ (Dm + Dm.T))).reshape(R, w.shape[2], N, N)
        return f, np.ascontiguousarray(np.einsum('rcpq,rbpq->rbc', G, UU).ravel())

    rw = minimize(w_fg, w.ravel(), jac=True, method='L-BFGS-B',
                  options={'maxiter': 250, 'maxcor': 20, 'maxls': 30, 'ftol': 1e-18, 'gtol': 0})
    w = rw.x.reshape(w.shape)
    e2 = err2_of(w, u2q)
    print(f'{time.strftime("%H:%M:%S")} cyc{cyc} stage2: w-refit err2={e2:.6f} nit={rw.nit} ({time.time()-t0:.0f}s)',
          file=LOG, flush=True)
    np.savez('/workspace/quantum/theta_ckpt.npz', words=words, w=w, err2=e2)
    if e2 < 0.0190:
        print(f'GATE REACHED err2={e2:.6f}', file=LOG, flush=True)
        break
