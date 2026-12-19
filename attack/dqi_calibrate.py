#!/usr/bin/env python3
"""Calibration: reference decoder Q/T at several scales (machine-verified numbers).

Run: PYTHONPATH=comp/kickmix:comp/verifiers ./.venv/bin/python attack/dqi_calibrate.py

Measured (Dec 19):
  m=4095 n=70 deg=12: Q=1893  T=5,725,461   (areeb: Q=900, T=318,871 -> 79x cheaper)
  m=127  n=14 deg=7:  Q=322   T=170,256
  m=63   n=10 deg=6:  Q=229   T=93,623
  m=31   n=6  deg=5:  Q=160   T=43,843      verifier PASS (0 errors, 1024 shots)
"""
import sys

sys.path.insert(0, '/workspace/quantum/comp/kickmix')
sys.path.insert(0, '/workspace/quantum/comp/verifiers')
import kickmix as km  # noqa: F401
from dqi.dqi_reference_circuit import build_reference_circuit

for (m, n, deg) in [(31, 6, 5), (63, 10, 6), (127, 14, 7)]:
    c = build_reference_circuit(m, n, deg)
    st = c.operation_statistics()
    print(f'm={m} n={n} deg={deg}: Q={c.num_qubits} T={st.num_toffoli_like:,} ops={len(c):,}')
