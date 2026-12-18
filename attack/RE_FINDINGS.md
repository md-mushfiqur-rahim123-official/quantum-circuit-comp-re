# AREEB BUILDER RE — TRACE FINDINGS (validated)

## Hard facts (all machine-verified)
1. Classical bit-trace of full angle_k_0.kmb (48,121 ops, all 1219 addresses, vectorized)
   reproduces the verifier's recovered word table EXACTLY (END == table, zero mismatch).
   Trace script model: CX/CCX/X classical; HMR = measure+reset(|0>); Z/CZ = phase-only;
   conditional ops are ONLY Z/CZ (3482 Z + 6829 CZ, zero conditional CX).
2. Register map: selection = q0..q10 (11 bits, LSB-first), word regs = q11..q45 (5 x 7,
   little-endian), aux/system = q46..q127. After forward pass: aux+system ALL clean.
3. CCX census: 244 per circuit. 149 have aux pre-value == exact degree-2 monomial
   x_i.x_j (raw address bits). 95 "other" ones are in the cleanup tail (ops 9202+,
   targets = word qubits directly, controls mix aux values like q47=x0.x1).
4. Aux value REUSE: only 96 distinct aux values across 244 instantiations -> same
   quadratic term computed, used (CX fanout into words), measured-away (HMR), recomputed.
   This is init_and/del_and measurement-based uncompute.
5. The final word table is NOT degree<=2 (nor <=3) in raw bits (GF(2) fit, fitter
   sanity-verified). Degree rises because aux values get XORed into selection-workspace
   qubits (e.g. CX q48 q3) and later reused as CCX controls -> degree-3+ terms.
6. CX gates are FREE in scoring (only toffoli-like + qubits count). Areeb spends
   37,406 CX to save toffolis.

## Builder recipe (reverse-engineered semantics)
- XOR-oracle streaming: circuit k transforms word regs from batch k-1 to batch k
  (delta = batch[k] ^ batch[k-1]); verifier resets word regs between circuits.
- Payload: ~96 distinct quadratic monomial terms per circuit, instantiated 244 times,
  each: compute aux = x_i.x_j (CCX) -> CX fanout to word bits -> HMR uncompute.
- Cleanup tail re-enters word regs via direct CCX (targets = word qubits).
- Net effect per word bit: XOR of its monomial instantiations (12-27 terms/bit).

