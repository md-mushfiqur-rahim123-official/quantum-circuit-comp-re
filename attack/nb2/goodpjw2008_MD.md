## goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285

# QCC | Shorter Chemistry Loaders | LB 33.62285

**Version 50.** Our refit of Aaron Flouro's weights, again: channel-gauge rotations, SQP and Newton-CG, chemistry cost 244,309,440.86 (official verifier; version 49 244,316,574.14). Everything else is version 49: Aaron Flouro's Apache-2.0 bundle (`aaronflouro/vqcc-33-62172-bundle`: invsqrt `19ac00a3`, their 15 loaders and table) and konrad's DQI `3fb3bafb`. The sections below still build and check our own loaders (version 48); the cell after the invsqrt draw replaces the files.

**What this notebook does.** It takes maoxin123's newest chemistry (version 4: words and 15 angle loaders), replaces most of the
loaders with shorter ones of our own, gives new values to words that do not matter (dead words, see below), and refits the
weights (since version 39: Atakan Aldemir's public refit of our version 38 weights, refitted further; version 42 for the new words):

| Loaders | Public (maoxin123) | Our previous version | This version | Saved per pass |
|---|---:|---:|---:|---:|
| batch 12 | 217 | 209 | **209** | 8 |
| batches 3, 4, 9 and 10 | 217 each | 212 | **212** | 20 |
| batches 2 and 6 | 217 each | 213 | **213** | 8 |
| batch 8 | 211 | 205 | **205** | 6 |
| batch 13 | 211 | 206 | **206** | 5 |
| batch 14 | 211 | 205 | **205** | 6 |
| one pass (15 loaders) | 3,357 | 3,304 | **3,304** | **53** |

The loaders run twice, so the chemistry T count drops from 13,214 to **13,108**. The weights give λ_eff = **46.910271650**. The DQI is
**k

---

## Reproduction

Find the public files by sha256 and rebuild the chemistry table. Then build our loaders and check them on every address, rewrite the DQI (version 12 plus three rewrites by logiclab; the same file as in version 23), and run the unmodified official verifiers on every file. Finally write `submission.zip`.

---

## Credits and thanks

Most of the circuits here are other people's published work. We re-solve ten of the fifteen chemistry loaders, rebuild four more
for the changed words, and rewrite eight gates of the DQI (five more rewrites are other people's).
Thank you all.

- **Syed Asad Ali** (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0) built the original inverse-square-root and DQI
  generator lines that both circuits come from. The NOTICE of that portfolio requires us to say so first.
  - **rithvikredrouthu / team "Shut up and Calculate"**: the invsqrt parent `d2148a7c` (37 qubits).
  - **tonylica (Tony Li)**: the DQI decoder `4b572141` (900 qubits), from "Quantum AI 32.85306 Ready", which this notebook
    rewrites in thirteen places. It builds on team ThemBones' decoder and on Atakan Aldemir, SomeJoint and James Day (jday96314).
- **Elias T.-H. Shieh (b05204047elias)**: **the invsqrt of this version, `4c903fac`** (36 qubits, 60,145.77): their deferred phase
  repair of maoxin123's `c52e0b94` (`c04bf1d0`, 60,159.25) and their second pass on it, from "VQCC 33.40 SOTA | Deferred Phase-Repair
  via Clifford Repayment" (2026-12-01; version 4 for the second pass; Apache-2.0). This notebook applies their three published patches
  to the embedded `c52e0b94`, then the seven edits of their second pass (the results are their files byte for byte).
- **maoxin123**: the 36-qubit invsqrt `c52e0b94` (60,566.49) that `c04bf1d0` rewrites, from their notebook "QCC 33.328 | 36-qubit
  invsqr