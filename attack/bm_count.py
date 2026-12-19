"""Classical BM op-count study for (4095,70,12) — can OUR decoder beat areeb's ~4,954 muls / 318,871 T?
Cost model (machine-measured on kickmix): data-mul=63T, inverse=315T, mul-by-constant=0T (CX),
Frobenius square=0T, add/XOR=0T, NOR zero-test=~11 CCX per 12-bit value, CZ phase=0T.
"""
import sys, numpy as np
sys.path.insert(0, '/workspace/quantum/attack')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
from classical_decoder import GF

M, N, DEG = 4095, 70, 12
gf = GF(DEG)
order = gf.order
ALPHA = gf.alpha

def gmul(a, b): return gf.mul(a, b)
def ginv(a): return gf.inv(a) if hasattr(gf, 'inv') else gf.exp[(order - gf.log[a]) % order]
def gsq(a):  # Frobenius: x -> x^2, free in reversible (linear map)
    return gf.exp[(2 * gf.log[a]) % order] if a else 0

LOG = np.array(gf.log); ANTILOG = np.array(gf.exp)

def sample_shot(rng, t):
    pos = rng.choice(M, size=t, replace=False)
    vals = rng.integers(1, (1 << DEG) - 1, size=t, endpoint=True)
    S = np.zeros(N, dtype=np.int64)
    rows = np.arange(1, N + 1)[:, None]
    exps = (LOG[vals][None, :] + rows * pos[None, :]) % order
    S = np.bitwise_xor.reduce(ANTILOG[exps], axis=1)
    return pos, vals, S

def berlekamp_massey(S, counts):
    """Standard BM over GF(2^12). Counts data-muls (63T) and inverses (315T).
    mul-by-constant free; add free."""
    C = [1] + [0] * N   # connection poly coeffs C[0..N]
    B = [1] + [0] * N
    L, m = 0, 1
    b = 1               # previous discrepancy (field elem)
    for i in range(N):
        # discrepancy: delta = S_i + sum_{j=1..L} C_j * S_{i-j}
        delta = S[i]
        for j in range(1, L + 1):
            if C[j] and S[i - j]:
                delta ^= gmul(C[j], S[i - j]); counts['mul'] += 1
        if delta == 0:
            m += 1
        elif 2 * L <= i:
            # C_new = C - (delta/b) x^m B
            coef = gmul(delta, ginv(b)); counts['inv'] += 1
            old = C[:]
            for j in range(0, N - m + 1):
                if B[j]:
                    C[j + m] ^= gmul(coef, B[j]); counts['mul'] += 1
            L = i + 1 - L
            B = old; m = 1; b = delta
        else:
            coef = gmul(delta, ginv(b)); counts['inv'] += 1
            for j in range(0, N - m + 1):
                if B[j]:
                    C[j + m] ^= gmul(coef, B[j]); counts['mul'] += 1
            m += 1
    lam = C[:L + 1]
    return lam, L

def find_roots(lam, counts):
    """Chien sweep over positions x = alpha^{-j}, j=0..M-1, incremental (constant muls = 0T).
    Returns root positions."""
    nu = len(lam) - 1
    state = list(lam)                      # running lam_c * x^c
    step = [gf.exp[(-c) % order] for c in range(nu + 1)]  # x->x*alpha^{-1} per position
    roots = []
    for j in range(M):
        v = 0
        for c in range(1, nu + 1):
            v ^= state[c]
        if v == lam[0]:
            roots.append(j)
        for c in range(1, nu + 1):
            state[c] = gmul(state[c], step[c]); counts['const_mul'] += 1  # FREE
    return roots

def forney(lam, roots, S, counts):
    """Error values e_j = omega(x)/lam'(x) at root x=alpha^{-j}.
    omega(x) = S(x)*lam(x) mod x^nu  (standard Forney with S_1..S_nu).
    Derivative lam' (formal) over GF(2^12): only even-degree coeff? in char 2,
    d/dx x^c = c*x^(c-1) -> only odd c survive (c mod 2 == 1 gives x^{c-1}).
    Costs: omega eval + lam' eval per root = constant muls (free) + lam'-inverse (315T) + mul (63T)."""
    nu = len(lam) - 1
    # omega = S(x)*lam(x) mod x^nu, S(x)=sum s_k x^{k-1}  (convolution)
    om = [0] * nu
    for i in range(nu):
        if S[i] == 0: continue
        for c in range(nu):
            if lam[c]:
                om[i + c - nu + 1 if False else 0] = om[0]  # placeholder
                break
    om = [0] * (2 * nu)
    for i in range(nu):
        if S[i] == 0: continue
        for c in range(nu + 1):
            if lam[c]:
                om[i + c] ^= gmul(S[i], lam[c]); counts['mul'] += 1
    om = om[:nu]
    # lam' coeffs: lam'[k] = lam[k+1] if (k+1) odd else 0  (char 2)
    lamd = [lam[k + 1] if (k + 1) % 2 == 1 else 0 for k in range(nu)]
    vals = {}
    for j in roots:
        x = gf.exp[(-j) % order]
        # Horner with constant powers of x = free (mul by constant)
        ov = 0
        for c in range(nu - 1, -1, -1):
            if om[c]: ov ^= gmul(om[c], gf.exp[(c * (-j)) % order]); counts['const_mul'] += 1
        dv = 0
        for k in range(nu):
            if lamd[k]: dv ^= gmul(lamd[k], gf.exp[(k * (-j)) % order]); counts['const_mul'] += 1
        e = gmul(ov, ginv(dv)); counts['inv'] += 1; counts['mul'] += 1
        vals[j] = e
    return vals

def run(trials=40, seed=7):
    rng = np.random.default_rng(seed)
    tot = {'mul': 0, 'inv': 0, 'const_mul': 0}
    ok = 0
    for _ in range(trials):
        t = int(rng.integers(25, 36))
        pos, vals, S = sample_shot(rng, t)
        c = {'mul': 0, 'inv': 0, 'const_mul': 0}
        lam, L = berlekamp_massey(S, c)
        roots = find_roots(lam, c)
        v = forney(lam, roots, S, c)
        got = sorted(v.keys()); exp = sorted(int(p) for p in pos)
        true_vals = {int(pp): int(vv) for pp, vv in zip(pos, vals)}
        if got == exp and all(v[j] == true_vals[j] for j in got):
            ok += 1
        for k in tot: tot[k] += c[k]
    T = tot['mul'] * 63 + tot['inv'] * 315
    print(f"trials={trials} exact-decode={ok}/{trials}")
    print(f"avg/trial: mul={tot['mul']/trials:.0f} (63T) inv={tot['inv']/trials:.0f} (315T) const_mul={tot['const_mul']/trials:.0f} (0T)")
    print(f"T/trial (BM+Chien+Forney) = {T/trials:.0f}   | areeb total = 318,871 | our budget < 309,000")
    print(f"  -> Chien zero-test add-on: 4095 pos x ~11 CCX = {4095*11} CCX (if 1 poly; x2 if omega also tested)")
    return T / trials

if __name__ == '__main__':
    run()
