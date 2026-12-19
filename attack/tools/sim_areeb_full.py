import kickmix as km, numpy as np, time, sys
sys.path.insert(0, '/workspace/quantum/comp/verifiers/dqi')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
from verify_submission_dqi import ProblemSpecDQI, sample_shots, validate_registers, FieldTables
import kickmix as _km2
tables = FieldTables(_km2.GF2Field(12))

circ = km.Circuit.from_file('/tmp/dqi.kmx')
spec = ProblemSpecDQI.benchmark_instance()
syn_q, mbuc_b, anc = validate_registers(circ, spec)
print('syn qubits:', len(syn_q), 'mbuc bits:', len(mbuc_b), 'ancilla:', len(anc))
rng = np.random.default_rng(42)
syn, mbuc, phases = sample_shots(spec, tables, rng, 4)  # 4 shots
sim = km.Simulator(batch_size=4, debug_print=False, counting_operations=True, seed=1)
sim.use_same_registers_as(circ)
def to_bits(values, d):
    values = np.asarray(values)
    bits = (values[:, :, None] >> np.arange(d)) & 1 == 1
    return bits.transpose(1, 2, 0).reshape(-1, len(values))
inS = to_bits(syn, spec.degree)
inM = to_bits(mbuc, spec.degree)
t0 = time.time()
sim.write_across_shots(km.array(syn_q), inS)
sim.write_across_shots(km.array(mbuc_b), inM)
sim.do(circ)
print('sim sec:', round(time.time()-t0,1))
pf = sim.read_phase_flipped_across_shots()
sd = sim.read_across_shots(km.array(syn_q)) ^ np.array(inS)
print('phase flipped:', pf, 'expected:', phases.astype(int))
print('S restored:', not sd.any())
print('T:', sim.operation_statistics().num_toffoli_like)
