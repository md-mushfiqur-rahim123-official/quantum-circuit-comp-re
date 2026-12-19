#!/usr/bin/env python3
"""Our OWN DQI decoder v0.2 — branchless Peterson cascade + Forney, for nu_max <= 3.

Discipline:
  * var-var multiply: init_gf2_mul -> CX-copy -> del_gf2_mul (uncompute FREE), transient reg.
  * accumulators (dets, sigma, omega): cleared by re-application (costs the init CCX again).
  * S registers never touched. Phase via CZ / gf2_phase_by_product (NOT toffoli-like).
Usage: PYTHONPATH=comp/kickmix python attack/our_decoder_v2.py [m] [n] [degree]
"""
import sys

sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import kickmix as km


class Dec:
    def __init__(self, m, n, degree):
        self.gf = km.GF2Field(degree)
        self.d = degree
        self.m = m
        self.n = n
        self.order = (1 << degree) - 1
        self.b = km.CircuitBuilder()
        self.S = [self.b.create_quantum_register(self.d, name=f'S{i}') for i in range(n)]
        self.E = [self.b.create_classical_register(self.d, name=f'E{j}') for j in range(m)]

    def alloc(self, k=1):
        return self.b.alloc_qubits(k) if k > 1 else self.b.alloc_qubits(1)

    def mul_xor(self, a, bb, dst):
        """dst ^= a*bb (transient product, free uncompute)."""
        p = self.alloc(self.d)
        self.b.init_gf2_mul(a, bb, target=p, field=self.gf)
        self.b.cx(p, dst)
        self.b.del_gf2_mul(a, bb, target=p, field=self.gf)
        self.b.free(p)

    def mul_copy_clear(self, a, bb, dst):
        """dst ^= a*bb then UNDO (dst restored) — used for clearing accumulators."""
        self.mul_xor(a, bb, dst)

    def square_xor(self, a, dst):
        """dst ^= a*a (Frobenius: GF(2)-linear, free CX network)."""
        mat = [[0] * self.d for _ in range(self.d)]
        for col in range(self.d):
            v = self.gf.mul(1 << col, 1 << col)
            for bit in range(self.d):
                if (v >> bit) & 1:
                    mat[bit][col] = 1
        for bit in range(self.d):
            for col in range(self.d):
                if mat[bit][col]:
                    self.b.cx(km.array([a[col]]), km.array([dst[bit]]))

    def mul_pair(self, a, bb, dst):
        """dst ^= a*bb; handles a is bb via linear square."""
        if list(a) == list(bb):
            self.square_xor(a, dst)
        else:
            self.mul_xor(a, bb, dst)

    def inverse(self, src, dst):
        self.b.init_gf2_inverse(src, target=dst, field=self.gf)

    def del_inverse(self, src, dst):
        self.b.del_gf2_inverse(src, target=dst, field=self.gf)

    def nz_test(self, src, q):
        """q ^= [src == 0]"""
        self.b.flip_if_equal(src, 0, target=q)


def det2x2(Q, a, b_, c, dd):
    """register := a*d ^ b*c (det of [[a,b],[c,d]])."""
    out = Q.alloc(Q.d)
    Q.mul_pair(a, dd, out)
    Q.mul_pair(b_, c, out)
    return out


def clear_det2x2(Q, a, b_, c, dd, out):
    Q.mul_pair(a, dd, out)
    Q.mul_pair(b_, c, out)


def det3x3(Q, cols):
    """cols: 3x3 register refs; returns reg := det. plan: a(ei^fh)^b(di^fg)^c(dh^eg)."""
    (a, b_, c), (dd, e, f), (g, h, i) = cols
    out = Q.alloc(Q.d)
    for outer, (t1, t2), (t3, t4) in ((a, (e, i), (f, h)), (b_, (dd, i), (f, g)), (c, (dd, h), (e, g))):
        inner = Q.alloc(Q.d)
        Q.mul_pair(t1, t2, inner)
        Q.mul_pair(t3, t4, inner)
        Q.mul_pair(outer, inner, out)
        Q.mul_pair(t1, t2, inner)
        Q.mul_pair(t3, t4, inner)
        Q.b.free(inner)
    return out


