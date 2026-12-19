#!/usr/bin/env python3
import argparse
import json
from collections import Counter


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('circuit')
    parser.add_argument('--start', type=int, default=99500000)
    parser.add_argument('--stop', type=int, default=105500000)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()

    qinfo = {}
    names = {}
    with open(args.circuit) as f:
        for lineno, line in enumerate(f, 1):
            p = line.split()
            if not p:
                continue
            if p[0] == 'APPEND_TO_REGISTER' and p[1].startswith('q'):
                qinfo[int(p[1][1:])] = int(p[2][1:])
            elif p[0] == 'REGISTER':
                names[int(p[1][1:])] = p[2].strip('"')
            if lineno >= args.stop:
                break

    rows = []
    with open(args.circuit) as f:
        for lineno, line in enumerate(f, 1):
            if lineno < args.start:
                continue
            if lineno > args.stop:
                break
            p = line.split()
            if 'if' in p:
                p = p[:p.index('if')]
            if p and p[0] == 'CCX' and p[3] == 'q30':
                a, b = int(p[1][1:]), int(p[2][1:])
                r = qinfo.get(a)
                label = names.get(r, 'ANC') if r is not None else 'A'
                rows.append((lineno, label, a, b))

    labels = [row[1] for row in rows]
    transitions = Counter(zip(labels, labels[1:]))
    successors = {}
    for label in set(labels):
        choices = Counter({b: n for (a, b), n in transitions.items() if a == label})
        if choices:
            successors[label] = choices.most_common(1)[0][0]

    start = min(successors, key=lambda label: (-transitions[(label, successors[label])], label))
    cycle = []
    current = start
    while current not in cycle and current in successors:
        cycle.append(current)
        current = successors[current]
    if current in cycle:
        cycle = cycle[cycle.index(current):]
    index = {label: i for i, label in enumerate(cycle)}
    cycle_rows = [row for row in rows if row[1] in index]

    follow = 0
    for x, y in zip(cycle_rows, cycle_rows[1:]):
        a, b = x[1], y[1]
        follow += (index[b] - index[a]) % len(cycle) == 1

    positions = []
    if cycle_rows:
        t = index[cycle_rows[0][1]]
        positions.append(t)
        for x, y in zip(cycle_rows, cycle_rows[1:]):
            a, b = x[1], y[1]
            distance = (index[b] - index[a]) % len(cycle) or len(cycle)
            t += distance
            positions.append(t)
    present = set(positions)
    missing = [t for t in range(positions[0], positions[-1] + 1) if t not in present] if positions else []
    skip_distances = Counter(positions[i + 1] - positions[i] for i in range(len(positions) - 1))

    result = {
        'circuit': args.circuit,
        'line_range': [args.start, args.stop],
        'chain_starts': len(rows),
        'unique_control_pairs': len(set((row[2], row[3]) for row in rows)),
        'register_counts': dict(Counter(labels)),
        'top_transitions': [{'from': a, 'to': b, 'count': n} for (a, b), n in transitions.most_common(40)],
        'cycle': cycle,
        'cycle_length': len(cycle),
        'cycle_follow_transitions': follow,
        'cycle_follow_rate': follow / max(1, len(cycle_rows) - 1),
        'outliers': [row for row in rows if row[1] not in index],
        'absolute_span': positions[-1] - positions[0] + 1 if positions else 0,
        'skip_distances': dict(skip_distances),
        'missing_positions': [{'absolute': t, 'outer': t // len(cycle), 'register': cycle[t % len(cycle)]} for t in missing],
        'missing_by_register': dict(Counter(cycle[t % len(cycle)] for t in missing)),
    }
    with open(args.output, 'w') as f:
        json.dump(result, f, indent=2)
    print('chain_starts', len(rows), 'cycle_length', len(cycle),
          'follow_rate', result['cycle_follow_rate'], 'span', result['absolute_span'],
          'missing', len(missing))
    print('cycle', cycle)


if __name__ == '__main__':
    main()
