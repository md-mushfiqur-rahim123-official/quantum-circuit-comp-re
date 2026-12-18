"""Fold-rewiring emitter v1 (k0): areeb ops verbatim, folds replaced by ours.

Accumulated-increment trick: for CCX into wire w holding w_prev:
  CX(w,bit) before + CX(w,bit) after  =>  bit ^= w_prev ^ (w_prev^m) = m.
Fresh target: single CX after. Sel features: CX(sel,bit) at first fold. Const: X.
"""
import sys
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import kickmix as km
import numpy as np
from dfthcsos.scoreinfra.circuits import register_layout

NV = 1219
c0 = km.Circuit.from_file('/tmp/v86x/dfthcsos/angle_k_0.kmb')
lay = register_layout([c0])
SEL = sorted(int(str(q)[1:]) for q in lay.selection)
WORDS = [int(str(q)[1:]) for w in lay.words for q in w]
WSET = set(WORDS)
ops = [l.split() for l in str(c0).splitlines() if l.strip()]
def qid(t): return int(t[1:]) if t.startswith('q') else None

V = np.zeros((c0.num_qubits, NV), np.uint8)
addrs = np.arange(NV, dtype=np.int64)
for i, q in enumerate(SEL): V[q] = (addrs >> i) & 1
d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
aw = d['angle_words'][:, :5].astype(np.uint8)
T = np.concatenate([((aw >> t) & 1) for t in range(7)], axis=1).T.astype(np.uint8)

# ---- pass 1: value replay, record per-CCX (target, before_value) ----
ccxinfo = []
for p in ops:
    if p[0] == 'CX':
        a, b = qid(p[1]), qid(p[2]); V[b] ^= V[a]
    elif p[0] == 'X':
        V[qid(p[1])] ^= 1
    elif p[0] == 'CCX':
        a, b, t = qid(p[1]), qid(p[2]), qid(p[3])
        inc = V[a] & V[b]
        ccxinfo.append((t, V[t].copy(), inc, t in WSET))
        V[t] ^= inc
    elif p[0] in ('R', 'HMR'):
        V[qid(p[1])] = 0
print('CCXs replayed:', len(ccxinfo))

# ---- pass 2: solve T over span{increments, sel, 1} ----
mons = [inc for (t, before, inc, isw) in ccxinfo if not isw]
fixed = np.zeros((35, NV), np.uint8)
for (t, before, inc, isw) in ccxinfo:
    if isw and t in WORDS:
        fixed[WORDS.index(t)] ^= inc
import itertools
QUADS = [(i, j) for i, j in itertools.combinations(range(11), 2)]
quadvecs = [V[SEL[i]] & V[SEL[j]] for i, j in QUADS]
P = np.array(mons + [V[q] for q in SEL] + quadvecs + [np.ones(NV, np.uint8)], np.uint8)
n = P.shape[0]
A = np.concatenate([P, T ^ fixed], 0).T.copy().astype(np.uint8)
row = 0; piv = []
for col in range(n):
    selr = next((r for r in range(row, A.shape[0]) if A[r, col]), None)
    if selr is None: continue
    A[[row, selr]] = A[[selr, row]]
    hits = np.where(A[:, col])[0]; hits = hits[hits != row]
    if len(hits): A[hits] ^= A[row]
    piv.append(col); row += 1
assert not A[row:, n:].any(), 'not in span'
C = np.zeros((35, n), np.uint8)
for ci in range(35):
    for ri, pc in enumerate(piv): C[ci, pc] = A[ri, n + ci]
mono_sup = C[:, :len(mons)].sum(axis=0)
print('mono support used:', int(mono_sup.sum()))

# ---- pass 3: emit ----
aux_idx = [i for i, (t, b2, i2, isw) in enumerate(ccxinfo) if not isw]
out = []
ci_ptr = 0
for p in ops:
    op = p[0]
    if op in ('REGISTER', 'APPEND_TO_REGISTER'):
        out.append(' '.join(p)); continue
    if op == 'CX' and qid(p[2]) in WSET:
        continue  # drop his fold
    if op == 'X' and qid(p[1]) in WSET:
        continue  # drop his const fold
    if op == 'CCX':
        t, before, incj, isw = ccxinfo[ci_ptr]; ci_ptr += 1
        if isw:
            out.append(' '.join(p)); continue
        j = aux_idx[ci_ptr - 1]
        # pre-folds for accumulated targets (bits needing m_j)
        need = np.where(C[:, j])[0]
        if len(need) and before.any():
            for b in need:
                out.append(f'CX q{t} q{WORDS[b]}')
        out.append(' '.join(p))
        if len(need):
            for b in need:
                out.append(f'CX q{t} q{WORDS[b]}')
        continue
    out.append(' '.join(p))
# sel + const folds appended before first HMR later; do now: insert before first HMR in out
h = next(i for i, l in enumerate(out) if l.startswith('HMR'))
extra = []
quad_wires = {}
for b in range(35):
    if C[b, len(mons) + len(SEL)]:  # const
        extra.append(f'X q{WORDS[b]}')
    for si, q in enumerate(SEL):
        if C[b, len(mons) + si]:
            extra.append(f'CX q{q} q{WORDS[b]}')
    for qi, (i, j) in enumerate(QUADS):
        if C[b, len(mons) + 11 + qi]:
            if qi not in quad_wires:
                quad_wires[qi] = 200 + len(quad_wires)
            extra.append(f'CX q{quad_wires[qi]} q{WORDS[b]}')
# quad wires are not real qubits - patch: allocate via append before? use direct CCX with sel
fix = []
for qi, (i, j) in sorted(quad_wires.items()):
    fix.append(f'R q{quad_wires[qi]}')
    fix.append(f'CCX q{SEL[i]} q{SEL[j]} q{quad_wires[qi]}')
extra = fix + extra
cleanup = []
for qi in sorted(quad_wires.items()):
    cleanup.append(f'HMR q{quad_wires[qi]} b250')
    cleanup.append(f'CZ q{SEL[quad_wires[qi] and 0 or 0]} q0 if b250')
out = out[:h] + extra + cleanup + out[h:]
open('/tmp/rewire_k0.kmb.txt', 'w').write('\n'.join(out) + '\n')
print('emitted ops:', len(out))
import subprocess
r = subprocess.run(['./.venv/bin/python', '-c', '''
import sys; sys.path[:0]=["/workspace/quantum/comp/kickmix","/workspace/quantum/comp/verifiers"]
import kickmix as km
c = km.Circuit.from_file("/tmp/rewire_k0.kmb.txt")
c.to_file("/tmp/rewire_k0.kmb")
print("parsed ok, qubits", c.num_qubits)
'''], cwd='/workspace/quantum', capture_output=True, text=True)
print(r.stdout, r.stderr[-300:] if r.stderr else '')
