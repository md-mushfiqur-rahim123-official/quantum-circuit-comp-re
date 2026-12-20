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

## [Dec 18 18:30 UTC] C=44 candidate chain — results so far
- Theta encoder BUILT+VALIDATED (encode_c44.py): backward-pass inverse Givens on areeb's tree,
  roundtrip 7.8e-16 exact; words range [0,127] (mod-128 wrap for theta=2pi).
- deep_ckpt C=44 continuous err2=0.017888 BUT quantized err2=0.0673, err1=0.2957, Lam=294.4,
  E_gap=5.08 -> lam_eff 54.43 (areeb 46.86). Quantization gap + gate failures are the blockers.
- Per-row lattice projection (theta_opt stage1): NO improvement — rounded-exact backward angles
  are already a local opt; quantization error is inherent to the continuous target.
- wB-only (395 params) CANNOT fix err1 (stalls 0.2576). FD-verified wb_opt-style grads.
- areeb KKT-tightness PROVEN (wb_areeb.py): at his exact point, wB-only Lam reduction breaks
  err1 immediately (0.020000->0.0203+). NO free win without new theta/circuits.
- gate_joint.py ENGINE BUILT: joint (w,wB,u2) lambda_eff-min with err1/err2/E_gap penalties,
  full analytic grads, FD PASS 10/10 (rel<=2e-6). Running as daemon at C=44 (gate_ckpt.npz).
- KEY STRUCTURE: npz W/H2_I are data-only; circuits (kmb) encode ONLY theta (angle_words).
  Any u2 change => new circuits => synthesizer (term-space scheduler) is on critical path.
- Gate check math: verifier computes gates from QUANTIZED angle_words only (U in npz is
  dequantized echo). aw range [0,127], brot=7, theta=word/64.

## [Dec 19 03:05 UTC] gate_joint C=44 basin result + C=45 attack started
- C=44 from deep_reopt basin, 14 rounds K-escalation: FINAL le=47.2664, e1=0.01883 (pass),
  e2=0.03485 (stuck), Eg=3.9174 (pinned at floor). L-BFGS converged rd10-13 frozen.
- Basin Pareto frontier: (e2=0.018, le=54.4) <-> (e2=0.035, le=47.3). At gate e2<0.0195 this
  basin needs le~54 — C=44 LOSES to areeb (46.86) in this basin. C-reduction alone is NOT a lever.
- C=45 attack running: gate_joint from areeb's exact point (le=46.8622, e1=e2=0.0200).
  If a direction reduces le with e1,e2 brought under 0.0195 -> submittable win (needs new circuits).
- gate_ckpt naming now per-C (gate_ckpt_C{C}.npz).

## [Dec 19 late] LOADER SYNTHESIS ATTACK — machine-tested, 3 routes CLOSED (honest negatives)
Toolchain rebuilt after env reset (judge/synth/tree_opt lost; kickmix+verifiers+areeb_extract survived).
KEY DISCOVERY: .kmx is a TEXT format (km.Circuit(text)); full verifier contract read from
comp/verifiers/dfthcsos/scoreinfra/circuits.py: circuit k = XOR oracle f_k(a) = batch_k ^ batch_{k-1};
J=5, brot=7, selection exactly 11 qubits; Z_POW banned; HMR corrections via Z/CZ-if-bit; cost =
mean toffoli-like per shot over forward+reverse. kickmix km.Circuit.from_file parses areeb .kmb directly
(k0: 48121 instr, 244 CCX, 37406 CX, 6829 CZ, 3482 Z, 147 HMR, 13 X; sum over 15 circuits = 3220/pass = 6440 T ✓).
1. VALUE-LEVEL CSE: extracted all 244 CCX control/values per circuit (loader_extract.py, /tmp/ld_k*.npz).
   ALL 244 value vectors per circuit DISTINCT -> zero CSE slack. Areeb's loader is value-tight.
2. DEPENDENCY-AWARE REMOVAL (loader_plan.py): kept-subset feasibility = controls of kept steps in
   span(A,1,prior kept) + outputs in span(all kept). Greedy backward removal: 244 -> keep 244 (ZERO removable).
   His dependency chain is rigid; no subset smaller works with HIS intermediate set.
3. RANK BOUND: outputs' GF(2) span rank = 35/circuit, +address-linear 46 -> AND-count lower bound 35/circuit
   (525 total vs areeb 3220). BUT achievable requires beating the AND-closure constraint.
4. AND-CLOSURE GREEDY (loader_synth.py): from scratch (12 free vectors), greedy product selection;
   residual rank stuck at ~25+ after 10 steps, 60s/step — products of span elements don't close the gap
   cheaply. Raw-basis ANF (zero-extension) union = 2036 monomials, chain cost 9217 — far worse than 244.
   areeb's evolving-basis + feedback construction is FAR better than naive ANF; closing 35-vs-244 needs a
   genuine program-synthesis breakthrough (extension freedom 829 points + GL(11,2) basis search) — open research.
