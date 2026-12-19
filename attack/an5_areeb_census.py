from collections import Counter
import re
ops = []
with open('/tmp/ccx_all.txt') as f:
    for line in f:
        p = line.split()
        if len(p) >= 5 and p[1] == 'CCX':
            ops.append((int(p[0]), int(p[2].split('.')[0]), int(p[3].split('.')[0]), int(p[4].split('.')[0])))
n = len(ops)
# 1) ops where an S register (0..69) is a CONTROL — BM/EEA reads S
s_ctrl = [k for k,(o,a,b,t) in enumerate(ops) if a <= 69 or b <= 69]
print('CCX with S-reg as control:', len(s_ctrl), 'of', n)
if s_ctrl:
    print('opid range of S-ctrl ops:', ops[s_ctrl[0]][0], '->', ops[s_ctrl[-1]][0])
    # distribution over 20 buckets
    B = 20; lo, hi = ops[s_ctrl[0]][0], ops[s_ctrl[-1]][0]
    cnt = Counter((ops[k][0]-lo)*B//(hi-lo+1) for k in s_ctrl)
    print('S-ctrl bucket dist:', [cnt.get(i,0) for i in range(B)])
# 2) target regs > 144 (outside work regs) — the mbuc/sweep zone?
tg = Counter(o[3] for o in ops)
hi_t = {r:c for r,c in tg.items() if r > 200}
print('targets >200:', len(hi_t), 'total CCX there:', sum(hi_t.values()))
# 3) gaps between consecutive opids — big gaps = section boundaries
gaps = [(ops[k+1][0]-ops[k][0], k) for k in range(n-1)]
big = sorted(gaps, reverse=True)[:10]
print('biggest opid gaps:', [(g, ops[k][0]) for g,k in big])
