## ahmedberatozer/quantum-ai-df-thc-group-compression

# Quantum AI — v23: maoxin123's 24.94 base, three exact gains, and what 24 agents ruled out

Our base is maoxin123's [LB 24.94 | Chem weight refit on Syed loaders](https://www.kaggle.com/code/maoxin123/lb-24-94-chem-weight-refit-on-syed-loaders),
with Atakan Aldemir's cheaper [17-product DQI file](https://www.kaggle.com/code/atakanaldemir/qcc-17-product-dqi-reuse-at-892-qubits) in place of its `b4bbf86d`.
On that base we made one exact change per task. Together they add **about +0.0003** to the geometric mean (24.94137 to 24.94165 at the default salt), which is small.
This round's larger output is the list of what we measured and ruled out, further down, so that nobody has to repeat it.

Every file is located by its SHA-256 and checked again after the copy; the unmodified official verifiers then run inside this notebook at their full default shot counts.

| Task | Circuit | Qubits | Ratio (reference / cost) |
|---|---|---:|---:|
| invsqrt | yoyobar's `c17971af` with one phase block moved to free gates (ours) | 62 | 21.2469 |
| dqi | Atakan Aldemir's 17-product file with MAIDANG's four chains rebuilt on it | 892 | 65.215 |
| dfthcsos | Syed Asad Ali's (8, 143, 44) table and loaders, maoxin123's weights refit further | 427 | 11.1978 |

Geometric mean in this notebook's run: **24.94165**. The DQI ratio depends on the verifier's seed, because rare decoder failures enter through the
repetition factor R. This file shows no failures at the two salts we ran; the DQI section gives the

---

## Results of this run

All values below come from the official verifiers in this run (salt `notebook-verification`).

---

## What changed from the base

Costs at the verifier's default salt, the one the public leaderboard uses, from the official verifier on each exact file.

| Task | Base file | Base cost | This file | Cost | Change |
|---|---|---:|---|---:|---|
| invsqrt | `c17971af` | 97,746.90 | `87cb9aa9` | 97,744.88 | 16,383/524,288 fewer Toffolis per shot, exact expected value |
| dqi | `7b6cbb92` | 374,755,600,651 | `77bace9d` | 374,751,757,175 | 4 fewer Toffolis, same 892 qubits |
| dfthcsos | `63d2c7bc` | 299,667,341.53 | `afe042b5` | 299,666,272.97 | λ_eff 46.8927604 → 46.8925932, same words and loaders |

Geometric mean: 24.94137 → **24.94165**. This is the verifier's number on our machine, not a leaderboard score.

---

## FeMoCo chemistry: Syed's table and loaders, a further weight refit

The (R, B, C) = (8, 143, 44) table, its angle words and the fifteen angle circuits are [Syed Asad Ali](https://www.kaggle.com/code/syed3000/vqcc-own-circuit-portfolio-notebook)'s, on [Lera's (marculera) pipeline](https://www.kaggle.com/code/marculera/df-thc-10x-compact-groups-from-the-hamiltonian), Ahmed Berat Özer's progressive rounding and Atakan Aldemir's π-gauge. The weights began as [Isabe11aM00re](https://www.kaggle.com/code/isabe11am00re/qcc-v66s33w-submission)'s and reached this table through the refit chain in [maoxin123's notebook](https://www.kaggle.com/code/maoxin123/lb-24-94-chem-weight-refit-on-syed-loaders), using heliosli's refit and manwithacat's `dfthc_refit`. `U`, `H1_I`, `Hsym_lower`, `tree_edges`, `angle_words` and all fifteen circuits are byte-identical to the base here.

**Our change: a further refit of `W` and `H2_I`.** First block SQP, then Newton steps with the exact Hessian on the active face, with working sets for the sign bounds, releasing the zeros that violate their L1 interval. λ_eff goes from 46.8927604 to 46.8925932; 41,152 of 50,336 entries of `W` and 352 of `H2_I` move, 83 zeros are released and 540 new ones appear. All three gates sit 3·10⁻⁹ Ha inside their limits, so a different BLAS shouldn't push them over. The last accepted Newton step was still gaining about 10⁻⁵ in λ_eff, with its inner CG at the iteration limit, so this isn't a local optimum, and more steps are a