#!/usr/bin/env python3
import argparse
import gc
import json

import kickmix as km
import numpy as np

import verify_submission_dqi as v


def pack_values(values, degree):
    word = 0
    for i, value in enumerate(values):
        for b in range(degree):
            if (int(value) >> b) & 1:
                word |= 1 << (i * degree + b)
    return word


def random_error(rng, spec, k):
    pos = rng.choice(spec.m, size=k, replace=False)
    vals = rng.integers(1, spec.q - 1, size=k, endpoint=True)
    return {int(p): int(x) for p, x in zip(pos, vals)}


def syndrome(error, spec, tables):
    result = np.zeros(spec.n, dtype=np.int64)
    if error:
        pos = np.array(list(error.keys()), dtype=np.int64)
        vals = np.array(list(error.values()), dtype=np.int64)
        rows = np.arange(1, spec.n + 1, dtype=np.int64)[:, None]
        exps = (tables.log[vals][None, :] + rows * pos[None, :]) % tables.order
        result = np.bitwise_xor.reduce(tables.antilog[exps], axis=1)
    return result


def simulate(circuit, syn_q, mbuc_b, syn, spec, batch_size):
    count = len(syn)
    mbuc = np.full((count, spec.m), 5, dtype=np.int64)
    output = np.zeros((count, spec.n), dtype=np.int64)
    syndrome_array = km.array(syn_q)
    mbuc_array = km.array(mbuc_b)
    for start in range(0, count, batch_size):
        stop = min(count, start + batch_size)
        size = stop - start
        sim = km.Simulator(batch_size=size, debug_print=False, counting_operations=False, seed=1)
        sim.use_same_registers_as(circuit)
        sim.write_across_shots(syndrome_array, v.to_bits(syn[start:stop], spec.degree))
        sim.write_across_shots(mbuc_array, v.to_bits(mbuc[start:stop], spec.degree))
        sim.do(circuit)
        bits = sim.read_across_shots(syndrome_array).reshape(spec.n, spec.degree, size)
        values = np.zeros((size, spec.n), dtype=np.int64)
        for b in range(spec.degree):
            values |= bits[:, b, :].T.astype(np.int64) << b
        output[start:stop] = values
        del sim
        gc.collect()
    return output


def recover_masks(samples, input_bits, output_bits):
    pivots = {}
    for word, output in samples:
        x = word
        y = output
        while x:
            p = x.bit_length() - 1
            if p in pivots:
                px, py = pivots[p]
                x ^= px
                y ^= py
            else:
                pivots[p] = (x, y)
                break
    if len(pivots) != input_bits:
        raise RuntimeError(f'Expected {input_bits} independent rows, got {len(pivots)}')
    solution = {}
    for p in sorted(pivots):
        x, y = pivots[p]
        lower = x & ((1 << p) - 1)
        value = y
        while lower:
            j = lower.bit_length() - 1
            value ^= solution[j]
            lower ^= 1 << j
        solution[p] = value
    masks = [0] * output_bits
    for p, value in solution.items():
        while value:
            k = (value & -value).bit_length() - 1
            masks[k] |= 1 << p
            value &= value - 1
    return masks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('circuit')
    parser.add_argument('--output', required=True)
    parser.add_argument('--batch-size', type=int, default=32)
    parser.add_argument('--held-out', type=int, default=64)
    parser.add_argument('--seed', type=int, default=20261219)
    args = parser.parse_args()

    spec = v.ProblemSpecDQI.benchmark_instance()
    tables = v.FieldTables(km.GF2Field(spec.degree))
    rng = np.random.default_rng(args.seed)
    dimension = spec.n * spec.degree
    constant = 1 << dimension
    pivots = {}
    errors = []
    while len(errors) < dimension:
        error = random_error(rng, spec, spec.max_errors)
        word = pack_values(syndrome(error, spec, tables), spec.degree)
        x = word
        while x:
            p = x.bit_length() - 1
            if p in pivots:
                x ^= pivots[p]
            else:
                pivots[p] = x
                errors.append(error)
                break
    errors.insert(0, {})
    syn = np.array([syndrome(error, spec, tables) for error in errors], dtype=np.int64)
    held_errors = [{}] + [random_error(rng, spec, 1 + i % spec.max_errors) for i in range(args.held_out - 1)]
    held_syn = np.array([syndrome(error, spec, tables) for error in held_errors], dtype=np.int64)

    circuit = km.Circuit.from_file(args.circuit)
    syn_q, mbuc_b, _ = v.validate_registers(circuit, spec)
    basis_output = simulate(circuit, syn_q, mbuc_b, syn, spec, args.batch_size)
    held_output = simulate(circuit, syn_q, mbuc_b, held_syn, spec, args.batch_size)

    samples = []
    for i, error in enumerate(errors):
        word = pack_values(syn[i], spec.degree) | constant
        output = pack_values(basis_output[i], spec.degree)
        samples.append((word, output))
    masks = recover_masks(samples, dimension + 1, dimension)

    def predict(word):
        x = word | constant
        result = 0
        for k, mask in enumerate(masks):
            if (x & mask).bit_count() & 1:
                result |= 1 << k
        return result

    status = []
    exact_masks = {}
    exact_bit_masks = {}
    for i in range(spec.n):
        bit_mismatches = [0] * spec.degree
        for j in range(len(held_errors)):
            word = pack_values(held_syn[j], spec.degree)
            actual_word = pack_values(held_output[j], spec.degree)
            predicted_word = predict(word)
            for b in range(spec.degree):
                bit = i * spec.degree + b
                bit_mismatches[b] += ((actual_word >> bit) & 1) != ((predicted_word >> bit) & 1)
        constant_value = 0
        for b in range(spec.degree):
            constant_value |= ((masks[i * spec.degree + b] >> dimension) & 1) << b
        kind = 'nonlinear'
        if not any(bit_mismatches):
            kind = 'affine' if constant_value else 'linear'
            exact_masks[str(i)] = {
                'kind': kind,
                'constant': constant_value,
                'masks': [hex(masks[i * spec.degree + b]) for b in range(spec.degree)],
            }
        for b in range(spec.degree):
            if bit_mismatches[b] == 0:
                bit_constant = (masks[i * spec.degree + b] >> dimension) & 1
                exact_bit_masks[f'{i}.{b}'] = {
                    'kind': 'affine' if bit_constant else 'linear',
                    'constant': bit_constant,
                    'mask': hex(masks[i * spec.degree + b]),
                }
        status.append({'register': i, 'kind': kind, 'held_out_mismatches': sum(bit_mismatches),
                       'held_out_cases': len(held_errors), 'constant': constant_value,
                       'bit_mismatches': bit_mismatches})

    result = {
        'circuit': args.circuit,
        'basis_shots': len(errors),
        'held_out_cases': len(held_errors),
        'linear_or_affine_registers': [int(x) for x in exact_masks],
        'linear_or_affine_bits': sorted(exact_bit_masks),
        'registers': status,
        'maps': exact_masks,
        'bit_maps': exact_bit_masks,
    }
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)
    print('linear_or_affine', result['linear_or_affine_registers'])
    print('linear_or_affine_bits', result['linear_or_affine_bits'])
    print('held_out', len(held_errors), 'basis', len(errors))
    for row in status:
        if row['kind'] != 'nonlinear':
            print(row)


if __name__ == '__main__':
    main()