5. CORRECTED EARLIER CLAIM: outputs are NOT degree<=2 in raw address bits. The "35/35 bits fit deg<=2"
   result was an RREF bug (pivot landed on the augmented column, false consistency). Proper rank test:
   rank([F|t]) = rank(F)+1 for ALL 35 bits of ALL 15 circuits (rank V2 = 65 on the 1219-domain).
   Every output = deg-2 base + higher-degree corrections (areeb's feedback trail).
CONCLUSION: chem loader (6440 T, 50% of chem T) is areeb-tight; no quick splicing win. Remaining routes:
  (a) deep program synthesis (open research, uncertain), (b) invsqrt algorithm replacement (36q NR phasing,
  score = Q*C, tol 2^-24/sqrt(x) relative — real algorithmic optimization, tractable but days),
  (c) dqi loader structure (691947 bits, 4165 regs — str() OOMs; needs chunked analysis).
Tools committed: loader_extract/loader_plan/loader_synth/loader_poly2/loader_reuse/probe_poly2/config_opt.

## [Dec 19 night] INVSQRT attack — machine-tested, CLOSED (areeb tolerance-saturated)
- Reference generator (nr_reference_circuit.py) at default Precision: 7735 toffoli, 260 qubits,
  model error 2^-25.07 — areeb's hand-built circuit: 1781 toffoli, 36 qubits (4.4x cheaper than reference).
- Full-domain error probe (invsqrt_probe.py, 3.13M x in 7s via kickmix): areeb's worst |err|/tol = 0.9988
  at x=484 — he sits at 99.88% of the tolerance budget. ZERO precision slack to mine.
- True-liveness analysis (backward dataflow, HMR=kill): max concurrent live scratch = 14, zero mergeable
  pairs -> Q=36 is minimal for his schedule. Q 36->35 (=-2.78% score) needs instruction REORDERING
  (schedule compaction), not just remapping.
- Remaining invsqrt lever: structurally different algorithm at same error (uncertain, research-scale).
- NOTE: reference's fixed_point_model + full-domain error eval = fast local tuning harness for ANY
  rewritten NR pipeline (numpy over 3.13M x in seconds). Use it before touching circuits.
STATUS: all three probed surfaces (chem loader, invsqrt, C=45 lambda) are areeb-tight.
Next frontier: dqi (900 circuits, 691947 bits, 4165 regs — str() OOMs; needs chunked Circuit API analysis).

## [Dec 19 late night] DQI opened — score formula + areeb census (THE remaining frontier)
- dqi.kmb = 1GB, 132,048,862 instructions, static toffoli 936,501 (312,167 CCX + 6,704 CCZ),
  EXECUTED mean 318,871/shot. Ops: CX 38.9M, BIT_INVERT 54.8M, BIT_STORE0 12.2M,
  PUSH/POP_CONDITION 11.29M pairs(!), CZ 1.77M, HMR 80,621 + R 40,741, SWAP 557k.
- Registers: S0..S69 (quantum syndromes, 12b) + E0..E4094 (classical MBUC inputs, 12b) = 4165 x 12.
- Score = R(eps_plus) x Q^2 x T; areeb R~1.19 = Clopper-Pearson statistical penalty at 0 failures
  (eps_plus ~ -ln(delta)/N = 88.7/102400) -> R is FIXED for everyone, no lever.
- LEVERS: T (318,871 executed toffoli/shot) and Q^2 (900^2; -1 qubit = -0.22%).
- CONDITIONED-GATE MASTERY: static 936,501 -> executed 318,871 = only 34% of his gates fire on an
  average shot. areeb's edge = hand-written conditional assembly (11.3M conditioned blocks).
- CCX concentrates on E0..E~70 (E0: 49,206 static) — per-position membership logic, register-repeated
  structure suspected -> cross-register CSE opportunity UNTESTED.
- kmx dump at /tmp/dqi.kmx (2.9GB) for streaming analysis; per-register census scripts inline in session.
NEXT: extract per-position boolean membership function f(M_j) (12->1 bit), find minimal circuit,
compare against areeb's per-position cost; then liveness for Q; then conditioned-block restructuring.

## [Dec 19 end] DQI structural map (session close)
- Block scan: first 20M instructions touch ZERO E-registers (pure S/workspace phase); ALL 312k CCX
  live in the last 40% of the 132M-instruction stream (deciles 6-9).
- CCX min-E histogram: E0-9: 174,130 / E10-19: 55,406 / E20-29: 36,693 / ... / E60+: ~3,300 —
  TRIANGULAR decay = Reed-Solomon parity signature S_i = sum_j e_j alpha^((i+1)j).
- Working hypothesis: areeb processes syndrome-position pairs in a triangular schedule with heavy
  conditional gating; per-pair logic is GF(2^12) membership/parity, NOT random boolean — an
  algebraically-aware rewrite (shared membership circuits, factored parity) is the attack vector.
- kmx dump: /tmp/dqi.kmx (2.9GB, rebuildable: PYTHONPATH=comp/kickmix kickmix to_file kmx, 41s).
- Session tools for dqi live inline in session logs; formalize into attack/dqi_*.py next session.
VERDICT: dqi = the 2.8% frontier; requires deep GF(2^12) decoder RE across 132M instructions.

## [Dec 19 night+] DQI CONTRACT FULLY DECODED (verifier source read end-to-end)
- TASK IS A PHASE ORACLE, not a decode-output circuit. Per shot the verifier WRITES:
  S0..S69 (quantum qubits) = syndrome of sampled error e (weight k in 0..35, prob w_k^2,
  mean k~17.4), E0..E4094 (CLASSICAL bits b) = M_j field elements. Circuit must:
  (1) restore S exactly, (2) return every other qubit to |0>, (3) apply global phase
  (-1)^sum_j popcount(e_j & M_j). Z_POW banned. eps gate: 0 errors in 102,400 shots.
- So the circuit must DECODE e from S (reversible RS decode in superposition), compute the
  masked parity with CLASSICAL M, apply phase, and uncompute. This is why 312k CCX exist.
- Reference implementation = Proos-Zalka reversible EEA RS decoder (dqi_reference_circuit.py,
  647 lines): synchronized EEA, n_iters division rounds, GF(2^12) multiply-add on poly regs,
  degree/metadata counters, halting counter, Chien-style evaluator alignment. Areeb = optimized
  version of the same family.
- SCORE = R(eps_plus) * Q^2 * T. Q = circuit.num_qubits = 900 (840 S + 60 ancilla).
  T = MEAN toffoli-like/shot = 318,871 = static CCX(312,167)+CCZ(6,704) — CONDITIONED GATES
  ALL FIRE on an average shot (earlier '34% fire' was wrong: 936,501 was a different static
  census incl. other ops). Conditioned blocks (49,037 CCX inside PUSH/POP) are NOT a skipping
  lever on average; they exist for correctness structure.
- MEASURED NEGATIVES (machines, not guesses):
  * Zero CCX/CX touch S-register qubits as CCX operands: ALL 318,871 toffoli targets/controls
    are on classical-bit registers; targets concentrate on 75 workspace bit-regs (E0..E~74);
    remaining 4020 E regs are control-only (loaded M_j values via 1.41M 'CX q if b' + 5586 X-if-b).
  * Qubit census: all 900 qubits used, none deletable. Ancilla liveness (q840..q899): ALL 60
    live across the whole decode region (82.3M-132.1M) — no interval merge, Q=900 packed.
    Q reduction requires a decoder rewrite with fewer concurrent work qubits (each qubit = -0.22%).
  * Adjacent-cancel peephole (same CCX/CCZ twice with no intervening touch of its 3 operands,
    swapped-control included): 0 pairs in 132M instructions. Areeb's netlist is clean.
  * CCX operand motifs (bit-triple + reg-offset): 186,833 distinct over 316,867 ops; top motif
    only 344x — NO cross-register template repetition at this granularity. Triangular min-E
    histogram earlier = accumulation schedule, not a repeated-cell structure.
- WHERE THE T actually goes: 318,871 ~= Proos-Zalka EEA over n=70 syndromes: ~70 division
  rounds x GF(2^12) variable-variable multiply-add chains. Beating it = cheaper reversible
  decoder (algorithmic), not local optimization.
- LEVER MATH (honest): gm = (prod ratios)^(1/3). 34 needs gm x1.0106 -> dqi alone must give
  x1.0321 (T or Q^2 -3.2%). #1 needs gm x1.0942 -> dqi alone x1.31 (NOT enough alone; chem +
  invsqrt closed -> #1 needs new algorithmic breakthroughs on those too).
- Paths ranked: (a) decoder rewrite with fewer ancillas (Q 900->860 = -8.8% dqi, biggest single
  lever, research-scale); (b) cheaper EEA inner loop (variable x constant multiply instead of
  var x var where algebra allows); (c) acceptance-test structure of the MBUC (M_j classical,
  phase linear in e) — maybe compute phase DURING decode to skip the separate evaluator pass.
- Tools committed: attack/dqi_E_scan.py (register-map + stream census), /tmp/ccx_all.txt
  (318,871 CCX with reg.bit operands, rebuildable).

## [Dec 19 night++] KICKMIX SEMANTICS CRACKED + REFERENCE CALIBRATED (decoder work begins)
- CORRECTION of previous entry: ALL 318,871 toffoli-like gates are PURE QUANTUM (3 q-operands
  each; 292,107 target S-range qubits, 20,060 ancillas). The earlier 'classical-bit decode'
  reading was a q/b index collision bug in the register map. Classical bits carry conditioning
  + measurement outputs only.
- HMR SEMANTICS (experimentally verified with km.Simulator): HMR q b on a Z-basis qubit with
  value v => measured bit b = RANDOM (50/50), tracked shot phase multiplied by (-1)^v
  DETERMINISTICALLY, qubit reset to |0>. Verified: v=1 -> 100% phase flips across all shots,
  v=0 -> 0%. This is the MBUC primitive: quantum-computed value -> deterministic phase +
  free qubit release (value info is DESTROYED except as phase — cannot recover it later).
- NEG-if-b: builder.neg_if(b) emits 'NEG if b' = direct global-phase write from a classical
  bit. builder.z(km.b) also emits NEG-if. CZ/CCZ accept km.b legs (conditioned phasing).
- areeb's phase mechanism observed in-stream: CX-network computes parity into a qubit ->
  HMR (phase (-1)^parity, random bit) -> 'Z qX if b' applies the extracted phase sign onto
  other live qubits / or NEG-if paths. 309 bare NEG total.
- REFERENCE CIRCUIT BUILT (build_reference_circuit(4095,70,12), 4s):
  Q = 1,893 qubits, T = 5,725,461 toffoli-like, 86,051,014 ops. Saved /tmp/dqi_reference.kmb.
  AREEB = Q 900 (-52%), T 318,871 (-94.4%) => areeb is ~79x cheaper than the official
  reference. He did NOT just tune the reference; he rebuilt the algorithm around MBUC.
- AREEB STRUCTURE MAP (2M-line chunks):
  * Lines 0-82M (62% of stream): ZERO CCX, ZERO HMR. 11.29M PUSH/POP_CONDITION blocks +
    38.9M CX-on-bits + 54.8M BIT_INVERT + 12.2M BIT_STORE = per-shot CLASSICAL preprocessing
    of M (masks, branch conditions) — completely FREE in T.
  * Lines 82M-132M: quantum decode. CCX density peaks at chunks 92M (34.5k), 114M (33.5k),
    128M (20.6k). HMR == CCX counts exactly in chunks 100M/102M (16,290/16,290, 16,420/16,420)
    = paired compute-then-measure cycles.
  * All 70 syndrome registers are HMR-measured repeatedly (S6: 9,121x, S13: 4,721x, S14: 4,685x,
    S1/S2/S4/S7/S8/S21: ~4,600-4,900x, others 300-900x) — S doubles as scratch; repeated
    compute-measure-reset cycles extract phase factors and free qubits mid-algorithm.
  * 60 ancillas (q840-899): only 20,060 CCX touch them; they live the whole decode region.
- INTERPRETATION: areeb's algorithm = EEA whose nonlinear control flow (degree updates, swaps,
  halting) runs CLASSICALLY on measured bits via condition branches; only the GF(2^12) linear
  algebra stays quantum. The measured values contribute deterministic phase factors; the
  random measurement bits select classical branches (PUSH_CONDITION) so each shot only pays
  the toffolis of its own branch. This is why executed mean (318,871) << static (318,877 is
  coincidentally close, but branch-selective firing is the point of the 11.3M blocks).
