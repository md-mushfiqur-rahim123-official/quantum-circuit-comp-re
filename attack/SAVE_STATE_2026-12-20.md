# Save state — 2026-12-20 (v88 NEW BEST)

## Scoreboard
- **LB best: 33.64355** (v88, ref 60143869, COMPLETE)
- v86: 33.64319 | RezOps plateau: 33.64373 (-0.00018 gap)
- Top-5 threshold: 36.07 | R floor: 1.19126

## v88 recipe (reproducible)
1. `cat v86.zip.part-aa v86.zip.part-ab > /tmp/v86.zip` (sha256 ce706ae0…)
2. unzip → swap `dqi.kmb` with dataset `manwithacat/vqcc-apache-public-circuits: circuits/dqi/3792b58e1a6c.kmb` (Q=900, tof 318,856)
3. `zip -q -r -0 /tmp/submission.zip dqi.kmb invsqrt.kmb dfthcsos`
4. `KAGGLE_API_TOKEN=$(cat /workspace/s6e12/.kaggle_token) kaggle competitions submit -c google-verifiable-quantum-circuit-compilation -f /tmp/submission.zip -m "..."`
5. Poll: `attack/tools/check88.py`

## Next levers (priority)
1. v3 reversible BM machine (ixor_gf2_mul 63T dirty-accumulate; forward-only ~294k T budget < 309k) — target T<309k vs areeb 318,871
2. T4 refit / price-words (+0.1–0.3)
3. ACC1 alive-register (+0.51, unverified at 900q)
4. New chem factorization (biggest unknown)

## Env (post-restore)
- kaggle CLI: `/workspace/qvenv/bin/kaggle` + `KAGGLE_API_TOKEN` env
- kickmix parse: `/usr/bin/python3.13` + PYTHONPATH (see v88_receipt.json env_notes)
- v86dir rebuilt at /tmp/v86dir; fallback dqi: 8f08c3fc24d0.kmb (318,862T)
