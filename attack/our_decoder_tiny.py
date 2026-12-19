#!/usr/bin/env python3
"""Our OWN DQI syndrome-decoding MBUC phase circuit — tiny instance (m=3, n=2, degree=2).

Single-error RS decode, computed coherently with free linear algebra:
  For each position j (0..2), with c_j = alpha^j:
    d_j = S1 ^ c_j * S0          (free: CX networks + gf2_imul by constant)
    p_j = [d_j == 0]             (equality test; one-hot over j for a k=1 shot)
    w_j = alpha^{-j} * S0        (free; equals the error value v when p_j)
    g_j = <M_j, w_j> parity      (free: classical-controlled CX from M_j bits)
    CZ(p_j, g_j)                 (the phase kick; CZ is NOT toffoli-like => T=0)
  Uncompute everything in reverse. S0/S1 never modified.

k=0 shots: S=(0,0) -> all d_j=0 -> all p_j=1, but w_j=0 -> g_j=0 -> CZ no-op. Phase +1. OK.
k=1 shot at j*: p_{j*}=1, w_{j*}=v, CZ kicks (-1)^{<M_{j*}, v>}. Other p_j=0. OK.
"""
import sys

sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import kickmix as km


def build_tiny_decoder(m=3, n=2, degree=2):
    gf = km.GF2Field(degree)
    alpha = gf.primitive_element
    order = (1 << degree) - 1  # 3 == m for the tiny instance

    builder = km.CircuitBuilder()
    S = [builder.create_quantum_register(degree, name=f'S{i}') for i in range(n)]
    E = [builder.create_classical_register(degree, name=f'E{j}') for j in range(m)]

    d = [builder.alloc_qubits(degree) for _ in range(m)]
    w = [builder.alloc_qubits(degree) for _ in range(m)]
    p = [builder.alloc_qubits(1)[0] for _ in range(m)]
    g = [builder.alloc_qubits(1)[0] for _ in range(m)]

    c = [gf.pow(alpha, j) for j in range(m)]           # alpha^j
    ci = [gf.pow(alpha, (order - j) % order) for j in range(m)]  # alpha^{-j}

    def kick(j):
        builder.cx(S[0], d[j])
        builder.gf2_imul(c[j], target=d[j], field=gf)
        builder.gf2_iadd(S[1], target=d[j], field=gf)
        builder.flip_if_equal(d[j], 0, target=p[j])
        builder.cx(S[0], w[j])
        builder.gf2_imul(ci[j], target=w[j], field=gf)
        for bidx in range(degree):
            builder.gf2_iadd(km.array([w[j][bidx]]), target=km.array([g[j]]),
                             control=E[j][bidx])

    def unkick(j):
        for bidx in range(degree):
            builder.gf2_iadd(km.array([w[j][bidx]]), target=km.array([g[j]]),
                             control=E[j][bidx])
        builder.flip_if_equal(d[j], 0, target=p[j])
        builder.gf2_iadd(S[1], target=d[j], field=gf)
        builder.gf2_imul(ci[j], target=d[j], field=gf)
        builder.cx(S[0], d[j])
        builder.gf2_imul(c[j], target=w[j], field=gf)
        builder.cx(S[0], w[j])

    for j in range(m):
        kick(j)
    builder.cz(km.array(p), km.array(g))
    for j in reversed(range(m)):
        unkick(j)

    for arr in d + w:
        builder.free(arr)
    for q in p + g:
        builder.free(km.array([q]))
    return builder.finish_circuit()


if __name__ == '__main__':
    circ = build_tiny_decoder()
    st = circ.operation_statistics()
    print(f'OUR tiny decoder: Q={circ.num_qubits} T={st.num_toffoli_like:,} ops={len(circ):,}')
    circ.to_file('/tmp/our_tiny.kmb', format='kmb')
    print('saved /tmp/our_tiny.kmb')
