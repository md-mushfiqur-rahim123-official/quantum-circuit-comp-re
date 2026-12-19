# T4 Chemistry Kit (dfthc-refit) — Colab GPU runbook

Target: lower our chemistry cost = `lambda_eff × T × Q` (= 244.11M, already better than the
public frontier 249.09M) by refitting the DF-THC weights on our fixed angle words, and pricing
word moves. Machine-verified state (our own local verifier run, shots=1):

- (R, B, C) = (9, 127, 45), brot = 7, 15 xor-in loaders, 405 qubits, 12,862 Toffoli
- error_1 = error_2 = 20 mHa − 2e-11 (gate-saturated), E_gap = floor + 3e-11 (gate-saturated)
- lambda_eff = 46.86219, Lambda = 282.433, score = 244,110,030.49
- `conventions` PASSED with manwithacat/vqcc-tools dfthc-refit v1.8.0-dev: all 15 slots
  xor-in, fwd/rev correct; `refit` and `price-words` supported; `plan`/`replan` REFUSED
  (free-range top bits — expected, ignore them).

## What runs where

- `refit` = PyTorch weight refit on fixed words → new `submission.npz`, loaders copied.
  **This is the GPU job (T4).** It optimizes exactly the verifier's own metrics with the
  gates, so every run it accepts is a strict improvement.
- `price-words` = KKT shadow prices + priced word-move table (CPU, minutes).
- `lowcache` = exact low-cache floor per loader (CPU, fast).

## Colab T4 setup (one cell)

```python
!git clone --depth 1 https://github.com/manwithacat/vqcc-tools.git /content/vqcc-tools
!git clone --depth 1 https://github.com/md-mushfiqur-rahim123-official/quantum-circuit-comp-re.git /content/ourrepo
# competition verifiers (kickmix + dfthcsos + FCIDUMP) — attach the competition data in Colab,
# or pull it with kagglehub:
import kagglehub, os
d = kagglehub.competition_download('google-verifiable-quantum-circuit-compilation')
print(d)  # find verifiers/ + kickmix/ inside, set the two env vars below to those paths
!pip -q install kickmix  # if the data's kickmix folder is not on sys.path
```

## The commands (validated on our family; brot=7 is already patched into t4kit/family_v86)

```bash
cd /content/vqcc-tools/tools/dfthc-refit
export VER=/path/to/verifiers/dfthcsos     # the dfthcsos verifier dir (has FeMoCo76o113e.fcidump)
export KM=/path/to/kickmix                 # dir with kickmix.so (or pip-installed: drop --kickmix-dir)
FAM=/content/ourrepo/attack/t4kit/family_v86
R=/content/run1                            # NEW dir per run, never overwrite

python dfthc_refit.py conventions $FAM --kickmix-dir $KM --verifier-dir $VER --out $R/conventions.json
python dfthc_refit.py refit       $FAM $R/refit1 --verifier-dir $VER --kickmix-dir $KM --cuda
python dfthc_refit.py recover     $R/refit1/dfthcsos --verifier-dir $VER --out $R/recover1
python dfthc_refit.py price-words $R/refit1/dfthcsos --recover-dir $R/recover1 --verifier-dir $VER \
    --rank-drop 4 --refit-method penalty --out $R/price1
python dfthc_refit.py lowcache    $R/refit1/dfthcsos --verifier-dir $VER --out $R/lowcache1
```

Run several `refit` seeds in parallel (T4 has enough VRAM for a few), keep the best
`score` from each run's local-verify JSON, then:

1. Sanity-check the best family locally (any CPU): `python dfthcsos/verify.py <family> --shots-per-address 4`
2. Assemble v88 = v86 with the new `dfthcsos/` and submit.

## Notes / gotchas (all hit and fixed in this sandbox)

- Our `submission.npz` had NO `brot` field; the tool then assumes Lera's brot=8 and crashes.
  `t4kit/family_v86/submission.npz` already carries `brot=7` (the verifier ignores extra fields).
- Do NOT run the tool with `python -I` (their README suggests it): `-I` drops PYTHONPATH and
  kickmix stops importing.
- `refit` only accepts strict improvements and re-verifies with the official metrics, so any
  output family it writes is safe to keep.
- Gates are saturated (error/E_gap at the boundary by design); expect small λ_eff gains per
  refit — the value is in stacking many accepted refits + rank-drop word moves.
