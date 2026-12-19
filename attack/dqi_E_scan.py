#!/usr/bin/env python3
"""DQI kmx E-register scan: build qubit->register map, then stream the full
circuit, classifying ops by register involvement. Goals:
  1. Where in the stream does E-space work happen (chunks of 1M lines)?
  2. Canonical CCX/CX patterns in E-space: do identical patterns repeat across
     register pairs (=> cross-register CSE / factoring potential)?
Output: /workspace/quantum/attack/dqi_E_scan.json
"""
import json, sys, re
from collections import Counter, defaultdict

KMX = '/tmp/dqi.kmx'
OUT = '/workspace/quantum/attack/dqi_E_scan.json'

def main():
    qmap = {}
    n_lines = 0
    with open(KMX) as f:
        for line in f:
            n_lines += 1
            t = line.split()
            if not t:
                continue
            if t[0] == 'APPEND_TO_REGISTER':
                qmap[t[1][1:]] = t[2][1:]
            elif t[0] == 'REGISTER':
                pass
            elif n_lines > 300000:
                break
    total = n_lines
    print(f'qubit map built: {len(qmap)} qubits', flush=True)

    def rname(q):
        return qmap.get(q, 'free')

    chunk_ops = Counter()
    op_types = Counter()
    canon_ccx = Counter()
    canon_cx = Counter()
    reg_ccx = Counter()
    samples = defaultdict(list)
    idx = 0
    with open(KMX) as f:
        for line in f:
            idx += 1
            t = line.split()
            if not t:
                continue
            op = t[0]
            op_types[op] += 1
            if op not in ('CCX', 'CX'):
                continue
            regs = tuple(rname(x[1:]) for x in t[1:])
            e = [r for r in regs if r.startswith('E')]
            if e:
                chunk_ops[idx // 1000000] += 1
                for r in set(e):
                    reg_ccx[r] += 1
                if op == 'CCX':
                    # canonical pattern: positions in regs + which reg
                    pat = tuple((i, r) for i, r in enumerate(regs) if r.startswith('E'))
                    # roles: control/control/target for CCX; map reg-relative?
                    # sample-level: keep first 3 per pattern
                    if len(samples['ccx']) < 40:
                        samples['ccx'].append([idx, list(t[1:]), list(regs)])
                    canon_ccx[pat] += 1
                else:
                    if len(samples['cx']) < 40:
                        samples['cx'].append([idx, list(t[1:]), list(regs)])
                    pat = tuple((i, r) for i, r in enumerate(regs) if r.startswith('E'))
                    canon_cx[pat] += 1
            if idx % 20000000 == 0:
                print(f'.. {idx} lines', flush=True)

    out = {
        'total_lines': idx,
        'op_types': dict(op_types.most_common(20)),
        'E_chunk_histogram': dict(sorted(chunk_ops.items())),
        'E_reg_ccx_top': reg_ccx.most_common(20),
        'canon_ccx_top': [(list(k), v) for k, v in canon_ccx.most_common(15)],
        'canon_cx_top': [(list(k), v) for k, v in canon_cx.most_common(15)],
        'distinct_ccx_patterns': len(canon_ccx),
        'distinct_cx_patterns': len(canon_cx),
        'samples': dict(samples),
    }
    with open(OUT, 'w') as f:
        json.dump(out, f, indent=1)
    print('DONE', OUT, flush=True)

main()
