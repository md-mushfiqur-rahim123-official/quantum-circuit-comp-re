#!/usr/bin/env python3
"""Classical Peterson-cascade + Forney decoder for the DQI benchmark conventions.

Syndromes (verifier convention): S_i = sum_j e_j * alpha^((i+1)j), i=0..n-1.
Locator sigma(x) = sum sigma_i x^i, sigma_0 = 1, roots at x = alpha^{-j*}.
Newton recurrence: for k >= nu:  S_k = sum_{i=1..nu} sigma_i * S_{k-i}.

Cascade: try nu=3 (Hankel 3x3), nu=2, nu=1, selected by det != 0 conditions.
Forney: omega = (sigma * S) mod x^n; e_{j*} = omega(alpha^{-j*}) / sigma'(alpha^{-j*})
        for roots of sigma; 0 elsewhere.

This file is the correctness oracle for the quantum build (stage tests compare against it).
"""
import numpy as np


class GF:
    def __init__(self, degree):
        self.degree = degree
        self.q = 1 << degree
        # find primitive polynomial of given degree
        self.modulus, self.alpha = self._primitive(degree)
        self.order = self.q - 1
        self.exp = [1]
        for _ in range(self.order - 1):
            self.exp.append(self.mul(self.exp[-1], self.alpha))
        self.log = [0] * self.q
        for i, e in enumerate(self.exp):
            self.log[e] = i

    def _primitive(self, degree):
        # default: use kickmix's convention via GF2Field
        import kickmix as km
        gf = km.GF2Field(degree)
        return gf.modulus, gf.primitive_element

    def mul(self, a, b):
        r = 0
        a_cur = a
        for i in range(self.degree):
            if (b >> i) & 1:
                r ^= a_cur
            a_cur <<= 1
            if (a_cur >> self.degree) & 1:
                a_cur ^= self.modulus
        return r

    def inv(self, a):
        if a == 0:
            return 0
        return self.exp[(self.order - self.log[a]) % self.order]

    def poly_eval(self, coeffs, x):
        # coeffs little-endian; evaluation via log table (x != 0) or direct
        if x == 0:
            return coeffs[0]
        lx = self.log[x]
        r = 0
        for i, c in enumerate(coeffs):
            if c:
                r ^= self.exp[(self.log[c] + i * lx) % self.order]
        return r

    def poly_deriv(self, coeffs):
        # formal derivative over char 2: only odd i survive, x^{i-1}
        return [coeffs[i] if i % 2 == 1 else 0 for i in range(1, len(coeffs))]


def solve_hankel(gf, S, nu):
    """Solve sum_{i=1..nu} sigma_i S_{k-i} = S_k for k = nu..n-1 (least n-nu eqs, nu unknowns).
    Returns sigma_1..sigma_nu or None if singular."""
    n = len(S)
    # equations k = nu .. n-1
    rows = []
    for k in range(nu, n):
        rows.append(([S[k - i] for i in range(1, nu + 1)], S[k]))
    # Gaussian elimination over GF(2^deg)
    m = [r[0][:] + [r[1]] for r in rows]
    ncols = nu
    piv_cols = []
    r = 0
    for c in range(ncols):
        piv = None
        for rr in range(r, len(m)):
            if m[rr][c] != 0:
                piv = rr
                break
        if piv is None:
            return None  # singular
        m[r], m[piv] = m[piv], m[r]
        inv_p = gf.inv(m[r][c])
        m[r] = [gf.mul(x, inv_p) for x in m[r]]
        for rr in range(len(m)):
            if rr != r and m[rr][c] != 0:
                f = m[rr][c]
                m[rr] = [a ^ gf.mul(f, b) for a, b in zip(m[rr], m[r])]
        piv_cols.append(c)
        r += 1
    # consistency
    for rr in range(r, len(m)):
        if all(x == 0 for x in m[rr][:ncols]) and m[rr][ncols] != 0:
            return None
    sigma = [0] * nu
    for idx, c in enumerate(piv_cols):
        sigma[c] = m[idx][ncols]
    return sigma


def decode(gf, S, m, n):
    """Returns dict position->value of the decoded error (empty if k=0)."""
    # find nu: largest with nonzero det (equivalently: solve cascade)
    l = n // 2
    sigma = None
    nu_used = 0
    for nu in range(min(l, n - 1), 0, -1):
        sig = solve_hankel(gf, S, nu)
        if sig is not None:
            # check FULL consistency: recurrence must hold for ALL k = nu..n-1
            ok = all(S[k] == reduce_sigma(gf, sig, S, k) for k in range(nu, n))
            # also need: poly has nu distinct roots in the right range and omega consistent;
            # the verifier only draws consistent syndromes, so recurrence suffices there.
            if ok:
                sigma = [1] + sig
                nu_used = nu
                break
    if sigma is None:
        sigma = [1]
        nu_used = 0
    # omega = (sigma * S) mod x^n
    omega = [0] * n
    for k in range(n):
        acc = 0
        for a in range(min(len(sigma) - 1, k) + 1):
            acc ^= gf.mul(sigma[a], S[k - a])
        omega[k] = acc
    # sigma' (formal derivative, char 2: odd i survive)
    deriv = [sigma[i] if i % 2 == 1 else 0 for i in range(1, len(sigma))]
    err = {}
    for j in range(m):
        x = gf.exp[j % gf.order]  # alpha^{-j} = alpha^{order-j}; j=0 -> 1
        xinv = gf.exp[(gf.order - j) % gf.order]
        s_val = gf.poly_eval(sigma, xinv)
        if s_val != 0:
            continue  # not a root -> no error here
        sp_val = gf.poly_eval(deriv, xinv) if deriv else 0
        w_val = gf.poly_eval(omega, xinv)
        if sp_val == 0:
            continue  # degenerate; shouldn't happen for valid words
        val = gf.mul(w_val, gf.inv(sp_val))
        if val != 0:
            err[j] = val
    return err


def reduce_sigma(gf, sig, S, k):
    acc = 0
    for i in range(1, len(sig) + 1):
        if k - i >= 0:
            acc ^= gf.mul(sig[i - 1], S[k - i])
    return acc


def main():
    import kickmix as km
    for degree, n, m in [(2, 2, 3), (5, 6, 31), (6, 10, 63), (7, 14, 127)]:
        gf = GF(degree)
        rng = np.random.default_rng(7)
        l = n // 2
        fails = 0
        for trial in range(300):
            k = int(rng.integers(0, l + 1))
            pos = rng.choice(m, size=k, replace=False)
            vals = rng.integers(1, gf.q, size=k)
            err = {int(p): int(v) for p, v in zip(pos, vals)}
            S = [0] * n
            for j, v in err.items():
                for i in range(n):
                    S[i] ^= gf.mul(v, gf.exp[((i + 1) * j) % gf.order])
            dec = decode(gf, S, m, n)
            if dec != err:
                fails += 1
                if fails <= 2:
                    print(f'  MISMATCH deg={degree} k={k}: true={err} dec={dec} S={S}')
        print(f'degree={degree} n={n} m={m}: {300 - fails}/300 decoded exactly')


if __name__ == '__main__':
    main()
