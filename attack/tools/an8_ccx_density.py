from collections import Counter
c = Counter(); n = 0
with open('/tmp/dqi.kmx') as f:
    for i, line in enumerate(f, 1):
        if i < 82000000: continue
        p = line.split()
        if p and p[0] == 'CCX':
            n += 1; c[(i - 82000000) // 500000] += 1
print('total CCX after 82M:', n)
for b in range(0, 101):
    lo = 82000000 + b*500000
    print(f'{lo/1e6:.1f}M-{(lo+500000)/1e6:.1f}M: {c.get(b,0)}')
