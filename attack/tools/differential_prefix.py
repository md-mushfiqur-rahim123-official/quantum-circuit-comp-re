#!/usr/bin/env python3
import argparse
import gc
import json

import kickmix as km
import numpy as np

import verify_submission_dqi as v


def parse_errors(text):
    if not text:
        return [], []
    pos = []
    vals = []
    for item in text.split(','):
        p, value = item.split(':')
        pos.append(int(p))
        vals.append(int(value))
    return pos, vals


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('circuit')
    parser.add_argument('--error', action='append', default=[])
    parser.add_argument('--seed', type=int, default=1)
    args = parser.parse_args()

    spec = v.ProblemSpecDQI.benchmark_instance()
    tables = v.FieldTables(km.GF2Field(spec.degree))
    circuit = km.Circuit.from_file(args.circuit)
    syn_q, mbuc_b, anc = v.validate_registers(circuit, spec)
    registers = circuit.register_data
    cases = [parse_errors(x) for x in args.error] or [([], [])]

    for pos, vals in cases:
        syn = np.zeros((1, spec.n), dtype=np.int64)
        if pos:
            rows = np.arange(1, spec.n + 1)[:, None]
            exps = (tables.log[np.array(vals)][None, :] + rows * np.array(pos)[None, :]) % tables.order
            syn[0] = np.bitwise_xor.reduce(tables.antilog[exps], axis=1)
        mbuc = np.full((1, spec.m), 5, dtype=np.int64)
        sim = km.Simulator(batch_size=1, debug_print=False, counting_operations=True, seed=args.seed)
        sim.use_same_registers_as(circuit)
        sim.write_across_shots(km.array(syn_q), v.to_bits(syn, spec.degree))
        sim.write_across_shots(km.array(mbuc_b), v.to_bits(mbuc, spec.degree))
        sim.do(circuit)
        sv = []
        for i in range(spec.n):
            bits = sim.read_across_shots(km.array(registers[f'S{i}']))
            sv.append(sum(int(bits[b][0]) << b for b in range(spec.degree)))
        av = []
        if len(anc):
            bits = sim.read_across_shots(km.array(anc))
            for k in range(len(anc) // spec.degree):
                av.append(sum(int(bits[12 * k + b][0]) << b for b in range(spec.degree)))
        result = {
            'pos': pos,
            'vals': vals,
            'input_S_nz': {i: int(x) for i, x in enumerate(syn[0]) if x},
            'S_nz': {i: int(x) for i, x in enumerate(sv) if x},
            'anc': av,
            'T': sim.operation_statistics().num_toffoli_like,
            'seed': args.seed,
        }
        print(json.dumps(result))
        del sim
        gc.collect()


if __name__ == '__main__':
    main()
