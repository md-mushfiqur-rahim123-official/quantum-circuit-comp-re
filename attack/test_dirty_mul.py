import sys
sys.path.insert(0, '/workspace/quantum/comp/kickmix')
import kickmix as km
import numpy as np

DEG = int(sys.argv[1]) if len(sys.argv)>1 else 5
gf = km.GF2Field(DEG)

def run(prims, label):
    b = km.CircuitBuilder()
    A = b.create_quantum_register(DEG, name='A')
    B = b.create_quantum_register(DEG, name='B')
    D = b.create_quantum_register(DEG, name='D')
    if callable(prims): prims = [prims]
    for f in prims: f(b, A, B, D, gf)
    circ = b.finish_circuit()
    st = circ.operation_statistics()
    sim = km.Simulator(batch_size=1, counting_operations=True, seed=1)
    bits = lambda v: [(v >> i) & 1 for i in range(DEG)]
    sim.write_across_shots(km.array(A), bits(3))
    sim.write_across_shots(km.array(B), bits(7))
    sim.write_across_shots(km.array(D), bits(13))
    sim.do(circ)
    rd = sim.read_across_shots(km.array(D))
    val = sum(int(rd[i][0]) << i for i in range(DEG))
    print(f'{label}: T={st.num_toffoli_like} ops={len(circ)} D={val} expect={13 ^ gf.mul(3,7)}',
          'PASS' if val == (13 ^ gf.mul(3,7)) else 'FAIL')

run(lambda b,A,B,D,gf: b.ixor_gf2_mul(A, B, target=D, field=gf), 'ixor_gf2_mul x1 (dirty dst)')
run(lambda b,A,B,D,gf: [b.ixor_gf2_mul(A, B, target=D, field=gf), b.ixor_gf2_mul(B, A, target=D, field=gf)], 'ixor x2 (A*B ^ B*A)')
run(lambda b,A,B,D,gf: b.init_gf2_mul(A, B, target=D, field=gf), 'init only (dirty dst, no del)')