- OUR DECODER PLAN (ranked):
  1. Reimplement MBUC-style RS decoder from scratch with CircuitBuilder primitives
     (gf2_imul/init_gf2_inverse/gf2_phase_by_product/unary_iteration/flip_if_*): same
     architecture class as areeb, our own schedule. Validate on small (m,n) first
     (e.g. m=31,n=6,degree=5 via --m/--n flags of the verifier), then scale.
  2. Exploit: degrees/measured values classical => free control flow; keep live quantum set
     minimal (target < 60 ancillas); push every possible nonlinear decision into classical
     branches.
  3. Levers once correct: Q (each ancilla saved = -0.22%), T (branch pruning, cheaper GF
     multiply-add chains).
- Verifier quirks learned: score uses circuit.num_qubits (declared), T = mean fired toffoli
  over 102,400 shots, eps gate = 0 errors (deterministic circuits only), batch 256,
  seed = sha256(kmb bytes) (+salt) — circuit bytes change the TEST CASES.

## [Dec 19 04:40] TARGET LOCKED: 34.00 gm. Decoder build started.
- LOCK: gm 33.64319 -> 34.00 needs gm x1.0106; dqi is the only open task => our dqi circuit
  must beat areeb's 900^2 x 318,871 by >= x1.0321 (Q or T or both).
