#!/usr/bin/env python3
"""Config optimizer: exact score decomposition + (R,B,C,beta) grid search.

score = lambda_eff * T_total * Q_total (lower better)
T_total = angles_toffoli (loader circuits) + outer + inner + givens (SpinFreeData_V1)
Q_total = persistent (heur + J*brot) + max(heur_temp, angles_temp)
Areeb baseline: R=9,B=127,C=45,beta=7, loader T=?, Q=128.
"""
import sys, math
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
import numpy as np
from dfthcsos.scoreinfra.costs_prepare import SpinFreeData_V1, QR, QI

N, CHI = 76, 10
LE_AREEB = 46.86219
SCORE_AREEB = 244110304.13

def heur(R, B, C, beta):
    m = SpinFreeData_V1(R=R, B=B, C=C, N=N, chi=CHI, beta=beta)
    o, i, g = int(m.outer_state_prep()), int(m.inner_state_prep()), int(m.givens_rotations())
    oq, iq = m.outer_state_prep_qubit_cost(), m.inner_state_prep_qubit_cost()
    o_p, o_t = int(oq['persistent']), int(oq['temporary'])
    i_p, i_t = int(iq['persistent']), int(iq['temporary'])
    T = o + i + g
    Q = (o_p + i_p) + max(o_t, i_t)
    return dict(outer=o, inner=i, givens=g, T=T, heur_Q=Q,
                heur_persistent=o_p + i_p, heur_temp=max(o_t, i_t))

# ---- areeb decomposition ----
h = heur(9, 127, 45, 7)
print('AREEB heuristic:', h)
# areeb score = le * (angles_T + h.T) * (35 + h.heur_persistent + max(h.heur_temp, angles_temp))
# unknowns: angles_T, angles_temp. angles Q total = 128 (at cap)
print('T*Q needed for score:', SCORE_AREEB / LE_AREEB)
# assume angles_qubits=128: total Q=128 -> angles_T = score/(le*128) - h.T
aT = SCORE_AREEB / (LE_AREEB * 128) - h['T']
print(f'implied angles_toffoli = {aT:.0f} (loader toffolis, forward+reverse)')

# ---- grid search over (R,B,C,beta) at fixed total rank terms ----
print()
print('Shape sweep at fixed R*B*C ~ 51435 (areeb total terms), beta=7:')
rows = []
for R in (3, 5, 7, 9, 11, 13, 15):
    for C in (45, 40, 35, 30, 25):
        B = 51435 // (R * C)
        if B < 8:
            continue
        try:
            hh = heur(R, B, C, 7)
        except Exception as e:
            print(R, B, C, 'ERR', e)
            continue
        rows.append((R, B, C, hh['T'], hh['heur_Q'], hh['outer'], hh['inner'], hh['givens']))
rows.sort(key=lambda r: r[3])
print(f'{"R":>3} {"B":>5} {"C":>3} {"T_heur":>7} {"Q_heur":>6} {"outer":>6} {"inner":>7} {"givens":>6}')
for r in rows[:20]:
    print(f'{r[0]:>3} {r[1]:>5} {r[2]:>3} {r[3]:>7} {r[4]:>6} {r[5]:>6} {r[6]:>7} {r[7]:>6}')
