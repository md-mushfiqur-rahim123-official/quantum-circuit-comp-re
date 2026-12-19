#!/usr/bin/env python3
"""Probe areeb's invsqrt circuit: max |phase error|/tol ratio over all x (1 shot each).
Also reports implied relative error (error * sqrt(x) * 2^24 should be < 1).
"""
import sys, time
import numpy as np
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
import kickmix as km
sys.path.insert(0, '/workspace/quantum/comp/verifiers/invsqrt')
import importlib.util
spec = importlib.util.spec_from_file_location('vi', '/workspace/quantum/comp/verifiers/invsqrt/verify_submission_invsqrt.py')
vi = importlib.util.module_from_spec(spec)
sys.modules['vi'] = vi
spec.loader.exec_module(vi)

pspec = vi.ProblemSpecInvSqrt.for_n_p(10)
circuit = km.Circuit.from_file('/workspace/quantum/areeb_extract/invsqrt.kmb')
x_reg, scratch = vi.validate_registers(circuit, pspec)
target, tol = vi.reference_values(pspec, np.arange(1, pspec.max_x + 1, dtype=np.uint64))

BATCH = 512
worst_ratio = 0.0
worst_x = 0
worst_rel = 0.0
t0 = time.time()
done = 0
sim = km.Simulator(batch_size=BATCH, debug_print=False, seed=12345, counting_operations=False)
for start in range(1, pspec.max_x + 1, BATCH):
    stop = min(start + BATCH, pspec.max_x + 1)
    xs = np.arange(start, stop, dtype=np.uint64)
    n = stop - start
    if n < BATCH:
        xs = np.concatenate([xs, np.full(BATCH - n, xs[-1], dtype=np.uint64)])
    sim.clear_for_shot()
    sim.write_across_shots(x_reg, vi.to_bits(xs, pspec.width))
    sim.do(circuit)
    theta = np.array([vi.half_turns_to_units(sim.read_shot_phase(i)) for i in range(BATCH)], dtype=np.uint64)
    err = (theta - target[xs - 1]).view(np.int64)
    used = np.abs(err).view(np.uint64)[:n].astype(np.float64)
    allowed = tol[xs[:n] - 1].astype(np.float64)
    rel = used / (2.0**64) * np.sqrt(xs[:n].astype(np.float64)) * 2.0**24
    r = used / allowed
    i = int(np.argmax(r))
    if r[i] > worst_ratio:
        worst_ratio = float(r[i]); worst_x = int(xs[i]); worst_rel = float(rel[i])
    done += n
    if start % (BATCH * 200) == 1:
        el = time.time() - t0
        print(f'x<={start + BATCH}: worst ratio {worst_ratio:.4f} at x={worst_x} (rel err 2^{np.log2(max(worst_rel,1e-12)):.2f}), {done/1e6:.2f}M done, {el:.0f}s', flush=True)
print(f'FINAL: worst |err|/tol = {worst_ratio:.4f} at x={worst_x}; implied rel error = 2^{np.log2(worst_rel):.3f} (tolerance budget 2^0 = 1.0)')