- PIPELINE VERIFIED END-TO-END on small instance: build_reference_circuit(31,6,5) ->
  verify_submission_dqi.py --m 31 --n 6 --degree 5 => status PASS, 0 value/phase errors,
  score 2.014e9 (Q=160, T=43,843). Our build->verify loop works; attack/dqi_calibrate.py
  committed (calibration scales: (31,6,5)=160/43,843; (63,10,6)=229/93,623;
  (127,14,7)=322/170,256; (4095,70,12)=1893/5,725,461).
- PHASE APPLICATION IS FREE: for materialized e_j qubits, (-1)^popcount(e_j & M_j) = plain Z
  gates on e_j bits where classical M bit = 1 (Z on |v> = (-1)^v). No CCZ needed when e is in
  qubits. Areeb's 1.77M CZ + Z-if-b exist because he does NOT materialize e; he measures
  pieces and re-applies phases onto surviving qubits.
- ALGORITHM HYPOTHESIS (cost math): areeb T ~= 318,871. Berlekamp-Massey for n=70, l=35:
  ~70 iterations x discrepancy Delta = sum_i C_i * S_{m-i} (36 var-var GF(2^12) multiplies
  ~ 36x144 ANDs ~= 5,184) ~= 363k. MATCHES areeb's magnitude. EEA alternative (reference)
  costs 5.7M. Hypothesis: areeb runs BM with C and B-copy living inside the 840 S qubits
  (432+432=864 bits, +24 spilled to his 60 ancillas). TO CONFIRM by decompiling lines 82M+.
- OUR DECODER ROADMAP (locked):
  1. Tiny-instance own decoder (n=2,m=3,deg=2): single-error decode from scratch via
     builder GF primitives (init_gf2_inverse_with_scaffold, gf2_imul, flip_if_equal,
     init_and) + Z-mask phase + uncompute. PASS the verifier. [correctness foundation]
  2. BM-based decoder at (31,6,5) then (127,14,7): C,B in S-registers, measured degrees =>
     classical control. Compare T vs reference at each scale.
  3. Scale to (4095,70,12); optimize discrepancies (incremental Delta update, shared
     products), branch-prune; target T < 309k (=areeb x1.0321) and Q <= 900.
- S6E12 side quest status: quota 5/5 used today (Dec 19), best 0.83913, gold NOT reached.
  Watchdog alive, sleeping 10-min cycles.

## [Dec 19 05:00] OUR OWN DECODER v0.1 — VERIFIER PASS (first blood!)
- attack/our_decoder_tiny.py: built from scratch (no reference code), tiny instance (m=3,n=2,deg=2):
  Q=24, T=12, ops=237 -> verify_submission_dqi PASS, 0 value/phase errors, 1024 shots.
  Reference at same size: Q=75, T=9,582 -> our v0.1 is 798x cheaper in T, 3.1x in Q.
- Design (all-linear decode + zero-T phase): per position j: d_j = S1 ^ a^j*S0 (free CX nets),
  p_j = [d_j==0] (flip_if_equal), w_j = a^-j*S0 (free), g_j = <M_j,w_j> parity (free
  classical-controlled CX), phase = CZ(p_j, g_j) — CZ is NOT toffoli-like. Uncompute reverse.
  k=0 shots auto-handle (p all 1 but w=0 -> g=0 -> no-op).
