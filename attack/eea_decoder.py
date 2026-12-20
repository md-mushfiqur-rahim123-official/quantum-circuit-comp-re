#!/usr/bin/env python3
"""Classical EEA decoder (v3 core reference) — cross-validates against classical_decoder.decode.

Key equation via extended Euclid on (x^n, S(x)): stop when deg(r) < n/2.
  sigma = v_i (normalized to sigma_0 = 1), omega = r_i (up to same scalar).
Cost model: mul = 63T (ixor dirty accumulate), inverse = 315T, mul-by-const = free.
"""
import random
import sys

sys.path.insert(0, '/workspace/quantum/comp/kickmix')
from classical_decoder import GF, decode


def poly_deg(p):
    d = len(p) - 1
    while d >= 0 and p[d] == 0:
        d -= 1
    return d


def poly_mul(a, b, gf, cap=None):
    out = [0] * (len(a) + len(b) - 1)
    for i, ai in enumerate(a):
        if ai:
            for j, bj in enumerate(b):
                if bj:
                    out[i + j] ^= gf.mul(ai, bj)
    if cap is not None:
        del out[cap:]
    return out


def eea_key_equation(gf, S, n, counts=None):
    """EEA on (x^n, S(x)). Returns (sigma normalized, omega) with deg(omega) < n/2 <= deg(sigma)."""
    def cnt(k):
        if counts is not None:
            counts[k] = counts.get(k, 0) + 1

    r_prev, r_cur = [0] * n + [1], list(S)          # r_prev = x^n, r_cur = S
    u_prev, u_cur = [0], [1]                        # v-coeffs (sigma candidates)
    # Sugiyama stop: deg(r) < n/2 (corrects t <= n/2 = verifier max_errors).
    while poly_deg(r_cur) >= (n + 1) // 2:
        drc = poly_deg(r_cur)
        if drc == -1:
            break
        # full polynomial division: r_prev = q * r_cur + r_next
        r_next = list(r_prev)
        q_terms = {}
        for s in range(poly_deg(r_prev) - drc, -1, -1):
            lead = r_next[s + drc]
            if lead:
                inv_lead = gf.inv(r_cur[drc])
                cnt('inv')
                qv = gf.mul(lead, inv_lead)
                cnt('mul')
                q_terms[s] = qv
                for i in range(drc + 1):
                    if r_cur[i]:
                        r_next[s + i] ^= gf.mul(qv, r_cur[i])
                        cnt('mul')
        # u_next = u_prev - q * u_cur
        u_next = list(u_prev)
        for s, qv in q_terms.items():
            for i, uv in enumerate(u_cur):
                if uv:
                    if s + i >= len(u_next):
                        u_next.extend([0] * (s + i + 1 - len(u_next)))
                    u_next[s + i] ^= gf.mul(qv, uv)
                    cnt('mul')
        r_prev, r_cur = r_cur, r_next
        u_prev, u_cur = u_cur, u_next
        if poly_deg(r_cur) < (n + 1) // 2:
            break
    # sigma = u_cur normalized so constant coef == 1
    if poly_deg(r_cur) == -1:
        return [1], [0] * n
    sigma = list(u_cur)
    omega = list(r_cur)
    c0 = sigma[0] if len(sigma) > 0 else 0
    if c0 == 0:
        return [1], [0] * n
    inv_c0 = gf.inv(c0)
    cnt('mul')
    sigma = [gf.mul(c, inv_c0) for c in sigma]
    omega = [gf.mul(c, inv_c0) for c in omega]
    return sigma, omega


def eea_decode(gf, S, m, n, counts=None):
    sigma, omega = eea_key_equation(gf, S, n, counts)
    deriv = [sigma[i] if i % 2 == 1 else 0 for i in range(1, len(sigma))]
    err = {}
    for j in range(m):
        xinv = gf.exp[(gf.order - j) % gf.order]
        s_val = gf.poly_eval(sigma, xinv)
        if s_val != 0:
            continue
        sp_val = gf.poly_eval(deriv, xinv) if deriv else 0
        w_val = gf.poly_eval(omega, xinv)
        if sp_val == 0:
            continue
        val = gf.mul(w_val, gf.inv(sp_val))
        if val != 0:
            err[j] = val
    return err


def sample_shot(gf, rng, m, n, t):
    pos = rng.sample(range(m), t)
    vals = [rng.randint(1, gf.q - 2) for _ in range(t)]
    S = [0] * n
    for j, v in zip(pos, vals):
        for i in range(n):
            S[i] ^= gf.mul(v, gf.exp[((i + 1) * j) % gf.order])
    return pos, vals, S


def main():
    rng = random.Random(7)
    for (m, n, degree) in [(31, 6, 5), (63, 10, 6), (127, 14, 7)]:
        gf = GF(degree)
        ok = 0
        fails = []
        costs = {'mul': 0, 'inv': 0}
        for trial in range(40):
            t = rng.randint(0, n // 2)
            pos, vals, S = sample_shot(gf, rng, m, n, t)
            ref = decode(gf, S, m, n)
            ours = eea_decode(gf, S, m, n, costs)
            ref_n = {j: ref.get(j, 0) for j in range(m)}
            our_n = {j: ours.get(j, 0) for j in range(m)}
            if ref_n == our_n:
                ok += 1
            else:
                fails.append((trial, t, ref, ours))
        total = costs['mul'] * 63 + costs['inv'] * 315
        print(f'({m},{n},{degree}): EEA vs Peterson {ok}/40 exact | cost/trial ~ {total // 40}T '
              f'(mul={costs["mul"] // 40}, inv={costs["inv"] // 40})')
        for f in fails[:2]:
            print('  FAIL sample:', f)


if __name__ == '__main__':
    main()
