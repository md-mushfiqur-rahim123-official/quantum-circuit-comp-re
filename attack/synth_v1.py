"""v1 own-loader synthesizer: DIFFERENTIAL degree-2 loaders (official contract).

Official harness: before circuit k (k>=1) the word registers hold batch k-1;
circuit k must transform them into batch k; reverse traversal restores batch
k-1 (automatic: CX/X/CCX/del_and are self-inverse pairs). Word registers are
NEVER reset (R on nonzero = phase flip = rejection).

Construction per circuit k:
  delta = W_k XOR W_{k-1} per word bit (degree-2 GF(2) poly of the 11 sel bits).
  - constant term -> X(word)
  - linear term   -> CX(sel_i, word)          [free]
  - quadratic term-> init_and(sel_i,sel_j,aux) [1 CCX], CX(aux,word), del_and [0 CCX]

Usage: ./.venv/bin/python synth_v1.py /tmp/ours1
"""
import sys, os, itertools
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import kickmix as km
import numpy as np

NSEL = 11
BROT = 7
J = 5
NCIRC = 15
NVEC = 1219
OUTDIR = sys.argv[1] if len(sys.argv) > 1 else '/tmp/ours1'
os.makedirs(OUTDIR, exist_ok=True)
rng = np.random.default_rng(7)
PAIRS = list(itertools.combinations(range(NSEL), 2))

addrs = np.arange(NVEC, dtype=np.int64)
S = ((addrs[:, None] >> np.arange(NSEL)[None, :]) & 1).astype(np.uint8)
FEATS = np.concatenate(
    [np.ones((NVEC, 1), np.uint8), S]
    + [(S[:, i] & S[:, j])[:, None] for i, j in PAIRS],
    axis=1,
)  # (1219, 67)
NMONO = FEATS.shape[1]


def gf2_solve(y):
    """min-support-ish solve FEATS x = y over GF(2) (row reduction)."""
    A = np.concatenate([FEATS, y[:, None]], 1).astype(np.uint8) % 2
    m, ncols = A.shape
    row, piv = 0, []
    for col in range(ncols - 1):
        selr = next((r for r in range(row, m) if A[r, col]), None)
        if selr is None:
            continue
        A[[row, selr]] = A[[selr, row]]
        for r in range(m):
            if r != row and A[r, col]:
                A[r] ^= A[row]
        piv.append(col)
        row += 1
    part = A[:, -1].copy()
    if np.any(part[row:]):
        return None
    x = np.zeros(ncols - 1, np.uint8)
    for ri, col in enumerate(piv):
        x[col] = part[ri]
    return x


def rand_word_bits():
    """(NVEC, J*BROT) degree-2 GF(2) random table."""
    bits = np.zeros((NVEC, J * BROT), np.uint8)
    for c in range(J * BROT):
        c0 = rng.integers(0, 2)
        c1 = rng.integers(0, 2, NSEL)
        c2 = np.triu(rng.integers(0, 2, (NSEL, NSEL)), 1)
        y = c0 ^ ((S @ c1) % 2) ^ (np.einsum('vi,vj,ij->v', S, S, c2) % 2)
        bits[:, c] = (y % 2).astype(np.uint8)
    return bits


def synth(k, target_bits, prev_bits):
    b = km.CircuitBuilder()
    sel = b.create_quantum_register(NSEL, name='selection')
    words = [b.create_quantum_register(BROT, name=f'word_{j}') for j in range(J)]
    delta = target_bits ^ prev_bits
    coefs, mono_used = {}, np.zeros(NMONO, bool)
    for c in range(J * BROT):
        x = gf2_solve(delta[:, c])
        assert x is not None, f'k={k} bit {c} not degree-2'
        coefs[c] = x
        mono_used |= x.astype(bool)
    aux = {}
    for i in range(NSEL + 1, NMONO):
        if not mono_used[i]:
            continue
        i0, i1 = PAIRS[i - NSEL - 1]
        a = b.alloc_qubits(1)[0]
        b.init_and(sel[i0], sel[i1], a)
        aux[i] = a
    for c in range(J * BROT):
        t = words[c // BROT][c % BROT]
        x = coefs[c]
        if x[0]:
            b.x(t)
        for i in range(1, NSEL + 1):
            if x[i]:
                b.cx(sel[i - 1], t)
        for i in range(NSEL + 1, NMONO):
            if x[i]:
                b.cx(aux[i], t)
    for i, a in aux.items():
        i0, i1 = PAIRS[i - NSEL - 1]
        b.del_and(sel[i0], sel[i1], a)
        b.free(km.array([a]))
    return b.finish_circuit()


def main():
    prev = np.zeros((NVEC, J * BROT), np.uint8)
    tables, ccxs = [], []
    for k in range(NCIRC):
        tgt = rand_word_bits()
        c = synth(k, tgt, prev)
        c.to_file(f'{OUTDIR}/angle_k_{k}.kmb')
        nccx = sum(1 for l in str(c).splitlines() if l.startswith('CCX'))
        ccxs.append(nccx)
        prev = tgt
        w = np.zeros((NVEC, J), np.int64)
        for j in range(J):
            for t in range(BROT):
                w[:, j] |= tgt[:, j * BROT + t].astype(np.int64) << t
        tables.append(w)
        print(f'k={k:2d} CCX={nccx} qubits={c.num_qubits}', flush=True)
    np.save(f'{OUTDIR}/angle_words.npy', np.concatenate(tables, axis=1))
    print('total CCX:', sum(ccxs), 'vs areeb 3220')


if __name__ == '__main__':
    main()
