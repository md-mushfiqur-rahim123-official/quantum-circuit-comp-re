#!/usr/bin/env python3
"""Stage 1: extract per-CCX control vectors u1,u2 and values V for circuit k.
Saves: /tmp/ld_k{k}.npz with u1,u2,V (244x1219 bool), ccx meta.
"""
import sys
import numpy as np
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import kickmix as km

N = 1219

def extract(k: int):
    src = km.Circuit.from_file(f'areeb_extract/dfthcsos/angle_k_{k}.kmb')
    lines = str(src).splitlines()
    ccx_idx = [i for i, l in enumerate(lines) if l.startswith('CCX ')]
    def pq(t): return int(t[1:])
    sim = km.Simulator(batch_size=N, debug_print=False, seed=1, counting_operations=True)
    sim.use_same_registers_as(src)
    addr = np.arange(N, dtype=np.int64)
    sel = src.register_data['selection']
    sim.write_across_shots(sel, ((addr[None, :] >> np.arange(11)[:, None]) & 1).astype(bool))
    allq = km.array([km.q(i) for i in range(src.num_qubits)])
    n = len(ccx_idx)
    U1 = np.zeros((n, N), dtype=bool); U2 = np.zeros((n, N), dtype=bool)
    VV = np.zeros((n, N), dtype=bool)
    meta = []
    pos = 0
    for t, ci in enumerate(ccx_idx):
        if ci > pos:
            sim.do(km.Circuit('\n'.join(lines[pos:ci])))
        st = np.asarray(sim.read_across_shots(allq), dtype=bool)  # (nq, N)
        _, c1, c2, tg = lines[ci].split()
        q1, q2, qt = pq(c1), pq(c2), pq(tg)
        U1[t] = st[q1]; U2[t] = st[q2]
        VV[t] = st[q1] & st[q2]
        meta.append((q1, q2, qt))
        sim.do(km.Circuit(lines[ci]))
        pos = ci + 1
    if pos < len(lines):
        sim.do(km.Circuit('\n'.join(lines[pos:])))
    np.savez_compressed(f'/tmp/ld_k{k}.npz', u1=U1, u2=U2, v=VV,
                        meta=np.array(meta, dtype=np.int64))
    return n

if __name__ == '__main__':
    ks = [int(x) for x in sys.argv[1:]] or list(range(15))
    for k in ks:
        n = extract(k)
        print(f'k={k}: {n} CCX extracted', flush=True)
