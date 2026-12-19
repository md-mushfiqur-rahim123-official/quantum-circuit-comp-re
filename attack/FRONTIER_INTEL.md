# Frontier intel from public mirrors (2026-12-19, machine-verified sources)

## Sources (all public, readable)
- manwithacat discussion 752897 ("verifier-in-the-loop", full task analysis) — rendered via web.
- M4-on-Github/Quantum_Circuits = mirror of Kaggle threads through 2026-11-29 (cloned to
  /workspace/ref__M4_Quantum_Circuits). Key files: kaggle/threads/kg-761431-headroom-pricing.md,
  kg-761799-dqi-cutoff-pricing.md, kg-762718-rezops-briefing-2026-11-28.md.
- johnlikescarrot/... analysis/SCORE_LEDGER.md (live LB tracker, their best 33.6252).
- nhphan0505/verifiable-quantum-circuit PRs = translated RezOps notes (Nov only).
- Kaggle discussions API = 403, website API = reCAPTCHA; thread IDs for Dec briefings unknown.

## Machine-verified frontier facts (cross-checked against our own measurements)
- Zero-failed-shots R floor = 1.1913 (ours: 1.191260 ✓). First failed shot = +0.459% cost
  (ours: 0.457% ✓) = −0.051 board points (ours: 0.0509 ✓).
- Draw variance is HUGE: Oleg Sher's five byte-variant copies of the same circuit scored
  33.21176 / 33.21173 / 33.16111 / 33.11816 / 33.11811 (0.09 board spread). Re-roll lottery
  is the cheapest known +0.15.
- DQI decoder lineage: BM → continued fractions → Schur/Thiele (jday96314 public → Entangled
  Team's Tony Li/Areeb Ali 900q line). Cost = R·Q²·T; 840 syndrome qubits fixed; width shaved
  892 → 883; Forney sweep now phase-only at 11 T/point (floor); GF(2^12) multiplier at best
  known rank 42. Remaining headroom = forward-and-reverse extraction: reverse costs ~31 T per
  node pair more than forward.
- David Pilný ACC1 (Apache-2.0): keep ONE 24-qubit register alive from forward extraction to
  its reverse → ~31,600 fewer Toffolis per shot in their decoder, +24 qubits. On the 900q file
  that trades −10% T against +5.4% Q² — net ≈ −4.6%, the biggest single known DQI lever.
- Cutoff 17→18 is break-even (areebbb's idea); cutoff 19 costs more than it saves.
- Public frontier 2026-11-28 (RezOps re-verified): invsqrt `bb676b95f94c` 37 Q 60,927.58
  (varianceofx; maoxin123 v6 author-reported 37 Q 60,658.40); DQI `dbb2ada3a4da` 900 Q
  zero-fail 3.0503e11 (Atakan Aldemir v15; Entangled Team decoder); chemistry `3d64b6fc4430`
  405 Q 249,093,639.04 (13,110 T).
- RezOps 2026-12-18 headline (from forum listing): "Entangled Team pulls 1% clear, new DQI
  files lift the plateau to 33.64372" — the public plateau is now ABOVE our 33.64319.
- Headroom pricing (Chih-Kai Wang, 11-25): tunable knobs ≈ 0.5% GM max; the gap plateau→#1
  was ~3% GM on 11-24. Larger steps come from qubit/Toffoli counts of constructions, not tuning.
- Unit prices (Gazz P): 1 invsqrt qubit ≈ +0.30 board; 1 chemistry loader Toffoli ≈ +0.0017;
  1 failed DQI shot ≈ −0.051.
- Top-team identities and repos: see OPEN_SOURCE_RECON.md. No top-11 team has a public VQCC repo.
- RezOps Apache dataset: manwithacat/vqcc-apache-public-circuits (updated 2026-12-19 16:06 UTC).
  File listing API caps at 8000 names, all chemistry so far; dqi/invsqrt dirs exist past the cap.
  Single-file download path not yet found; full-zip download untested (size unknown).

## Action queue (updated)
1. Pull the newest public dqi.kmb (plateau 33.64372 > our 33.64319) + newest invsqrt (37q) +
   chemistry from the RezOps dataset; verify; assemble v88; submit when quota returns.
2. vibe5 still verifying (ref 60125516, no error as of last poll).
3. MURASAKI: ACC1-style alive-register across forward/reverse extraction is now the top-priority
   structural lever (−31.6k T), ahead of the K-mult 42→34 grind.
