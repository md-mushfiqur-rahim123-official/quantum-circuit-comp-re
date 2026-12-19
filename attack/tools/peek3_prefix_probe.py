import kickmix as km, numpy as np, sys
sys.path.insert(0, '/workspace/quantum/comp/verifiers/dqi')
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
from verify_submission_dqi import ProblemSpecDQI, FieldTables, validate_registers, to_bits

spec = ProblemSpecDQI.benchmark_instance()
tables = FieldTables(km.GF2Field(12))

def run(path, pos, vals):
    syn = np.zeros((1, spec.n), dtype=np.int64)
    rows = np.arange(1, spec.n + 1)[:, None]
    exps = (tables.log[np.array(vals)][None, :] + rows * np.array(pos)[None, :]) % tables.order
    syn[0] = np.bitwise_xor.reduce(tables.antilog[exps], axis=1)
    mbuc = np.full((1, spec.m), 5, dtype=np.int64)
    circ = km.Circuit.from_file(path)
    syn_q, mbuc_b, anc = validate_registers(circ, spec)
    sim = km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=1)
    sim.use_same_registers_as(circ)
    sim.write_across_shots(km.array(syn_q), to_bits(syn, spec.degree))
    sim.write_across_shots(km.array(mbuc_b), to_bits(mbuc, spec.degree))
    sim.do(circ)
    rd = circ.register_data
    def rd_reg(name):
        v = sim.read_across_shots(km.array(rd[name]))
        return sum(int(v[i][0]) << i for i in range(spec.degree))
    sv = [rd_reg('S%d' % i) for i in range(spec.n)]
    av = []
    if len(anc):
        a = sim.read_across_shots(km.array(anc))
        av = [sum(int(a[12*k+i][0]) << i for i in range(spec.degree)) for k in range(len(anc)//spec.degree)]
    kmx = None
    return sv, [v for v in av if v], int(sim.operation_statistics().num_toffoli_like)

def gexp(e): return int(tables.antilog[e % tables.order])
path = sys.argv[1]
for (pos, vals) in [([100], [777]), ([100, 5000], [777, 123])]:
    sv, av, T = run(path, pos, vals)
    nz = {i: v for i, v in enumerate(sv) if v}
    tag = f't={len(pos)} pos={pos}'
    print(f'{path.split("/")[-1]} {tag}: S_nz={nz} anc={av} T={T}')
a1 = gexp(100)
print('ref t=1: Lambda=[1, alpha^100=', a1, ']  err value=777')