def clear_det3x3(Q, cols, out):
    (a, b_, c), (dd, e, f), (g, h, i) = cols
    for outer, (t1, t2), (t3, t4) in ((a, (e, i), (f, h)), (b_, (dd, i), (f, g)), (c, (dd, h), (e, g))):
        inner = Q.alloc(Q.d)
        Q.mul_pair(t1, t2, inner)
        Q.mul_pair(t3, t4, inner)
        Q.mul_pair(outer, inner, out)
        Q.mul_pair(t1, t2, inner)
        Q.mul_pair(t3, t4, inner)
        Q.b.free(inner)


def build_decoder(m=31, n=6, degree=5, stop_after=None, stop_pos=None, stop_mid=None, stop_uncomp_step=None):
    Q = Dec(m, n, degree)
    b, gf, d = Q.b, Q.gf, Q.d
    nu_max = min(n // 2, n - 1, 3)
    alpha = gf.primitive_element
    xinv = [gf.pow(alpha, (Q.order - j) % Q.order) for j in range(m)]

    sig = [b.alloc_qubits(d) for _ in range(nu_max)]          # selected sigma_1..sigma_nu
    sel = [b.alloc_qubits(1)[0] for _ in range(nu_max)]       # sel[nu-1] = use nu
    cands = {}

    S = Q.S
    det_list = []   # (build_args, clear_args, reg)

    if nu_max >= 3:
        cols = [[S[2], S[1], S[0]], [S[3], S[2], S[1]], [S[4], S[3], S[2]]]
        rhs = [S[3], S[4], S[5]]
        det3 = det3x3(Q, cols)
        cols31 = [[rhs[0], cols[0][1], cols[0][2]],
                  [rhs[1], cols[1][1], cols[1][2]],
                  [rhs[2], cols[2][1], cols[2][2]]]
        d31 = det3x3(Q, cols31)
        cols32 = [[cols[0][0], rhs[0], cols[0][2]],
                  [cols[1][0], rhs[1], cols[1][2]],
                  [cols[2][0], rhs[2], cols[2][2]]]
        d32 = det3x3(Q, cols32)
        cols33 = [[cols[0][0], cols[0][1], rhs[0]],
                  [cols[1][0], cols[1][1], rhs[1]],
                  [cols[2][0], cols[2][1], rhs[2]]]
        d33 = det3x3(Q, cols33)
        sig3 = [Q.alloc(d) for _ in range(3)]
        inv3 = Q.alloc(d)
        Q.inverse(det3, inv3)
        for i, dsrc in enumerate([d31, d32, d33]):
            Q.mul_xor(dsrc, inv3, sig3[i])
        Q.del_inverse(det3, inv3)
        b.free(inv3)
        cands[3] = sig3
        Q.nz_test(det3, sel[2])
        b.x(km.array([sel[2]]))
        det_list.append((('d3', cols), det3))
        det_list.append((('d3', cols31), d31))
        det_list.append((('d3', cols32), d32))
        det_list.append((('d3', cols33), d33))

    if nu_max >= 2:
        # H2 = [[S1,S0],[S2,S1]], rhs=(S2,S3): det2=S1^2^S0S2, d21=S2S1^S0S3, d22=S1S3^S2^2
        det2 = det2x2(Q, S[1], S[0], S[2], S[1])
        d21 = det2x2(Q, S[2], S[0], S[3], S[1])
        d22 = det2x2(Q, S[1], S[2], S[2], S[3])
        sig2 = [Q.alloc(d) for _ in range(2)]
        inv2 = Q.alloc(d)
        Q.inverse(det2, inv2)
        for i, dsrc in enumerate([d21, d22]):
            Q.mul_xor(dsrc, inv2, sig2[i])
        Q.del_inverse(det2, inv2)
        b.free(inv2)
        cands[2] = sig2
        Q.nz_test(det2, sel[1])
        b.x(km.array([sel[1]]))
        det_list.append((('d2', (S[1], S[0], S[2], S[1])), det2))
        det_list.append((('d2', (S[2], S[0], S[3], S[1])), d21))
        det_list.append((('d2', (S[1], S[2], S[2], S[3])), d22))

    sig1 = [Q.alloc(d)]
    b.ixor_gf2_div(S[1], S[0], target=sig1[0], field=gf)
    cands[1] = sig1
    Q.nz_test(S[0], sel[0])
    b.x(km.array([sel[0]]))

    # nz wires: [det == 0] (negated sels as positive controls; nz_test self-inverse)
    nz_wires = {}
    if nu_max >= 2:
        nz2 = b.alloc_qubits(1)[0]
        Q.nz_test(det2, nz2)
        nz_wires[2] = nz2
    if nu_max >= 3:
        nz3 = b.alloc_qubits(1)[0]
        Q.nz_test(det3, nz3)
        nz_wires[3] = nz3

    # selected sigma: sig[i] ^= used_nu * cand_nu[i]
    # used_nu wire built by self-inverse ccx chains (no init_and/del_and):
    #   used_nu = sel[nu-1] & [det_{nu+1}==0] & ... ; then ccx(used, cand_bit, sig_bit)
    ccx_add = []       # (ctl_wire, cand_bit, sig_bit) triples for undo
    used_wires = []    # (build_pairs, wire) — pairs of (c1, c2) whose ccx builds/clears wire
    sel_groups = []    # (conds, w1, w2, triples) per nu — for symmetric undo
    for nu in sorted(cands.keys(), reverse=True):
        conds = [sel[nu - 1]]
        for lvl in range(nu + 1, nu_max + 1):
            conds.append(nz_wires[lvl])
        if len(conds) == 1:
            used = conds[0]
            used_wires.append(([], None))
        elif len(conds) == 2:
            used = b.alloc_qubits(1)[0]
            used_wires.append(([(conds[0], conds[1])], used))
            b.ccx(conds[0], conds[1], used)
        else:
            w1 = b.alloc_qubits(1)[0]
            w2 = b.alloc_qubits(1)[0]
            b.ccx(conds[0], conds[1], w1)
            b.ccx(w1, conds[2], w2)
            used = w2
            used_wires.append(([(conds[0], conds[1]), (w1, conds[2])], [w1, w2]))
        triples = []
        for i, reg in enumerate(cands[nu]):
            for bit in range(d):
                b.ccx(used, reg[bit], sig[i][bit])
                ccx_add.append((used, reg[bit], sig[i][bit]))
                triples.append((used, reg[bit], sig[i][bit]))
        sel_groups.append((conds, w1 if len(conds) == 3 else None,
                           w2 if len(conds) == 3 else (used if len(conds) == 2 else None),
                           triples))
        # uncompute used wire (reverse ccx chain)
        if len(conds) == 2:
            b.ccx(conds[0], conds[1], used)
        elif len(conds) == 3:
            b.ccx(w1, conds[2], w2)
            b.ccx(conds[0], conds[1], w1)

    # ---- Stage B: omega_k = S_k ^ sum_i sigma_i S_{k-i}, k=0..n-1 ----
    omega = [Q.alloc(d) for _ in range(n)]
    for k in range(n):
        b.cx(S[k], omega[k])
        for i in range(1, nu_max + 1):
            if k - i >= 0:
                Q.mul_xor(sig[i - 1], S[k - i], omega[k])

    if stop_after == 'B':
        dbg = dict(sig=sig, omega=omega, sel=sel, cands=cands, Q=Q)
        if nu_max >= 2:
            dbg.update(det2=det2, d21=d21, d22=d22, sig2=sig2, nz2=nz_wires.get(2))
        if nu_max >= 3:
            dbg.update(det3=det3, d31=d31, d32=d32, d33=d33, sig3=sig3, nz3=nz_wires.get(3))
        circ = b.finish_circuit()
        return circ, dbg
    # ---- Stage C: per position Forney + phase ----
    treg = Q.alloc(d)       # sigma(alpha^-j)
    spreg = Q.alloc(d)      # sigma'(alpha^-j) = sigma_1 ^ sigma_3 * x^2
    wreg = Q.alloc(d)       # omega(alpha^-j)
    invj = Q.alloc(d)
    prod = Q.alloc(d)
    isroot = b.alloc_qubits(1)[0]

    def lin_eval(src_regs, consts, dst):
        """dst ^= sum_i consts[i]*src_regs[i]  (free CX networks; return ops for undo)."""
        for i, cst in enumerate(consts):
            if cst == 0 or i >= len(src_regs):
                continue
            src = src_regs[i]
            if cst == 1:
                b.cx(src, dst)
            else:
                # dst ^= cst*src via matrix CX
                mat = [[0] * d for _ in range(d)]
                for col in range(d):
                    v = gf.mul(1 << col, cst)
                    for bit in range(d):
                        if (v >> bit) & 1:
                            mat[bit][col] = 1
                for bit in range(d):
                    for col in range(d):
                        if mat[bit][col]:
                            b.cx(km.array([src[col]]), km.array([dst[bit]]))

    for j in range(m if stop_pos is None else stop_pos):
        xj = xinv[j]
        # t = sigma(x_j) = 1 ^ sig1*x ^ sig2*x^2 ^ sig3*x^3
        const_map = [gf.pow(xj, i) if i <= nu_max else 0 for i in range(nu_max + 1)]
        lin_eval([None] + sig, [0] + const_map[1:], treg)
        # add constant 1: X on bit 0
        b.x(km.array([treg[0]]))
        Q.nz_test(treg, isroot)
        # sigma'(x_j) = sig1 ^ sig3*xj^2  (explicit, handles any nu_max)
        b.cx(sig[0], spreg)
        if nu_max >= 3:
            cst3 = gf.mul(xj, xj)
            mat = [[0] * d for _ in range(d)]
            for col in range(d):
                v = gf.mul(1 << col, cst3)
                for bit in range(d):
                    if (v >> bit) & 1:
                        mat[bit][col] = 1
            for bit in range(d):
                for col in range(d):
                    if mat[bit][col]:
                        b.cx(km.array([sig[2][col]]), km.array([spreg[bit]]))
        Q.inverse(spreg, invj)
        lin_eval(omega, [gf.pow(xj, k) for k in range(n)], wreg)
        b.init_and(isroot, wreg, target=prod)
        b.gf2_phase_by_product(prod, invj, mask=Q.E[j], field=gf)
        if stop_uncomp_step is None and stop_mid is not None and j == stop_mid:
            circ = b.finish_circuit()
            return circ, dict(sig=sig, omega=omega, treg=treg, spreg=spreg, wreg=wreg,
                              invj=invj, prod=prod, isroot=isroot)
        # uncompute: reverse of compute order (del_and needs isroot still live)
        b.del_and(isroot, wreg, target=prod)
        if stop_uncomp_step is not None and j == stop_mid and stop_uncomp_step == 1:
            circ = b.finish_circuit()
            return circ, dict(sig=sig, omega=omega, treg=treg, spreg=spreg, wreg=wreg,
                              invj=invj, prod=prod, isroot=isroot)
        Q.nz_test(treg, isroot)   # undo root test (treg unchanged, isroot restored)
        if stop_uncomp_step is not None and j == stop_mid and stop_uncomp_step == 0:
            circ = b.finish_circuit()
            return circ, dict(sig=sig, omega=omega, treg=treg, spreg=spreg, wreg=wreg,
                              invj=invj, prod=prod, isroot=isroot)
        for k in range(n):
            cst = gf.pow(xj, k)
            # reverse lin_eval(omega...): re-apply (XOR undoes)
            src = omega[k]
            if cst == 1:
                b.cx(src, wreg)
            elif cst != 0:
                mat = [[0] * d for _ in range(d)]
                for col in range(d):
                    v = gf.mul(1 << col, cst)
                    for bit in range(d):
                        if (v >> bit) & 1:
                            mat[bit][col] = 1
                for bit in range(d):
                    for col in range(d):
                        if mat[bit][col]:
                            b.cx(km.array([src[col]]), km.array([wreg[bit]]))
        Q.del_inverse(spreg, invj)
        if stop_uncomp_step is not None and j == stop_mid and stop_uncomp_step == 2:
            circ = b.finish_circuit()
            return circ, dict(sig=sig, omega=omega, treg=treg, spreg=spreg, wreg=wreg,
                              invj=invj, prod=prod, isroot=isroot)
        # undo sp: re-apply
        if nu_max >= 3:
            cst3 = gf.mul(xj, xj)
            mat = [[0] * d for _ in range(d)]
            for col in range(d):
                v = gf.mul(1 << col, cst3)
                for bit in range(d):
                    if (v >> bit) & 1:
                        mat[bit][col] = 1
            for bit in range(d):
                for col in range(d):
                    if mat[bit][col]:
                        b.cx(km.array([sig[2][col]]), km.array([spreg[bit]]))
        b.cx(sig[0], spreg)
        if stop_uncomp_step is not None and j == 2 and stop_uncomp_step == 3:
            circ = b.finish_circuit()
            return circ, dict()
        # undo t: X bit0 then re-apply maps
        b.x(km.array([treg[0]]))
        if stop_uncomp_step is not None and j == 2 and stop_uncomp_step == 4:
            circ = b.finish_circuit()
            return circ, dict()
        lin_eval([None] + sig, [0] + const_map[1:], treg)
        if stop_uncomp_step is not None and j == 2 and stop_uncomp_step == 5:
            circ = b.finish_circuit()
            return circ, dict()

    if stop_pos is not None:
        circ = b.finish_circuit()
        return circ, dict(sig=sig, omega=omega)
    # ---- global uncompute: omega, sigma, dets ----
    for k in range(n):
        for i in range(1, nu_max + 1):
            if k - i >= 0:
                Q.mul_xor(sig[i - 1], S[k - i], omega[k])
        b.cx(S[k], omega[k])
        b.free(omega[k])
    for conds, w1, w2, triples in sel_groups:
        if len(conds) == 2:
            b.ccx(conds[0], conds[1], w2)
        elif len(conds) == 3:
            b.ccx(conds[0], conds[1], w1)
            b.ccx(w1, conds[2], w2)
        for s, cand, dst in triples:
            b.ccx(s, cand, dst)
        if len(conds) == 2:
            b.ccx(conds[0], conds[1], w2)
        elif len(conds) == 3:
            b.ccx(w1, conds[2], w2)
            b.ccx(conds[0], conds[1], w1)
    # undo sigma1 division
    b.ixor_gf2_div(S[1], S[0], target=sig1[0], field=gf)
    b.free(sig1[0])
    # undo nz wires (self-inverse) and sel bits
    for lvl in (2, 3):
        if lvl in nz_wires:
            Q.nz_test(det2 if lvl == 2 else det3, nz_wires[lvl])
    b.x(km.array([sel[0]]))
    Q.nz_test(S[0], sel[0])
    if nu_max >= 2:
        b.x(km.array([sel[1]]))
        Q.nz_test(det2, sel[1])
    if nu_max >= 3:
        b.x(km.array([sel[2]]))
        Q.nz_test(det3, sel[2])
    # undo sigma candidates: re-apply Cramer products (phase + value uncompute)
    if nu_max >= 3:
        inv3b = Q.alloc(d)
        Q.inverse(det3, inv3b)
        for i, dsrc in enumerate([d31, d32, d33]):
            Q.mul_xor(dsrc, inv3b, sig3[i])
        Q.del_inverse(det3, inv3b)
        b.free(inv3b)
        for reg in cands[3]:
            b.free(reg)
    if nu_max >= 2:
        inv2b = Q.alloc(d)
        Q.inverse(det2, inv2b)
        for i, dsrc in enumerate([d21, d22]):
            Q.mul_xor(dsrc, inv2b, sig2[i])
        Q.del_inverse(det2, inv2b)
        b.free(inv2b)
        for reg in cands[2]:
            b.free(reg)
    # dets: clear by re-application
    for (kind, args), reg in reversed(det_list):
        if kind == 'd2':
            clear_det2x2(Q, *args, reg)
        else:
            clear_det3x3(Q, args, reg)
        b.free(reg)
    for i in range(nu_max):
        b.free(sig[i])
    for q in (treg, spreg, wreg, invj, prod):
        b.free(q)
    b.free(km.array([isroot]))

    circ = b.finish_circuit()
    return circ


if __name__ == '__main__':
    m = int(sys.argv[1]) if len(sys.argv) > 1 else 31
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    degree = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    circ = build_decoder(m, n, degree)
    st = circ.operation_statistics()
    print(f'OUR v0.2 decoder ({m},{n},{degree}): Q={circ.num_qubits} T={st.num_toffoli_like:,} ops={len(circ):,}')
    out = f'/tmp/our_v2_{m}_{n}_{degree}.kmb'
    circ.to_file(out, format='kmb')
    print('saved', out)
