# QCC | Past the One-Norm Kink | LB 33.6436

> **Version 27 (18 December): the archive of the leading notebook.** Version 26 scored **33.64305**. Two changes lead the list on 18 December. In the DQI, Atakan Aldemir's [Cost Surface and Phase Checks](https://www.kaggle.com/code/atakanaldemir/qcc-cost-surface-and-phase-checks?scriptVersionId=384068869) modified all three phase producers of ViberTeam's region-based decoder `d601314d`, restoring the signs of the omitted products, and Areeb Ali's V96 decoder keeps nine cached products and the second phase rewrite (`3792b58e`; 316,058.66 Toffolis per shot at the default salt, −15.69 against `d601314d`). In the chemistry, Kydyrbek Kozykorpesh's [double eigenvector swap](https://www.kaggle.com/code/kozykappa/vqcc-33-64319-double-eigenvector-swap) refits the Gauge-Prox weights across a second change of the error_1 eigenvector assignment (`d0911166`: λ_eff 46.862149047, chemistry cost 244,110,089.22, −214.90 against the table `e6984b4a` of version 26, +9.9·10⁻⁶ in the score). James Barlow (manwithacat) assembled the three in V303 of [The Real $150K Was the Friends We Made](https://www.kaggle.com/code/manwithacat/the-real-150k-was-the-friends-we-made?scriptVersionId=384429158) (archive `f4c6fcd0`), which scored **33.64356** and heads the score-sorted list of public notebooks on 18 December, with copies by Areeb Ali and Mizero Lucky Gall. This version submits all 18 files of that archive byte for byte (the invsqrt `f926b359` is unchanged from version 26), so the board draws the same test shots and the score should be the same, **33.64356** (expected); on equal scores the list puts the older notebook first. The DQI is read byte for byte from an attached output of those notebooks and checked by SHA-256.
>
> **Version 26 (17 December): the circuits of the leading notebook.** Version 25 scored **33.63900**. Two new circuits lead the list on 17 December. Atakan Aldemir's [Cost Surface and Phase Checks](https://www.kaggle.com/code/atakanaldemir/qcc-cost-surface-and-phase-checks) V26 (Apache-2.0, on Syed Asad Ali's generator) changes varianceofx's invsqrt `eea0b104` of versions 23 to 25: one measurement-controlled CCZ is replaced by a parity decomposition into three existing products, with a distributed Z/CZ correction (invsqrt `f926b359`; official cost 60,076.03 at the default salt, −18.00 against `eea0b104`). ViberTeam's [q26z-alder19](https://www.kaggle.com/code/anazemcev/q26z-alder19) V1 (anazemcev, Apache-2.0) rebuilds t

---

## 1. The leading public notebooks, member by member

The score-sorted public list of 3 December, about 04:00 UTC. We downloaded each notebook's latest output and hashed every member of its `submission.zip`. Chemistry tables are compared by their arrays; λ_eff and the chemistry cost come from the official verifier. A notebook whose output we could not read is listed with the files its text names.

| list | notebook (author) | public LB | invsqrt | DQI | chemistry weights | λ_eff |
|---:|---|---:|---|---|---|---:|
| 1 | [alex chilton, *33.62 LB: Which Circuits Survive Private Salt?*](https://www.kaggle.com/code/alexchilton/33-62-lb-which-circuits-survive-private-salt) | 33.62315 (same files as ozertuu) | `19ac00a3` | `3fb3bafb` | HW-32 `a15f8e88` | 46.862715071 |
| 2 | [Ertuğrul Özer, *VQCC 33.62315 SOTA Apex*](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62315-sota-apex) | 33.62315 | `19ac00a3` | `3fb3bafb` | HW-32 `a15f8e88` | 46.862715071 |
| 3 | [manwithacat, *VQCC Hedge Wizardry Notebook*](https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook) | 33.62307 (same files as areebbb) | `19ac00a3` | `6f292c66` | HW-32 `a15f8e88` (theirs) | 46.862715071 |
| 4 | [Areeb Ali, *Trim the Loader, Tune the Circuit*](https://www.kaggle.com/code/areebbb/qai-trim-the-loader-tune-the-circuit-33-62307) | 33.62307 | `19ac00a3` | `6f292c66` | HW-32 `a15f8e88` | 46.862715071 |
| 5 | [prvsiyan, *Verifier-Guided Quantum Circuit Optimization*](https://www.kaggle.com/code/prvsiyan/verifier-guided-quantum-circuit-optimization) | 33.62285 | `19ac00a3` | `3fb3bafb` | goodpjw2008 v50 | 46.863982856 |
| 6 | [Asterios Panoras, *33.62285 and how we reached here*](https://www.kaggle.com/code/asteriospanoras/qcc-lb-33-62285-and-how-we-reached-here) | 33.62285 (files named in its text) | `19ac00a3` | `3fb3bafb` | goodpjw2008 v50 | 46.863982856 |
| 7 | [goodpjw2008, *QCC, Shorter Chemistry Loaders*](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285) | 33.62285 | `19ac00a3` | `3fb3bafb` | goodpjw2008 v50 (ours) | 46.863982856 |
| 8 | [jinusun, *Slack-Tightened Chem + Audit*](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit) | 33.62317 (new, 03:27 UTC) | `19ac00a3` | `3fb3bafb` | HW-32, slack spent | 46.862628693 |
| | **this notebook, version 6** | **33.62344** | `19ac00a3` | `3fb3bafb` | **smoothed one-norm refit** | **46.861527858** |

**What the table says.**

- **One set of circuits.** Every l

---

## 2. What one unit of each lever is worth

The score is the geometric mean of reference / cost over the three tasks. Every cost is a product of resources:

- chemistry: **Q · T · λ_eff**, with Q and T fixed by the loaders and the table's shape;
- invsqrt: **Q · (Toffoli-equivalents per shot)**;
- DQI: **R(ε) · Q² · (Toffolis per shot)**.

A relative change x of one cost therefore moves the score by a factor (1 + x)^(-1/3). The table uses the official verifier outputs of the files below; the verification cell in section 4 recomputes it live.

| task | one unit | cost | score |
|---|---|---:|---:|
| chemistry | one Toffoli fewer per loader pass (T 12,872 -> 12,870) | -0.0155% | +0.00174 |
| chemistry | one copy fewer in the table (C 45 -> 44: 81 Toffolis), if the gates allowed it | -0.6293% | +0.07072 |
| chemistry | lambda_eff lower by 0.001 (a refit) | -0.0021% | +0.00024 |
| invsqrt | one Toffoli-equivalent fewer per shot | -0.0599% | +0.00670 |
| invsqrt | one qubit fewer (36 -> 35) | -2.7778% | +0.31674 |
| dqi | one Toffoli fewer per shot | -0.0003% | +0.00004 |
| dqi | one qubit fewer (900 -> 899) | -0.2221% | +0.02489 |

The weights have now been refit five times on the same words. Together the five refits moved the board by less than one chemistry Toffoli would. This notebook's refit is the last cheap step we can see. The next real one is a shorter loader, a cheaper invsqrt shot or a DQI qubit. One copy fewer in the table (C − 1) would be worth more than all the refits together. At these words, though, error_2 cannot reach 20 mHa with one copy fewer. jinusun's audit found that, and so did ours: minimising error_2 alone over the weights from an eigen-truncated start reaches 20.55 mHa with 44 copies, against 19.58 mHa with 45.

---

## 3. Our improvement: a refit that smooths the one-norm

**The problem.** The words (and so the 15 loaders, Q and T) are fixed. The weights `W` (9 × 127 × 45) and `H2_I` (9 × 45) are free, and they enter the cost only through

$$\lambda_\text{eff} = \sqrt{E_\text{gap}\,(2\Lambda - E_\text{gap})}, \qquad \Lambda = \underbrace{\textstyle\sum |\mathrm{eig}(h_1')|}_{\Lambda_1} + \underbrace{\tfrac14 \sum_{\rho c} \big(\textstyle\sum_b |w_{\rho b c}| + |W_{\rho c}|\big)^2}_{\Lambda_2},$$

subject to three gates: error_1 ≤ 20 mHa, error_2 ≤ 20 mHa, E_gap ≥ its floor. At the optimum all three are active, so a refit slides along a 51,837-dimensional surface.

**Why gradient refits stop.** Λ₂ is a squared one-norm, so it has a kink wherever an entry of `w` is zero. At the HW-32 point several thousand entries sit at zero or within 10⁻⁶ of it. A step that moves one of them across zero changes the slope of the objective. Methods that keep the sign pattern fixed and release zeros one test at a time are stuck there. That covers our own active-set SQP (version 50), Newton-CG, and augmented-Lagrangian L-BFGS-B on split variables. From the HW-32 point our SQP failed its line search at every iteration. jinusun's audit found the same at our version-50 point ("a KKT point").

**Smoothing.** We replace |w| by √(w² + ε²) − ε. The objective is then differentiable everywhere, so the zero entries no longer pin the step. All 51,840 coordinates move together, and an entry can leave zero (or cross it) without a release test. We then let ε fall, and at ε = 0 the exact objective is back. At every ε:

- an L-BFGS direction is taken on the **reduced gradient**: the gradient projected on the tangent space of the three gates, with all 51,840 coordinates free;
- every trial step is followed by a **Gauss–Newton restoration** onto the gates (error_1 = error_2 = 0.02 − 4·10⁻¹¹, E_gap = floor + 2·10⁻¹¹, to 8·10⁻¹²), so **every accepted point is feasible**;
- the Armijo test uses the smoothed objective. The **exact** λ_eff (true one-norm) of every accepted point is also computed, and the best exact point is kept.

The method has two moving parts: the smoothing and the restoration. Section 5 has the code. The same model runs the whole continuation, and it agrees with the official verifier to about 10⁻¹² on both tables.

**A second kink (version 2).** At the end of the version-1 continuation one eigenvalue of h₁' sits within 10⁻⁸ of zero (the next smallest is 3.9·10⁻⁴ away). Λ₁ = Σ|eig(h₁')| and 

---

## 4. Reproduction: the 18 files, the official verifiers, `submission.zip`

Every input is found by its SHA-256, wherever it is mounted. Attach:

- the competition data (verifiers and kickmix);
- Aaron Flouro's dataset [`aaronflouro/vqcc-33-62172-bundle`](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle) (the invsqrt, the 15 loaders, their table);
- Konrad's dataset [`konradbhopenottaken/qcc-light-mu-selector-dqi`](https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi) (the DQI `3fb3bafb`);
- since version 22, Ertuğrul Özer's dataset [`ozertuu/quantum-sim-linalg-cache`](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache) (its `dqi.kmb` is Atakan Aldemir's V23 DQI `e24f98be`, submitted as published until version 23 and in versions 24 and 25 with one pair of commuting CX gates swapped by a byte patch; only that file is used; since version 26 it is kept as the lineage);
- since version 27, the output of James Barlow's notebook [`manwithacat/the-real-150k-was-the-friends-we-made`](https://www.kaggle.com/code/manwithacat/the-real-150k-was-the-friends-we-made) or of its copies [`areebbb/qai-beyond-the-quantum-frontier-33-64356`](https://www.kaggle.com/code/areebbb/qai-beyond-the-quantum-frontier-33-64356) and [`mizeroluckygall/quantum-circuits-friends-best-public-picks-fast`](https://www.kaggle.com/code/mizeroluckygall/quantum-circuits-friends-best-public-picks-fast) (attached as notebook inputs; the `dqi.kmb` inside their `submission.zip`, Areeb Ali's V96 DQI `3792b58e`, is submitted byte for byte; only that member is used);
- in version 26, the output of ViberTeam's notebook [`anazemcev/q26z-alder19`](https://www.kaggle.com/code/anazemcev/q26z-alder19) or of Sargis Khachatryan's [`avazaku/gauge-prox-sign-copy-qrom`](https://www.kaggle.com/code/avazaku/gauge-prox-sign-copy-qrom) (attached as notebook inputs; the `dqi.kmb` inside their `submission.zip`, ViberTeam's region-based DQI `d601314d`, is submitted byte for byte; only that member is used).

Since version 10 the first cell below embeds the chemistry: the loaders that differ from Aaron Flouro's (compressed; since version 13 only those six, his nine others come from his bundle) and the table (as an exact difference against Aaron Flouro's table, byte planes), each checked by SHA-256. kalidenaiarys's guarded DQI splices (version 9) and the splices of the later DQI edit (version 13: Thomas Gamet's Experiment 166, 15 splices; since version 14: Vladislav Lavr

---

## 5. The refit, runnable

The cell below holds the whole method: the model of λ_eff and the three gates, and the smoothed continuation. The model computes error_2 from 1,143 × 1,143 Gram blocks instead of the 76⁴ tensor, and error_1 with the verifier's eigenvalue matching. With `RUN_REFIT = False` (the default) it only checks the model against the official verifier results above, on Aaron Flouro's table and on the submitted one. Set `RUN_REFIT = True` to run the continuation from any table at its own words, followed by `OWL_ITERS` iterations of OWL-QN on the exact one-norm (version 4). One iteration takes about 1 to 2 seconds on 4 CPU cores; the result is written to `/kaggle/working/refit/` and checked by the official verifier.