- KEY BUILDER FACTS learned: gf2_imul(const) = free CNOT/SWAP in-place; gf2_iadd(offset,
  control=classical bit) = free 'CX if b'; init_and/del_and = 1 CCX + free HMR-based clear;
  init_gf2_inverse_with_scaffold + del_..._with_scaffold = inverse with ZERO uncompute toffoli;
  cz() accepts km.b legs (conditioned phasing); neg_if(b) = direct phase write.
- NEXT (locked): scale path = BM machine. l errors: C,B polynomials in quantum (fit inside S
  regs), measured degrees => classical control (free), discrepancy = var-var GF multiplies
  (the real T), Chien/Forney per position with gf2_phase_by_product (zero T) under classical
  condition on measured locator pieces. Milestones: (31,6,5) PASS beat 43,843 -> (127,14,7)
  beat 170,256 -> (4095,70,12) beat areeb 318,871.
## DQI areeb decode — round 2 (2026-12-19, machine-verified from /tmp/ccx_all.txt)
- Parsed 312,167 CCX (target-reg = field 5, `reg.bit`); 75 DISTINCT work registers, ALL 12-bit GF(2^12) (regs 70-144 range).
- 312k CCX / 63T-per-mul = ~4,954 GF(2^12) muls total. Areeb's whole decoder = ~5k muls.
- Register roles: r0-69 = S0-S69 syndrome inputs (must be RESTORED bit-exact); r70+ = GF workspace; E-regs = classical mbuc M masks.
- Gadget pattern observed (raw dump op 100317834+): CCX chains where each target becomes next control (AND-accumulate), terminated by CCZ phase gadget => phase computed as CZ-style parity, NOT materialized e vector (Q=900 too small for 49140 bits).
- Per-position cost ~76 CCX over m=4095 positions => Chien-style sweep: multiply-by-constant = FREE (CX network), zero-detection via 12-bit NOR CCX chains (~23 CCX/poly). Division per position impossible (315T); deferred/amortized.
- Verifier contract confirmed (verify_submission_dqi.py:370-392): val_err = S-registers diff OR junk ancillas; phase_err = phase-flip XOR expected parity(vals & mbuc[pos]); mbuc written as CLASSICAL bits pre-run. Phase part = parity of AND-sum => CZ(e_j[b], M_j[b]) pairs, ~free once e_j computed transiently.
- Budget: areeb T=318,871; we need <309k T => ~3.2% fewer muls (10k CCX = ~158 muls) OR fewer CCX per gadget.
- OUR PATH: BM from S (cascade v2 already passes small cases) + Chien sweep w/ free constant-muls + CZ phase. Classical op-count study next; target <=4,700 muls.

## [Dec 19 06:15 UTC] CLASSICAL DECODER PIPELINE VALIDATED 40/40 + cost model (bm_count.py)
- attack/bm_count.py: BM + Chien sweep + Forney on (4095,70,12), t=25..35 random shots — **40/40 exact (positions AND values)**.
- Bugs found+fixed en route: (1) Chien root test = (v == lam[0]) NOT v==0 (lam_0=1 term outside v); (2) off-by-one: test BEFORE step-multiply at each position; (3) omega = true convolution S(x)*Lam(x) mod x^nu; (4) Forney formula e = Omega(x)/Lam'(x) at x=alpha^{-pos} — CONFIRMED numerically (no X_j factor with this syndrome convention).
- Cost measured/trial: mul=3007 (63T) + inv=89 (315T) = 217,320T forward + Chien zero-test 4095x11 CCX = 45k -> ~262k forward.
- areeb full reversible circuit = 318,871T (~4,954 muls incl. uncompute). Our budget <309k.
- Reversibility caveat: mul-heavy parts cost ~2x (compute+uncompute) unless paired/peephole -> naive ~5-7k mul-equiv vs areeb 4,954. Gap closers: deferred inversion (89 inv -> ~8 batched = -25kT), BM delta/update op reduction, omega via BM byproduct, CZ phase free.
- Verdict: FEASIBLE but needs disciplined reversible engineering. Next: extend our_decoder_v2 cascade to full BM with deferred inversion, target <=4,900 mul-equiv reversible.

## [Dec 19 07:00 UTC] ixor_gf2_mul DISCOVERY + honest reversible budget (~294k < 309k) — GREEN LIGHT
- MACHINE-TESTED (/tmp/test_dirty_mul.py, d=5 AND d=12): `builder.ixor_gf2_mul(a,b,target=dst)` accumulates dst ^= a*b on a DIRTY target, bit-exact, NO del/temp needed. T=63 at d=12 (579 ops). (init_gf2_mul alone on dirty dst gives WRONG value — do not use; transient init+del = 2x63T wasteful.)
- v2's mul_xor (init+cx+del) pays 2x; ixor pays 1x. Since carry-less mul = pure XOR-of-ANDs, accumulate-into-accumulator needs no uncompute.
- Reversible budget (d=12, E[t]=31 measured from optimal_dqi_weights — t concentrated 27-35, no small-t shortcut):
  delta loop 1225x63=77k | BM update 550x63=35k | omega 1225x63=77k | coef+deferred-inv ~12k | forney ~4k | Chien zero-test 4095x22=90k | total ~294k T < 309k budget (areeb 318,871).
- Remaining risk: BM is branchy (data-dependent L-update) -> reversible needs both-branch + conditional logic; delta register final cleanup trivial. omega poly could also be replaced by Euclid byproduct if omega build overruns.
- Test 2 in dirty_mul 'FAIL' is a test-expectation bug (A*B^B*A cancels = correct); not a defect.
- NEXT: build our_decoder_v3 = full reversible BM (both-branch), ixor-based, deferred inversion; validate on (31,6,5) & (63,10,6) via verifier, then (4095,70,12) T-count projection.