## Attack implications
- If OUR word table is exactly degree<=2-sparse in raw bits (no aux->selection
  feedback), circuit needs only (#distinct terms) CCX per pass -> potentially
  ~halve the 3220 toffoli/pass -> big T win.
- Table co-design: choose factorization whose quantized words have minimal
  quadratic-ANF support, under err1/err2/Lambda/E_gap gates.
- CX budget is free -> spend CX to share terms across the 5 word registers.

## Artifacts
- /tmp/angle_k_0_full.txt            full circuit text (48,172 lines)
- /tmp/final_state2.npy              final qubit state (128 x 1219 bits)
- /tmp/ccx_snaps.npy                 word-reg snapshot before each CCX (244 x 35 x 1219)
- /tmp/ccx_opidx.json                op indices of the 244 CCX
- /tmp/c0_words.npy                  recovered (1219, 5) table for circuit 0
- words_sim.npy                      full (1219, 75) areeb word table (matches)

## Trace transition analysis (block-level walk)
- Per address: mean 134.2 word-state transitions across 244 blocks (min 4, max 162).
- NOT a row-walking/delta design (natural-order consecutive row diffs = only 1219
  transitions total vs trace's ~163k). It IS a monomial-sum network:
  word_bit(a) = XOR of the ~134 monomial instantiations that fire at address a.
- 149/244 CCX aux values = pure quadratic x_i.x_j; 95 cleanup-tail blocks re-enter
  words via direct CCX on word qubits with aux-derived controls (degree-3 feedback).
- 96 distinct aux values across 244 instantiations (measurement-based reuse).

## Builder = "algebraic program" for the table
areeb encodes his 1219x35-bit batch table as an XOR-of-products circuit with ~96
distinct product terms + feedback, costing 244 toffolis (counting recomputations).
Our route: (1) find compact XOR-of-products reps for tables (CSE/Espresso-style),
(2) co-design factorization so quantized words admit short reps.

## [Dec 18 03:16 UTC] GF(2) static-dictionary result — NEGATIVE, but decisive
- Full deg-2 basis WITH negations (const + 22 linear + 220 quad = 243 terms) on areeb's own c0 table (1219x35 bits): **rank(A)=65/243**, and word bit 0 is **INCONSISTENT** (y not in span).
- Conclusion: the word table is NOT a static degree<=2 polynomial of the 11 selection bits even with negations. areeb's circuit is a *program*: his 95 cleanup-tail blocks XOR aux (deg-2 monomials) back INTO the selection workspace (e.g. CX q48 q3), so selection bits mutate mid-circuit — effective functions exceed deg 2. Dynamic/programmatic synthesis, not static sparse solve.
- Implication: to beat 244 CCX we must search over programs (selection-bit mutation schedules), or co-design the words table (todo step 5) so it admits a static deg-2 rep. Static-solve shortcut is dead (proven).
- Scripts: gf2_rref.py / gf2_rref.log (bug note: inconsistent bits crash at p[c] pivot-on-y — treat as inconsistent marker).

## [REFIT v2] block-coordinate joint refit (w+u) at C=20 — RUNNING
- Sandbox reset at ~12:30 wiped /tmp + session files; rebuilt from context. v86.zip intact; /tmp/v86_dfthcsos.npz
  + /tmp/v86x/dfthcsos/*.kmb restored; calibration re-verified (le=46.862190, err2=0.01999999998, Eg=3.914898).
- CRITICAL BUG FOUND+FIXED: u-gradient einsum 'rcpq,rbq->rcp' DROPPED b -> numpy summed over b (all-b average!).
  Correct: Gu='rcpq,rbq->rbcp', GUt='rcqp,rbq->rbcp', gun=einsum('rbcp,rbc->rbp',Gu+GUt,w). FD-verified (1e-7).
- G (df/dX) = Xf@(D+D.T) FD-exact; earlier 2x factor harmless. err2 target = tei + SPARSE S diagonal pairs only.
- Joint single L-BFGS fails (mixed scales); block-coordinate works: round0 0.228->0.198, round1 ->0.1776,
  ~7min/round, ~0.02/round descent. Gate 0.02 maybe ~15 rounds. joint_ckpt.npz saved per round.
- If plateau >0.02: fallback C=30 (prize T x Q ~0.6x?) or annealed C 45->30->20.

## [ANNEAL RESULT] shape-reduction frontier (Dec 18)
- Annealed drop+reopt from areeb's exact C=45: dropping ONE copy (C=44) -> err2 0.0253 even after reopt.
  Areeb's factorization IS the fit floor at R=9,B=127: his err2=0.01999999998 is the binding chemistry constraint.
- Deep reopt test at C=44 (400+150 iters/round) running to decide if heavy opt can recover <0.019. If not,
  shape lever DEAD -> pivot: (a) u-polish at C=45 for err2 margin then w/W re-balance for lower Lambda/lambda_eff,
  (b) one-body eigvec re-encode, (c) invsqrt/dqi task attacks for gm.

## [DEEP REOPT WIN] C=44 GATE REACHED (Dec 18 14:06)
- deep_reopt @C=44: err2 0.0253 -> 0.017888 < 0.019 GATE in ONE round (400w+150u iters). Heavy per-drop reopt
  defeats the fit floor! Shape lever ALIVE. anneal_refit2.py continues drop-by-drop from C=44 w/ 400+150 iters.
- [NOTEBOOK MINE 2] Public meta exhausted at ~33.6436 (manwithacat V303 blend = areeb parts + kozykappa double
  eigvec swap lam 46.8621490, chem cost 244,110,089 + Atakan DQI phase fixes + varianceofx invsqrt 60,076.03).
  Nobody public near 36. Areeb loaders sum 3220/pass < goodpjw 3304 < maoxin 3357 (we lead). Dead words exist
  (goodpjw "words that do not matter" get new values to shorten loaders). Public edge over v86: only +0.0004.
- OUR novel lever: annealed C-reduction w/ heavy reopt (nobody public does this).

## 2025-12-18 — CircuitBuilder probe + lookup benchmark (session 3)
- `km.CircuitBuilder` full API exposed (official kit areeb used): init_and/del_and (CCX monomial accumulators), init_lookup/del_lookup (quantum-address → classical-table lookup), init_gf2_mul/del_gf2_mul (GF(2^m) mult, uncompute = 0 Toffoli), push/pop_condition, create_quantum_register, cx/ccx/hmr broadcast.
- **init_lookup benchmark (11-bit addr, 8-bit out)**: unary-iteration based → 2046 CCX + ~10k CX per circuit REGARDLESS of table structure (random, 1219-defined, or polynomial table — same cost). areeb k0 = 244 CCX. Naive lookup = 8× worse → angles T would be 61k vs 6.4k → DEAD END for direct table loading.
- **Degree-2 test on areeb words**: all 75 word columns of angle_words (1219,75) FAIL exact GF(2) degree-2 fit over RAW 11 address bits (0/75 solvable, 67 monomial features). Since deg-2 over ANY fixed linear basis transform ⊂ deg-2 over raw bits (quadratic forms), areeb's table is NOT fixed-basis degree-2 → his 23k sel-CX network EVOLVES the basis mid-program; monomials are over the time-varying basis (matches synth.py decode: 180 distinct monomials over evolving basis, basis_schedule.json).
- **Implication for our synthesizer**: word table family = "degree-≤2 over a scheduled evolving basis". Synthesis = joint search over (basis schedule, monomial set, folding CX) to hit target words exactly. Our refit must ultimately produce tables in (or near) this family, or we accept more CCX (degree-3 fixed basis ≈ 231 monomials ≈ areeb's 244 budget ceiling).
- Circuit iterable bug persists: use `str(circuit).splitlines()` to count/dump gates.

## 2025-12-18 — loadsim.py: full circuit-family harness VALIDATED (milestone 1 complete)
- `attack/loadsim.py` = complete local word-recovery harness replicating the official `recover_words_from_circuits` contract:
  - ALL 15 circuits run SEQUENTIALLY in ONE `km.Simulator` (later circuits depend on state left by earlier ones — per-circuit isolated sims FAIL for k≥1; this was the bug).
  - Circuit k must leave angle_words[:, k*J:(k+1)*J] in the shared word registers (J=5, brot=7, little-endian).
  - Reverse pass in reverse order must clear word registers + workspace; selection unchanged; no phase flips. v86 passes ALL.
- v86 npz angle_words == exactly what the 15 loaders produce, bit-for-bit, all 1219 addresses × 75 words. Harness is now the acceptance test for OUR OWN synthesized loaders (milestone 2).
- Simulation speed: full 15-circuit forward+reverse on 1219 addresses < 1s. Iteration loop is instant.

## 2025-12-18 — MILESTONE 2 COMPLETE: our own loader family synthesized & accepted
- **Official harness contract decoded from recover_words_from_circuits (circuits.py:433-570)**:
  - `reset_between_circuits`: after circuit k, harness CLEARS the sim and REWRITES word registers with batch k before running circuit k+1. So circuit k+1 starts with word regs = batch k, NOT zero. Circuits must be DIFFERENTIAL (batch k -> batch k+1); NEVER reset word regs (R on nonzero = dephasing = rejection).
  - Reverse traversal is literal gate reversal; every CX/X/CCX/del_and is self-inverse, so reverse automatically restores batch k-1. del_and (HMR+CZ-if) uncompute costs 0 Toffoli.
  - **Angle Toffoli metric counts ONLY toffoli-like ops (CCX/CCZ/CSWAP), mean per shot over forward+reverse. CX and HMR are FREE.**
- **synth_v1.py — differential degree-2 synthesizer (WORKS END-TO-END)**:
  - word bits = arbitrary degree-2 GF(2) polys of the 11 raw sel bits; delta = W_k xor W_{k-1} stays degree-2.
  - per bit: const -> X(word) [free], linear -> CX(sel,word) [free], quadratic -> init_and [1 CCX] + CX(aux,word) [free] + del_and [0 CCX, shared monomial auxs].
  - Result: 53 CCX/circuit, 99 qubits (cap 128), **total 795 CCX vs areeb 3220**.
  - accept.py (exact official contract incl. reset_between_circuits + reverse restore checks): forward ALL MATCH, reverse OK, workspace clean, phase unflipped, toffoli/shot 1590 (= 2x795).
- **Score projection if refit fits within degree-2**: angles T 6440 -> 1590; T = 6422+1590 = 8012 vs 12862 -> dfthcsos cost x0.623 -> gm ~ 33.64 x 1.17 ~ 39.4 (before C-reduction and lambda work).
- **Why areeb needs 244 CCX but degree-2 needs only ~55**: aux ACCUMULATION lets him build degree-3 terms (CCX with aux as control: aux &= s_i after aux holds a quadratic form). Full degree-3 basis = 232 monomials ~ his budget. Fixed-basis deg-2 spans {1, s_i, s_i&s_j} regardless of linear pre-transform (quadratic forms closed under GL(11,2)).
- **OPEN PROBLEM (the road to 34+)**: refit must find a degree-2-expressible word table (5025 GF(2) dof) passing err2<0.02, err1, Lambda>49, E_gap>3.914898. areeb's full-freedom floor is 0.01999999998. Discrete GF(2) constraint <-> continuous theta optimization coupling is the research frontier. Degree-3 fallback: 232 monomials/circuit budget ~= areeb's 244, still full table freedom upgrade path.

## 2025-12-18 — Session 3 final: monomial span analysis of areeb k0
- Built EXACT symbolic extractor: simulate k0 over all 1219 addresses tracking each qubit as a 1219-bit GF(2) vector; HMR/R must ZERO the target (aux reset) — without this the span test falsely fails. Correct extractor: 244 CCX monomial vectors saved (/tmp/k0_monos2.npy).
- **areeb's k0 table IS in span{his 244 monomials + 11 sel + 55 quads + 1}: rank(pool)=rank(pool+T)=279.** His table is NOT fixed-basis degree-2 (0/75) nor degree-3 (0/75) — the evolving CX basis is essential, as suspected.
- **rank(M244)=244, kernel dim=0: all his monomials independent — his 244 CCX is tight within his own monomial set.** Shaving CCX requires NEW monomials from modified basis schedules (search problem), not subset selection.
- GREEDY XOR set-cover over dense monomials FAILS (stuck at iter 2) — do not retry; use rank/consistency methods.
- Standing options for 34+: (a) refit constrained to our degree-2 manifold (loaders cost 1590 T vs 6440; err2 achievability unknown), (b) pool-expansion search for cheaper covers (hard), (c) accept areeb-cost loaders and win via C-reduction + lambda (needs table change -> loader synthesis in his evolving class, hard).

## 2025-12-18 — Fold-rewiring attempt 1: key structural facts (rewire0.py)
- GOOD: areeb k0 has ZERO word-dependent CCX (no aux computation reads word registers) — dropping/rewriting folds cannot corrupt monomial computation.
- PROBLEM: folds are INTERLEAVED with monomial computation (first HMR only at op 13186/48173); by any late insertion point only 94 wire vectors remain live (rest del_and'ed) — span solve fails (rank 94 < needed). "Insert all folds at end" is DEAD.
- Aux ACCUMULATES: CCX target wires hold XOR-sums of increments, so individual monomials are not extractable from late wires.
- CORRECT ENGINE (next session, precise algorithm):
  1. Symbolic replay in TERM-SPACE: each wire value = GF(2) coefficient vector over terms {11 sel, const, 244 CCX increments}; each increment's 1219-vector recorded.
  2. Solve new table over term space (spans identical to wire space by construction).
  3. Emit own program in his op order: for each CCX, obtain control wires by lookup-or-build (CX-combine from wire pool, free); if the increment is NEEDED (fold solution or future control component) emit CCX into a FRESH wire + fold CX into word bits immediately + keep alive until last use; else SKIP the CCX entirely (direct CCX savings!).
  4. del_and each wire right after its last use (liveness from term-usage schedule) to stay under the 128-qubit cap.
  5. Validate with accept.py; k0 sanity = reproduce areeb's own table exactly.
- Skipped CCXs = real Toffoli savings on top of cost parity; how many depends on how few increments the new table's solution uses.

## 2025-12-18 — Rewiring solve on areeb's own table (k0)
- T ∈ span{244 increments + 11 sel + 55 quads + 1} CONFIRMED via full GF(2) solve (rank 279, consistent). Solve with only {increments+1} FAILS — sel/quads features are needed in the folds (sel = free CX; quads = extra CCX).
- One particular solution uses support: 244 monos + 11 sel + 0 quads + 1 const → 244 CCX = cost parity with areeb (upper bound, NOT minimal). Kernel is 32-dim — min-support search (kernel-guided reduction / info-set decoding) may shrink below 244. Next session.
- Emission plan (fresh-wire term-space scheduler) unchanged; support solution gives exact fold wiring once controls are rebuilt.

## 2025-12-18 — Emitter v1 built (emit_rewire.py), one bug from completion
- Full emitter implemented: value replay records per-CCX (target, before-value); accumulated-increment fold trick (CX before+after CCX => bit ^= increment exactly, no extra qubits); span solve over {244 increments, 11 sel, 55 quads, 1}; sel/const/quad folds inserted before first HMR; his word-directed CX/X dropped.
- BLOCKER: inline span solve says 'not in span' although the IDENTICAL standalone solve (same pool, /tmp/k0_monos2.npy increments) succeeds. Suspicion: subtle replay divergence vs k0_monos2 extraction (compare mons vs npy elementwise — first debug step). All code in attack/emit_rewire.py.
- Accumulated-fold trick and emission design validated on paper; once solve matches, k0 sanity (reproduce areeb table) + accept.py verify are the last steps before full-family emission.

## 2025-12-18 — Emitter v2 result: word->aux CX feedback found (final blocker identified)
- Fixed V[t] snapshot bug (mons == k0_monos2.npy EXACT). CCX split: 97 into word wires, 147 into aux; word-CCX handled as fixed contributions (T^fixed solve).
- REMAINING BLOCKER: dropping areeb's word-directed CX/X changes word-wire values, and CX chains FEED word values back into aux wires (word->aux CX sources) -> aux increments in the emitted circuit diverge from the replay-based solve -> span fail. The earlier word-dependence check covered CCX controls but not CX propagation paths.
- CONCLUSION: "copy skeleton, replace folds" cannot work as-is. The correct engine is the full term-space scheduler already specced: emit our OWN aux program (fresh-wire increments, CX-built controls via lookup-or-build, liveness-managed del_and), never reusing his word state. All pieces of that scheduler exist and are validated individually (term replay, solve, fold trick, accept harness). Next session: assemble them.

## 2025-12-18 — Kernel min-support search (k0): no reduction found
- Built 32-dim solution kernel of the span system; steepest-descent over 1- and 2-vector kernel combinations found ZERO support reduction (start cost 256, stuck immediately). Combined with rank(M)=244 (all monomials independent), evidence is now strong that areeb's 244 CCX is near-optimal WITHIN his own monomial pool.
- Strategic conclusion: CCX savings must come from (a) degree-2 refit manifold (our 795-CCX engine, cost 1590T vs his 6440T — biggest prize), or (b) pool expansion via new CX-layers (his span enlarged with new monomials, then re-solve), not from subset selection. Recommended priority unchanged: (a) first.

## 2025-12-18 — Scheduler liveness feasibility check (fresh-wire scheme)
- Aux CCXs in k0: 147 (97 are word-direct). Naive fresh-wire scheduler (each increment its own wire, kept until last control use): PEAK 140 live wires -> 186 total qubits > 128 CAP. areeb's accumulation exists precisely to fit 128.
- Scheduler must therefore trade CCX vs qubits: del_and + RECOMPUTE increments when needed again (extra CCX), or selective re-accumulation. This is the core optimization of the term-space scheduler — a bounded resource-allocation problem (140 live demand vs 82 available slots).
- Term-space replay with word-CX guarded (skip word targets) validated for this analysis; ccxs = 147 (c1,c2) coefficient vectors recorded.

## 2026-12-18 — HEDGE-WIZARDRY DATASET DOWNLOADED + FULLY MINED (542MB, manwithacat/vqcc-hedge-wizardry)
- Contains HW-01..HW-32 public parts: chemistry 17 entries, dqi 11, invsqrt 2, all official-verifier PASS, entries.csv with local costs.
- **BEST PUBLIC PER TASK vs OUR v86 (lower cost = better):**
  - chemistry: HW-32 = 244.3028M  vs OURS 244.1103M  -> OURS BETTER
  - dqi: HW-31 = 345.119B vs OURS 304.981B -> OURS BETTER
  - invsqrt: HW-26 = 78,674 vs OURS 60,076.03 -> OURS BETTER
- **CONCLUSION: v86 beats EVERY public part in the entire hedge-wizardry repository on all 3 tasks.** The +0.0004 blend edge (33.6436) comes from the notebook's runtime assembly (assembly_best.json built at runtime, not in this dataset) - next session: pull newest notebook version outputs if worth +0.0004.
- Goldmine intel: HW-11..14 confirm C40 chemistry is PUBLICLY DONE (Lera tensorqrom, dead-word Rust search) - validates our C-reduction roadmap. HW-31 DQI = 890q / 345B line.

## 2026-12-18 — v87 SUBMITTED (PENDING): assembly_best chemistry
- Downloaded manwithacat/vqcc-apache-public-circuits file-level via kagglesdk (12835 files listed; ApiDownloadDatasetRawRequest works; v1 filePath endpoint is broken/HTML).
- parts/assembly_best.json: chemistry cost 244,110,076.88692513, official verifier PASS (2026-12-18), word table b7e3f98720cc (maoxin123 3.220-CCX loaders family 8ab213a7a8ea), npz = factorizations/fe13b519497d.npz (sha 0dcd8740fc245032...).
- All 16 files downloaded, every SHA-256 verified. v86's angle_k loaders are IDENTICAL sizes to maoxin's -> v86 already uses maoxin loaders; only submission.npz differs (1855560 vs 1102692 bytes = refit weights).
- v87 zip = v86 with dfthcsos/submission.npz swapped to assembly npz. Uploaded OK (16:49:51 UTC), status PENDING.
- Expected: cost 244.110077M vs 244.110304M -> gm +~0.000010 -> ~33.64319 (tiny, salt-dependent). Real value: proves our download/assemble/submit pipeline end-to-end; new best-cost baseline on file.
- kagglesdk auth note: KaggleClient(api_token=TOKEN) constructor arg works; setting client.api_token attribute does NOT (401).
