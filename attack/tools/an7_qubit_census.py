import re
from collections import Counter
q2reg = {}
reg_name = {}
with open('/tmp/dqi.kmx') as f:
    for line in f:
        p = line.split()
        if not p: continue
        if p[0] == 'APPEND_TO_REGISTER' and p[1].startswith('q'):
            q2reg[int(p[1][1:])] = int(p[2][1:])
        elif p[0] == 'REGISTER':
            m = re.match(r'"(.*)"', p[2])
            reg_name[int(p[1][1:])] = m.group(1) if m else p[2]
        elif p[0] not in ('APPEND_TO_REGISTER',):
            break
print('qubits in named regs:', len(q2reg))
def rlabel(q):
    r = q2reg.get(q)
    return reg_name.get(r, 'ANCILLA') if r is not None else 'ANCILLA'
tgt = Counter(); ctl = Counter()
nccx = 0
with open('/tmp/dqi.kmx') as f:
    for line in f:
        p = line.split()
        if p and p[0] == 'CCX':
            nccx += 1
            tgt[rlabel(int(p[3][1:]))] += 1
            ctl[rlabel(int(p[1][1:]))] += 1
            ctl[rlabel(int(p[2][1:]))] += 1
print('CCX:', nccx)
print('top 25 targets:', tgt.most_common(25))
print('distinct target regs:', len(tgt))
print('ANCILLA target count:', tgt.get('ANCILLA', 0))
print('top 10 controls:', ctl.most_common(10))
