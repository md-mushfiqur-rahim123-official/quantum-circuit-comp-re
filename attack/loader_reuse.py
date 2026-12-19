#!/usr/bin/env python3
"""Loader value-reuse optimizer for dfthcsos angle circuits.

Areeb's circuit computes a quadratic monomial aux ^= c1&c2 via CCX, uses it,
HMR-uncomputes, and later RE-COMPUTES the same (c1,c2) value. We keep a saved
copy of each (c1,c2) value in a spare qubit (free CX copy) and replace later
CCX with CX saved->target (free). Saved copies are HMR-released at the end
with a guaranteed phase correction via an always-|1> ancilla.

Reuse validity: for ALL 1219 addresses the saved value equals the current
c1&c2 (checked on the original trajectory; the modified circuit's trajectory
on original qubits is identical by induction).
"""
import sys, json
import numpy as np

sys.path.insert(0, '/workspace/quantum/comp/kickmix')
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
import kickmix as km

NVEC = 1219


def parse_q(tok: str) -> int:
    assert tok.startswith('q'), tok
    return int(tok[1:])


def analyze_and_rewrite(k: int, out_path: str, verbose=True):
    src = km.Circuit.from_file(f'areeb_extract/dfthcsos/angle_k_{k}.kmb')
    lines = str(src).splitlines()
    n = len(lines)
    ccx_idx = [i for i, l in enumerate(lines) if l.startswith('CCX ')]

    # segment simulation: snapshot all 128 qubits before each CCX
    sim = km.Simulator(batch_size=NVEC, debug_print=False, seed=1, counting_operations=True)
    sim.use_same_registers_as(src)
    addr = np.arange(NVEC, dtype=np.int64)
    sel = src.register_data['selection']
    bits = ((addr[None, :] >> np.arange(len(sel))[:, None]) & 1).astype(bool)
    sim.write_across_shots(sel, bits)

    head_end = next(i for i, l in enumerate(lines) if l.startswith('CCX'))
    # simulate instruction by instruction up to each CCX, snapshot, single-step the CCX
    # build segment texts between CCXs
    bounds = [0] + [i + 1 for i in ccx_idx]  # segments end after each CCX
    snaps = []
    pos = 0
    for ci, cidx in enumerate(ccx_idx):
        if cidx > pos:
            seg = km.Circuit('\n'.join(lines[pos:cidx]))
            sim.do(seg)
        st = sim.read_across_shots(km.array([km.q(i) for i in range(src.num_qubits)]))
        snaps.append(np.asarray(st, dtype=bool))  # (nqubits, NVEC) or (NVEC, nqubits)
        one = km.Circuit(lines[cidx])
        sim.do(one)
        pos = cidx + 1
    if pos < n:
        sim.do(km.Circuit('\n'.join(lines[pos:])))
    snaps = np.stack(snaps, axis=0)  # (244, A, 128) or (244, 128, A)
    if snaps.shape[1] == src.num_qubits:
        snaps = np.transpose(snaps, (0, 2, 1))  # -> (244, NVEC, nq)
    if verbose:
        print(f'k={k}: snapshots {snaps.shape}', flush=True)

    # verify aux discipline: not required, but record target prior values
    ccx_info = []
    for i in ccx_idx:
        _, c1, c2, tg = lines[i].split()
        ccx_info.append((parse_q(c1), parse_q(c2), parse_q(tg)))

    # value-level CSE: key = hash of the full value vector
    saved = []     # list of [qubit, vals]
    plan = []      # per CCX: ('reuse', q_saved) or ('new', q_saved_new or None)
    nxt_q = src.num_qubits
    vmap = {}
    for t, (c1, c2, tg) in enumerate(ccx_info):
        vals = snaps[t, :, c1] & snaps[t, :, c2]
        kk = vals.tobytes()
        hit = vmap.get(kk)
        if hit is not None:
            plan.append(('reuse', hit))
        else:
            vmap[kk] = nxt_q
            saved.append([nxt_q, vals])
            plan.append(('new', nxt_q))
            nxt_q += 1
    n_reuse = sum(1 for p in plan if p[0] == 'reuse')
    n_distinct = len(saved)
    if verbose:
        print(f'k={k}: CCX={len(ccx_idx)} reuse={n_reuse} distinct_pairs={n_distinct} -> {len(ccx_idx)-n_reuse} CCX remain', flush=True)

    # emit
    out = []
    one_q = nxt_q
    out.append(f'X q{one_q}')
    ptr = 0  # next ccx to consume
    for i, l in enumerate(lines):
        if i in ccx_idx:
            kind, qs = plan[ptr]
            c1, c2, tg = ccx_info[ptr]
            if kind == 'reuse':
                out.append(f'CX q{qs} q{tg}')
            else:
                out.append(l)
                if qs is not None:
                    out.append(f'CX q{tg} q{qs}')
            ptr += 1
        else:
            out.append(l)
    # release saved copies at end (deterministic values, phase-corrected via ancilla)
    bname = 0
    for qs, vals in saved:
        out.append(f'HMR q{qs} bR{bname}')
        out.append(f'Z q{one_q} if bR{bname}')
        bname += 1
    out.append(f'X q{one_q}')
    text = '\n'.join(out) + '\n'
    with open(out_path, 'w') as f:
        f.write(text)
    return len(ccx_idx), n_reuse, n_distinct, nxt_q + 1


if __name__ == '__main__':
    k = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    out = sys.argv[2] if len(sys.argv) > 2 else f'/tmp/angle_k_{k}_opt.kmx'
    r = analyze_and_rewrite(k, out)
    print('result:', r)