## [Dec 19 07:40 UTC] areeb census: ALL 312k CCX inside 75 regs (=Q=900 exactly); S-regs Toffoli-untouched
- an5.py: ZERO CCX ops have S-register (r0-69) as control or target; ZERO targets >144. Entire Toffoli budget in regs 70-144 = 75x12 = 900 qubits = his Q=900 EXACTLY.
- Implication: S copied to workspace via CX (free); whole decoder = 75 GF(2^12) variables. Maska/classical mbuc read via CX/CZ too.
- v3 design wall identified honestly: branch-free static BM at n=70 costs delta 154k + update 309k (static loops) — m-shift is data-dependent so physical rotation needs controlled rotation (~88k+); naive totals 450-600k > areeb 318k. His EEA/BM must be structurally leaner.
- DECISIVE NEXT MOVE: simulate areeb's dqi.kmx classically on known-error inputs (kickmix sim ~6e10 inst/s vs his 132M ops = instant) and WATCH the 75 registers — empirically extract his algorithm (LFSR states, Lambda, sweep structure) instead of guessing.

## [Dec 19 08:30 UTC] AREEB CIRCUIT FULLY LOADED + EMPIRICAL PIPELINE BUILT (0.15s/shot!)
- km.Circuit.from_file('/tmp/dqi.kmx'): 13.7s load, Q=900, bits=691,947, T=318,871 EXACT. Full 4-shot sim in 0.6s: phase CORRECT, S restored.
- TRUE structure (an7.py, qubit-level census, supersedes earlier reg.bit misread): ALL 312,167 CCX are QUANTUM CCX on the 840 S-qubits + 60 ancilla qubits = 75 registers x 12 bits total. Decoder computes IN the S registers themselves and uncomputes back (S-restore). Masks = classical bits, feed via conditional ops. NO INFO_TAGs in kmx.
- Circuit line map: lines 0-82.3M = classical BIT_INVERT mask preprocessing (FREE, 0 Toffoli); 82.3M-132.1M = decode. T by stage: 82.3-85M: 13.6k (setup) | 85-95M: 78k (main algebra = ~1,240 mul-equivalents ~= Sigma-L of BM!) | 95-110M: 107k | 110-125M: 82k | 125M-end: 37.5k (cleanup).
- Prefix snapshot harness (/tmp/peek3.py): head -n L kmx -> prefix circuit -> known-error shot -> dump S0-69+ancilla. Snapshots: 85M: sparse startup (t=1: only S55,S68,S69 + anc); 95M/110M: ALL 70 S regs dense random-looking (transformed domain); 125M: dissolving (cleanup). Simple position-shift hypothesis for 95M state REJECTED (checked d in [0,4096)).
- Ancilla reg often holds 2304=0x900 early (constant marker?).
- NEXT: differential probing of the 85-95M stage (the 78k main algebra): vary t/pos/vals, identify the map; then 95-110M stage. EEA hypothesis fits stage sizes.

## [Dec 19 09:20 UTC] CCX density map + sweep anatomy (areeb dqi)
- an8.py full density (0.5M-line buckets): 86-89M LOW (~900/bucket) | 89-92M bursts | **92-93M SPIKE 30.8k** | 93-98.5M taper w/ 96.5-97.5M spike (22k) | **98.5-99.5M ZERO-CCX gap** (phase boundary!) | 99.5-105.5M UNIFORM ~4,100/bucket = Chien sweep (~12 CCX/position) | 105.5-119.5M variable (114-115M spike 16.3k) | 119.5-122M tiny (96/bucket) | 122.5-130.5M rising + spikes | tail cleanup.
- 99M prefix (algebra complete, pre-sweep): ALL 70 S regs dense, NONLINEAR in val (A^B != D probe), NOT a diagonal scaling of syndrome. Lambda not visible directly — state is a transform.
- Sweep anatomy (line 100.01M+): repeating 10-CCX chains, period ~447 lines, each CCX = CCX(anc_bit, S68_bit -> next anc bit); first CCX has BOTH controls in S68 (bit-pair product). = GF(2^12) multiply-gadget fragments ON S68 — S68 is the sweep's main work register. Ancilla qubits = gadget temps.
- Toolkit now: any prefix snapshot + differential probes + full-circuit sim (0.15s/shot).
- NEXT: (a) snapshot at 92M/96.5M/99M/114M boundaries; (b) identify what the 92M spike computes (30.8k T = ~489 muls); (c) trace S68 through the sweep = the evaluation polynomial.

