"""Full local word-recovery harness — mirrors recover_words_from_circuits contract.

Circuits share one simulator sequentially (later circuits see earlier state);
word registers word_j are little-endian brot-bit chunks; after circuit k the
registers hold angle_words[:, k*J:(k+1)*J]. Reverse pass must clear everything.

Usage: ./.venv/bin/python loadsim.py [circdir] [npz]
"""
import sys
sys.path[:0] = ['/workspace/quantum/comp/kickmix', '/workspace/quantum/comp/verifiers']
import kickmix as km
import numpy as np
from dfthcsos.scoreinfra.circuits import register_layout

CIRCDIR = sys.argv[1] if len(sys.argv) > 1 else '/tmp/v86x/dfthcsos'
NPZ = sys.argv[2] if len(sys.argv) > 2 else '/tmp/v86_dfthcsos.npz'
NV = 1219

circs = [km.Circuit.from_file(f'{CIRCDIR}/angle_k_{k}.kmb') for k in range(15)]
lay = register_layout(circs)
J = lay.batch_size
d = np.load(NPZ, allow_pickle=True)
aw = d['angle_words'].astype(np.int64)

sim = km.Simulator(batch_size=NV, debug_print=False, seed=1)
sim.use_same_registers_as(circs[0])
addrs = np.arange(NV, dtype=np.int64)
bits = ((addrs[None, :] >> np.arange(len(lay.selection))[:, None]) & 1).astype(bool)
sim.write_across_shots(lay.selection, bits)
pv = np.int64(1) << np.arange(lay.brot, dtype=np.int64)

allok = True
for k, c in enumerate(circs):
    sim.do(c)
    got = np.stack([pv @ sim.read_across_shots(w).astype(np.int64) for w in lay.words], axis=1)
    ref = aw[:, k * J:(k + 1) * J]
    ok = np.array_equal(got, ref)
    allok &= ok
    print(f'k={k:2d} match={ok} mismatch={int((got != ref).sum())}', flush=True)

for k in reversed(range(15)):
    sim.do(circs[k])
ws = [km.q(i) for i in range(circs[0].num_qubits) if i not in lay.public_qubits]
print('workspace clean:', not np.any(sim.read_across_shots(km.array(ws))))
print('phase unflipped:', not np.any(sim.read_phase_flipped_across_shots()))
print('ALL MATCH:', allok)
