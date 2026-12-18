"""Acceptance test for OUR synthesized loader family (official contract exactly).

Usage: ./.venv/bin/python accept.py <circdir>
Checks: forward batches match angle_words.npy, reverse restores previous batch,
final clear, selection unchanged, workspace clean, no phase flips, Toffoli count.
"""
import sys
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import kickmix as km
import numpy as np
from dfthcsos.scoreinfra.circuits import register_layout

D = sys.argv[1] if len(sys.argv) > 1 else '/tmp/ours1'
NV = 1219
aw = np.load(f'{D}/angle_words.npy').astype(np.int64)
NCIRC, J = 15, 5
circs = [km.Circuit.from_file(f'{D}/angle_k_{k}.kmb') for k in range(NCIRC)]
lay = register_layout(circs)
sim = km.Simulator(batch_size=NV, debug_print=False, seed=1, counting_operations=True)
sim.use_same_registers_as(circs[0])
addrs = np.arange(NV, dtype=np.int64)
abits = ((addrs[None, :] >> np.arange(len(lay.selection))[:, None]) & 1).astype(bool)
pv = np.int64(1) << np.arange(lay.brot, dtype=np.int64)

def read_batch():
    return np.stack([pv @ sim.read_across_shots(w).astype(np.int64) for w in lay.words], axis=1)

sim.write_across_shots(lay.selection, abits)
batches, ok_all = [], True
for k, c in enumerate(circs):
    sim.do(c)
    got = read_batch()
    ref = aw[:, k * J:(k + 1) * J]
    ok = np.array_equal(got, ref)
    ok_all &= ok
    if not ok:
        print(f'k={k} MISMATCH {int((got != ref).sum())}')
    batches.append(got)
    selok = np.array_equal(sim.read_across_shots(lay.selection), abits)
    if not selok:
        print(f'k={k} SELECTION CHANGED')
    ok_all &= selok
    sim.clear_for_shot()
    sim.write_across_shots(lay.selection, abits)
    tiled = np.tile(batches[-1], (1, 1))
    for j, word in enumerate(lay.words):
        wb = ((batches[-1][:, j][None, :] >> np.arange(lay.brot, dtype=np.int64)[:, None]) & 1).astype(bool)
        sim.write_across_shots(word, wb)
print('forward ALL MATCH:', ok_all)

rev_ok = True
for k in reversed(range(NCIRC)):
    sim.do(circs[k])
    actual = read_batch()
    if k > 0:
        good = np.array_equal(actual, batches[k - 1])
        if not good:
            print(f'reverse k={k} did not restore batch k-1: {int((actual != batches[k-1]).sum())} diffs')
        rev_ok &= good
        sim.clear_for_shot()
        sim.write_across_shots(lay.selection, abits)
        for j, word in enumerate(lay.words):
            wb = ((batches[k - 1][:, j][None, :] >> np.arange(lay.brot, dtype=np.int64)[:, None]) & 1).astype(bool)
            sim.write_across_shots(word, wb)
    else:
        cleared = not np.any(actual)
        rev_ok &= cleared
        if not cleared:
            print(f'reverse k=0 did not clear: {int(np.count_nonzero(actual))} nonzero')
print('reverse OK:', rev_ok)
ws = [km.q(i) for i in range(circs[0].num_qubits) if i not in lay.public_qubits]
print('workspace clean:', not np.any(sim.read_across_shots(km.array(ws))))
print('phase unflipped:', not np.any(sim.read_phase_flipped_across_shots()))
stats = sim.operation_statistics()
print('toffoli/shot:', stats.num_toffoli_like / NV)