## [Dec 19 restored sandbox] DQI prefix linear-map recovery — machine-verified
- Reassembled v86.zip: SHA256 ce706ae043493941d18591fa132284b8df9c50afe00361e89035e069d4f1f04f. dqi.kmb loads as Q=900, bits=691947, registers=4165, instructions=132048862, static toffoli-like=318871; kmx dump restored.
- Direct 4-shot simulation (verifier sampling, seed 42): value_errors=0, phase_errors=0, S restored. Batch toffoli-like=1,263,548 => mean 315,887 on these 4 shots only; this is NOT a full 102,400-shot average. Official CLI verification OOMed in the 5.9GB sandbox during hash/reaction-depth work, so direct Simulator checks were used.
- Added attack/tools/differential_prefix.py and attack/tools/recover_linear_map.py. Recovery uses 840 independent valid-error syndrome rows + zero input (841 affine rows), batch simulation, GF(2) back-substitution, and 64 held-out valid shots.
- 92M prefix: S68 and S69 are exact LINEAR functions of the input syndrome bits (zero constant). 0 mismatches on 840 basis + 64 held-out + 13 additional direct cases. S68 input support has 32 registers; S69 support is its even-indexed 16-register subset.
- 99M prefix, single-error inputs: S68 is independent of error value in the tested matrix and equals L(alpha^p) for a fixed invertible 12x12 GF(2) matrix L. Recovered from positions 0..11; 0/6 mismatches on held-out positions 12,13,20,100,101,5000. alpha^-p fit failed 6/6. L is dense and is NOT simple GF(2^12) multiplication or a single Frobenius term. Matrix and masks are in attack/dqi_prefix_linear_maps.json.
- 105.5M prefix: S68 was position-only in the tested value matrix, but no fixed affine map of alpha^p or alpha^-p fit held-out positions (5/5 failures for each tested form).
- 114.5M prefix: bits S6.10, S16.5, S38.7 are exact LINEAR functions with nonzero masks: 0/64 held-out mismatches and 0/7 additional direct-case mismatches. Their common input support is the odd-indexed 16-register set complementary to the 92M S69 even support; union with that even set equals the 92M S68 32-register support.
- 93M and 105.5M recovery found no nonzero linear/affine bit maps on the tested valid shots; several other bits were constant-zero on those shots only. No universal constant claim is made.

## [Dec 19 sweep census] 32-register zero-test cycle — machine-verified
- Full 99.5M-105.5M sweep operation census: CCX=47,347, CCZ=4,201, HMR=41,574, PUSH_CONDITION=54,592, POP_CONDITION=54,592. Earlier “S68 is the main sweep register” is superseded: S68 is one of 32 work registers in the cycle.
- Added attack/tools/sweep_chain_census.py. It scans CCX chain starts targeting ancilla q30: 4,027 starts and 34 distinct control pairs. The dominant successor graph derives a 32-node cycle: S32,S33,S28,S29,S24,S25,S20,S21,S16,S17,S12,S13,S8,S9,S68,A,S64,S65,S60,S61,S56,S57,S52,S53,S48,S49,S44,S45,S40,S41,S36,S37 (A = 12-bit ancilla work register).
- 3,956/4,025 cycle-row transitions follow that cycle (98.2857%). Cumulative cycle reconstruction spans 4,097 positions with 71 missing positions: 67 distance-2 skips and 2 distance-3 skips. Every one of the 71 surrounding intervals was scanned and has ZERO CCX touching the missing register; these are real omitted gadgets, not alternate-target detections.
- S68's repeated block is a 12-bit zero test: X-flipped CCX AND-accumulate over bits 0..10, X on bit 11 + CCZ q81 q809 q96, then HMR-based uncompute. It occurs 118 times. Reconstructed S68 omissions are at outer indices 1,2,4,8,16,32,55,64,110,128; each corresponding interval has zero S68 CCX.
- Raw cycle, counts, missing positions and verification summary: attack/dqi_sweep_cycle.json.

## [Dec 19 15:10 UTC] v3 ARCHITECTURE SYNTHESIS — HMR + linear-restore kills the 2x uncompute fear
Sandbox recovered; state restored from git (3e05d38). v86.zip reassembled (SHA256 ce706ae0... EXACT match). dqi.kmx rebuilt from areeb_extract/dqi.kmb (Q=900, T=318,871).
- KEY INSIGHT (combining sweep census HMR=41,574 + linear-map findings): areeb's cleanup is only ~37.5k T for 318k compute because work qubits are MEASURED+RESET (HMR), not uncomputed. Legal in this competition because the verifier tests CLASSICAL shots (measurement invisible on basis states; areeb's submission passes).
- v3 blueprint: (1) S-restore via INVERSE LINEAR transforms (free CX) — 92M finding proves the S-transform is GF(2)-linear (S68/S69 exact linear of syndrome bits); (2) all heavy algebra in work registers HMR'd after consumption (0 uncompute T); (3) Chien sweep = free constant-muls + ~11-22 CCX zero-test per position; (4) phase via CZ; (5) ixor_gf2_mul 63T accumulate muls + deferred inversion.
- Forward-only budget ~294k T stands, now WITHOUT any 2x multiplier: delta 77k + update 35k + omega 77k + inv ~12k + sweep zero-tests 90k + forney ~4k.
- Remaining hard part: the forward BM/EEA op structure (branchy m-shift). Options: areeb-clone (RE incomplete) or own both-branch design. HMR removes the cleanup half of the problem either way.

