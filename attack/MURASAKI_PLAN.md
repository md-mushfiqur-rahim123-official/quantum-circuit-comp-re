# MURASAKI — combined intel from all open sources + our attack plan (2026-12-2x)

Sources cloned locally (all Apache-2.0):
- `/workspace/github__jakedamico__vqcc` — headroom.md (frontier decoded), research-decoders-2026.md
- `/workspace/ref__jday96314_QuantumAI-archive` — design parent, own-line reports (his best ~9.8 gm, ancient)
- `/workspace/ref__andigu_uncompute` — 42-T multiplier + 66-T inverse constructions (gen_constants.py)
- `/workspace/ref__any-context_kaggle-google-quantum-ai` — EVO_LOG (51 runs), IDEAS.md, **gen_dqi build system**
- `/tmp/thembones/` (Kaggle, 8.8MB) — readable Python source of the frontier's parent kit (Q883 milestone):
  jet kernel 683 T/pair (290 fwd + 393 rev) at 43 private qubits, confluent extract, convert, scan.

## VERIFIED FACTS
1. areeb's dqi.kmb (sha 480869d9...) = a re-publish (new draw) of the frontier line
   (3fb3bafb43fe = Konrad on Tony Li's 900q; NOT byte-identical, T 318,871 vs 318,962 as-written).
   "Areeb Ali" appears in jakedamico's credits as a notebook re-publisher of frontier bytes.
2. Frontier architecture: confluent Thiele chain in GF(2^24), 70-word in-place state, phases:
   entry 3.4k | extract 51.1k | synthesis 33.1k | convert 39.2k | scan 44.2k | unconvert 42.3k |
   unsynthesis 40.0k | unextract 58.5k | exit 4.3k = 316.1k measured (areeb ≈ same).
3. EEA/BM = dead (extra words × 8,400 T each). Blocked half-GCD dead 5.5x. MaricelPS's
   divsteps: 1.08M T. Confirmed by 3 independent teams.
4. K-multiplier: floor 34 (proved), best known 42 = 14 GF(4)-products × 3 (andigu KT12,
   CRT at 4 GF(4) points + infinity + 3 irreducible quadratics). 1 T off = ~3.2k T off circuit.
5. Inversion (andigu tower GF(2^12)=GF(64)(t)=GF(8)(s)(t)): 66 T = N(15)+M(6)+M³(3)+NbarM⁻¹(12)+
   xbarN⁻¹(30); every stage maps 0→0. Frontier uses K inverse 58 (2c043a9a variant).
6. Failure economics: 0.69±0.13 fails/draw, all weight 1-17 (0.079/draw) + zero-divisors (2⁻²⁴);
   guard costs > failure cost by 2.5x+. R: 1.19126 (0 fails) / 1.19673 (1) / 1.20139 (2).
7. any-context's measured-first pass (CCX;HMR → HMR;CZ-if-m): 0 sites left on current frontier
   files (I-02). Their retention family exhausted by exact search (3,413 pairs, 26 provably-|0>
   wires — all taken, file 71547ff3).
8. ThemBones chain can NOT regenerate the frontier from source: 7 machine-only inputs missing
   (any-context M0). Prize-eligible reproducible route: Syed v12 source → mliston compiler
   (vendored, Kaggle Apache-2.0) → Q889 static 333,684 — WORSE than frontier (305e9 vs 313.7e9).
9. any-context gen_dqi has working tools: kmb.py (byte-identical round-trip reader/writer),
   ticket.py (re-roll tickets), measure_first.py, stage_profile, same_seed verifier harness.

## OUR LEVERS vs areeb (need ×1.0321 → T<309k at Q=900, or Q<872)
| # | Lever | Est. gain | Cost/risk |
|---|-------|-----------|-----------|
| 1 | **K-mult kernel surgery 42→38/36/34** on areeb's kmb | −6k/−12k/−27k (1.9-8.5%) | high: locate+replace ~3.5k kernel sites (regular blocks, we have profiler) |
| 2 | **Re-roll harvesting** (new hash → new draw; keep best expected over 9 seeds via local verifier) | +0.3-0.5% (R 1.2014→1.1913) | low: ticket.py scheme + our verifier, automatable |
| 3 | Split Thiele chain (K-coefficient pairs) | up to −17.8k | research, low odds |
| 4 | Convert scale factor κ(x) pricing | unknown, convert = 81k total | medium: needs algebra work |
| 5 | Joint-inversion gadget <21 T (any-context CEGAR, open) | ~1-2k | hard SAT work |
| 6 | Q-reduction below 900 (scan peak 890+10 ladder; floor arg 850-889) | huge (Q²) if real | hengck23 pebbling says 889 family-optimal |

## MURASAKI EXECUTION ORDER
- Phase BLUE (Amplification): clone mliston dataset (Kaggle) + reproduce any-context's
  db78cc48 route locally → gives us a MODIFIABLE Q889 generator + byte-exact kmb tooling.
- Phase RED (Reversal): re-roll harvesting on areeb-line file: strip ticket, append new label,
  local 9-seed expected-cost measurement, keep best. Commit best kmb + evidence.
- Phase MURASAKI (the kill shot): K-multiplier search. Set up exhaustive/structured bilinear
  search for GF(2^12) multiplication at T<42 using the GF(4)-CRT frame (andigu KT12):
  14 products × 3 = 42; targets 13 products (39) or lower-T GF(4) sub-search. Calibrate against
  jakedamico's kern_tables.py + Estibals-style enumeration; verify with kickmix sim.
  Then kernel-site replacement pass on areeb's kmb (measure_first.py-style site matcher).
- Honest odds: re-roll ≈ free; kernel 42→40 plausible (any-context priced all kernel items ≤1.7k
  TOTAL though — treat their closure seriously); structural wins only via split-Thiele/convert.

## NUMBERS
- Score math: need gm 34.00 from 33.64318 → ×1.0106. dqi-only path: ×1.0321 → T<309k (areeb
  T=318,871, Q=900). 1 failed shot = +1,452 T. 1 qubit = 702 T. 1 word = 8,400 T.
- Frontier fails 0.69/draw → expected cost ~305.9-306.2e9 (ratio 79.9). Our areeb draw may
  already be good or bad — measure over 9 seeds before/after any change.
