"""Fold-rewiring engine v0 (k0): areeb skeleton + our folds = any span table.

Steps:
1. Parse k0 ops. 2. Symbolic replay up to first HMR; record wire vectors,
flag any CCX control that is a word qubit (word-dependence check).
3. Solve target 35 bit-columns over span{wire vectors, 1}.
4. Emit: original ops minus word-directed CX/X, then our folds, then the
uncompute tail verbatim.
"""
import sys
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import kickmix as km
import numpy as np
from dfthcsos.scoreinfra.circuits import register_layout

NV = 1219
c0 = km.Circuit.from_file('/tmp/v86x/dfthcsos/angle_k_0.kmb')
lay = register_layout([c0])
SEL = {int(str(q)[1:]) for q in lay.selection}
WORDS = [int(str(q)[1:]) for w in lay.words for q in w]
WSET = set(WORDS)

lines = str(c0).splitlines()
ops = []
for ln in lines:
    p = ln.split()
    if not p:
        continue
    ops.append(p)

def qid(tok):
    return int(tok[1:]) if tok.startswith('q') else None

# insertion point: first HMR
hmr_idx = next(i for i, p in enumerate(ops) if p[0] == 'HMR')
V = np.zeros((c0.num_qubits, NV), np.uint8)
addrs = np.arange(NV, dtype=np.int64)
for i, q in enumerate(sorted(SEL)):
    V[i] = (addrs >> i) & 1
SEL_ORDER = sorted(SEL)
word_dependent = False
for p in ops[:hmr_idx]:
    if p[0] == 'CX':
        a, b = qid(p[1]), qid(p[2])
        V[b] ^= V[a]
    elif p[0] == 'X':
        V[qid(p[1])] ^= 1
    elif p[0] == 'CCX':
        a, b, t = qid(p[1]), qid(p[2]), qid(p[3])
        if a in WSET or b in WSET:
            word_dependent = True
        V[t] ^= V[a] & V[b]
    elif p[0] == 'R':
        V[qid(p[1])] = 0
print('word-dependent CCX found:', word_dependent)
print('HMR at op', hmr_idx, 'of', len(ops))

# span from nonzero wire vectors at insertion point
wires = [q for q in range(c0.num_qubits) if q not in WSET and V[q].any()]
P = np.array([V[q] for q in wires] + [np.ones(NV, np.uint8)], np.uint8)
print('span candidates:', P.shape[0])

d = np.load('/tmp/v86_dfthcsos.npz', allow_pickle=True)
aw = d['angle_words'][:, :5].astype(np.uint8)
T = np.concatenate([((aw >> t) & 1) for t in range(7)], axis=1).T.astype(np.uint8)  # (35,1219)

def gf2_solve_cols(P, T):
    """solve P^T c = t for each target row t. Returns coef matrix (35, len(P))."""
    n = P.shape[0]
    A = np.concatenate([P, T], 0).astype(np.uint8)  # rows
    # column reduction: treat each of 1219 bit positions; we need rank & consistency
    m = A.shape[0]
    row = 0
    piv = []
    Ac = A.T.copy()  # (1219, m+35) reduce over targets as columns
    for col in range(n):
        selr = next((r for r in range(row, Ac.shape[0]) if Ac[r, col]), None)
        if selr is None:
            continue
        Ac[[row, selr]] = Ac[[selr, row]]
        hits = np.where(Ac[:, col])[0]
        hits = hits[hits != row]
        if len(hits):
            Ac[hits] ^= Ac[row]
        piv.append(col)
        row += 1
    resid = Ac[row:, n:]
    ok = not resid.any()
    coefs = np.zeros((35, n), np.uint8)
    if ok:
        for ci in range(35):
            x = np.zeros(n, np.uint8)
            col = n + ci
            for ri, pc in enumerate(piv):
                x[pc] = Ac[ri, col]
            coefs[ci] = x
    return ok, coefs, len(piv)

ok, coefs, rank = gf2_solve_cols(P, T)
print('span solve ok:', ok, 'rank:', rank)
np.save('/tmp/rewire_coefs.npy', coefs)
np.save('/tmp/rewire_wires.npy', np.array(wires))