## [Dec 19 15:55 UTC] HANDOFF — v3 = EEA-BASED DECODER (next session starts HERE)
Verified this session: verifier rule score = R(eps_plus)*Q^2*T, eps_plus<1/16 (Clopper-Pearson, log2_delta=-12 => 0 failures = R~1.8 baseline, areeb same) => any failure-allowing width-capping NEVER pays (R penalty > T saved). Full-width decode mandatory.
- ALGORITHM VERDICT: areeb = EEA-based (78k T main algebra ~= 1,240 mul-equiv = optimized EEA incl. FREE Omega as remainder byproduct; BM would need +77k omega conv). Reference decoder is EEA too (paper).
- v3 BUILD PLAN (in order):
  1. Extend attack/our_decoder_v2.py harness (Dec class, muls via ixor_gf2_mul 63T, HMR for scratch cleanup).
  2. EEA core on (x^70, S(x)): maintain (r_prev, r_cur, u_prev, u_cur) poly register files; per division step: quotient leading-coef = r_prev_lead * inverse(r_cur_lead) (Itoh-Tsujii 315T, ~35-70 steps -> use ONE running normalization trick or deferred batch); row update r_next = r_prev ^ q*r_cur via ixor muls (~1,840 muls total), cofactor u_next = u_prev ^ q*u_cur (~1,840). Stop when deg(r_cur)<35 -> Lambda=u_cur, Omega=r_cur.
  3. Validate at (31,6,5) then (63,10,6) vs classical_decoder.py ground truth (bm_count.py has exact Forney reference: e=Omega/Lambda' at x=alpha^-pos, CONVENTIONS PROVEN THERE).
  4. Chien sweep as in areeb (free const-muls, ~12 CCX/position zero-test, HMR flag cleanup), Forney per root (batched inversion).
  5. S-restore via inverse LINEAR transforms (92M finding: S-transform is GF(2)-linear) or partial reverse; junk bits via HMR.
  6. Budget check (4095,70,12): EEA ~230k + sweep 49k + inv 20k + forney 10k = ~304k < 309k. Then submit via /workspace/s6e12/submit.py, judge at /workspace/quantum/judge.py.
- ENV STATE: dqi.kmx rebuilt at /tmp/dqi.kmx (2.87GB); v86.zip SHA-verified at /workspace/quantum/delivery/v86.zip + /tmp; venv + kaggle token OK; PR #2/#3 track this branch.

## [Dec 20 03:30 UTC] v3 EEA reference decoder — 40/40 EXACT + measured cost table (machine-verified)
- attack/eea_decoder.py: classical EEA on (x^n, S(x)), Sugiyama stop deg(r)<n/2, sigma=v normalized c0=1, omega=r byproduct.
- Cross-validated vs classical_decoder.decode (Peterson): 40/40 exact at (31,6,5), (63,10,6), (127,14,7).
- (4095,70,12): exact error-word recovery asserted at every t in 16..35 (seeded), full division needed (single-term quotient FAILS — first bug fixed; x^n poly-init bug fixed).
- Verifier t-distribution CONFIRMED (optimal_dqi_weights(4095,35,12,2016)^2, max_errors=n//2=35): mean t=31.05, support 18..35, p05..p95 = 27..34. (Earlier 70-error scare was wrong input max_errors=70.)
- MEASURED per-t forward cost (mul=63T ixor, inv=315T): t=16:155k, 20:194k, 25:242k, 30:291k, 35:339.5k.
- EXPECTED T (weighted by real distribution) = 301,224 T (algebra only; inv ~20k included).
- HONEST BUDGET: 301k algebra + sweep ~49k (Chien, areeb-style ~12 CCX/pos) + forney ~10k = ~360k > 309k target. OVER by ~16%.
- Structural gap: areeb main algebra = 78k T ≈ 1,240 mul-equiv vs our EEA 4,780 muls (301k). He is ~3.9x leaner than textbook EEA. Candidate explanations: BM with narrow C-update (earlier BM forward measure: 262kT, still >78k), running-normalization (kills 20k inv), or a fundamentally different recurrence solver. THIS GAP IS THE OPEN RESEARCH PROBLEM for beating areeb at T.
- NEXT: (a) port BM cost model to per-t table and weighted mean for apples-to-apples; (b) study areeb 85-95M stage ops to identify his solver; (c) running-normalization variant of EEA (0 inv) and truncated-u optimizations.

## [Dec 20 04:30 UTC] BM STATIC-CIRCUIT FEASIBILITY — the numbers that unlock v3 (machine-verified)
- areeb text dump rebuilt from the 318,856T circuit (/tmp/dqi_text.kmx, 132.1M lines); stage map reproduces: spike 92-93M (30.8k), 96-97.5M (22k), uniform sweep 100-105.5M, late stage 105.5-119.5M unexplained (16.3k spike at 114-115M). Ops in algebra stage: CX-heavy + SWAP + CZ + HMR + R + BIT_STORE0/PUSH-POP_CONDITION; CCX targets vary per gadget (inner-product style), NOT one work register.
- BM+Chien-roots+Forney DATA-DEPENDENT cost (bm_count counters, exact decode asserted t=16..34): per-t 16:104k, 20:135k, 24:168k, 28:203k, 30:221k, 34:259k; EXPECTED (real weights) = 231,191T; worst t=35 = 269,010T. const-muls (Chien eval, Forney Horner) counted FREE.
- KEY DESIGN THEOREM for the reversible build: static (branchless) BM with loop bound j <= min(i, 35) at step i is EXACT (S_{i-j}=0 for j>i structurally; L_i <= min(i+1,35) verified on 200 shots — note L can hit 2 at i=1, so bound is min(i+1,35), NOT ceil((i+1)/2) which has 1 violation in 200).
- STATIC BUDGET: 2 loop-parts x sum(min(i,35), i=0..69) = 3,710 muls x 63T = 233,730T + inv 70x315=22k (or 0 with running normalization) + sweep zero-tests 49k + setup/restore/phase ~10-15k => 293-320k expected-ish, worst-case ~315k with invs, ~293k with inv-free normalization. AREeb = 318,871 (mean-shots; his Q^2*R identical) => WE BEAT AREEB IF normalization is inv-free and gadget discipline holds.
- Remaining risks (honest): (1) static bound must be validated per-branch exhaustively on the BOTH-branch update (m data-dependence: update j-range depends on m; worst-case bound used); (2) ixor 63T mul requires dirty-target accumulate — validated gadget exists (test_dirty_mul.py); (3) HMR legality re-confirmed (areeb passes with it).
- NEXT: build our_decoder_v3.py static-BM reversible machine on the v2 harness, validate (31,6,5) then (63,10,6), measure real T, then project (4095,70,12).
