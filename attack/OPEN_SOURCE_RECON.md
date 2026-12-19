# Open-Source Recon (2026-12-2x): who has published what for this competition

Trigger: user asked "check if anyone open-sourced / any topper's repo". Method: web search +
GitHub API + clone. Result: a large Apache-2.0 ecosystem exists. Repo cloned locally at
`/workspace/github__jakedamico__vqcc`.

## 1. jakedamico/verifiable-quantum-circuit-compilation (Apache-2.0)
- Preliminary research repo, 33.62341 on LB (Dec 3, rank 169/4154), work stopped Dec 4.
- C++ verifier matching official scores to the last digit, 7x faster than official.
- **`docs/dqi/headroom.md` = full decoded map of the frontier decoder** (614 lines). This is the
  single most valuable document we have found: it documents the architecture of the #1 public DQI
  file, its per-phase Toffoli counts, proved floors, and priced redesign ideas.
- `docs/dqi/research-decoders-2026.md` = literature survey of RS/BCH decoders (quantum + classical)
  under the cost model. Verdict of their two research agents: **nothing published beats the base**.

## 2. THE FRONTIER DECODER ARCHITECTURE (from headroom.md — corrects our earlier EEA verdict)
The #1 public dqi file `3fb3bafb43fe` (Konrad, Nov 30, on Tony Li's 900-qubit decoder; both
Apache-2.0) — **areeb's file ≈ this same circuit re-published** (Q=900, T≈318,962 as written /
316,112 measured per shot; areeb's measures 318,871 — near-identical files get re-published with
new hashes for new draws, per alexchilton's salt notebook).

Architecture = **confluent Thiele/Loewner continued-fraction decoder in GF(2^24)** (James Day's
design, documented by team ThemBones' kit) — NOT EEA, NOT BM:
1. Initial map (free CX): 35 nodes α_i in L=GF(2^24) outside K=GF(2^12), min-poly q_i(x)=x²+x+κ_i;
   70 syndrome words → 35 values v_i = r(α_i) of the rational function r with one pole per error.
2. Extract: projective chain (N,D) ← (qD, N+H·D) per (head, later-node) pair — 272 pairs in the
   confluent design (17 double nodes); one L-product (99 T) per pair; one L-division per node.
3. Synthesis: (N,B) ← (h_i·N + q_i·B, N); 663 K-products (663 × 42 T = 27,846 measured).
4. Convert: half-degree Euclid on (O, E), 17 steps of degree-1 quotients + 147-product triangular
   map (~48 pivot inverses). Gives C = A/B' mod B so C(x_k) = w_k at every root.
5. Scan: per position B(x_j) and one masked bit of C(x_j) by CX only; 12-bit zero test + CCZ =
   11 Toffolis × 4,025 positions = 44,275.
6. Reverse: unconvert, unsynthesis, unextract (+18.4k "reverse premium": heads erased by HMR
   forward must be rebuilt as N(α_i)/B(α_i), one L-division each × 35).

Per-phase (frontier, measured): entry 3,398 | extract 51,108 | synthesis 33,094 | convert 39,177 |
forward 126,776 | scan 44,188 | unconvert 42,307 | unsynthesis 39,997 | unextract 58,540 |
exit 4,305 | total 316,112. Q = 900 = 840 syndrome + 60 work.

## 3. WHY OUR v3 EEA PLAN IS DEAD (must switch design)
- The state is 70 words throughout (in-place). EVERY alternative (BM, RiBM, EEA, Welch–Berlekamp,
  Levinson...) carries a second row: +35 to +142 extra 12-bit words.
- **One extra 12-bit word = 8,400 Toffolis of Q² penalty** (at Q≈900: d(Q²·T)/d(word) = 2·T·24·... 
  ≈ 8,400; a word is 24 qubits... per headroom: "one extra 12-bit word costs 8,400 Toffolis, 2.7%").
- EEA needs 4 polynomials (140 words) vs base's 70 → +70 words ≈ +588k Toffolis penalty. DEAD.
- Blocked half-GCD: best m=11..12 saves 33-36k, costs 185-202k. Dead by 5.5x.

## 4. PROVED FLOORS AND PRICES (headroom.md §2)
- R floor 1.191260 (proved); 1 failed shot = +1,452 T; 1 qubit = 702 T; 1 word = 8,400 T.
- K multiply floor **34** (proved via code bound; no [33,12,12] binary code), best known **42**
  (14 products over GF(4), construction from andigu/uncompute gen_constants.py).
- L multiply floor **72**, best known 99. K×L floor 54 bilinear / 43 mixed, best known 84.
- K inverse 58 (measured, in file 2c043a9afc55). Scan floor 4,025 × 11 = 44,275.
- **1 Toffoli off the K multiplier = ~3,000-3,400 T off the circuit (1.0%)**. 42→38 would save ~13k;
  42→34 (floor) would save ~27k = 8.5%. THE biggest single lever.
- Failure rate 0.69±0.13/draw pooled; failures = zero-divisors in L (prob 2⁻²⁴); guarding costs
  more than failures (factor 2.5+). Exactness is a safety option, not a score gain.

## 5. REMAINING LEADS over the frontier (jakedamico's two, both low odds)
1. **Split Thiele chain** (Delsarte–Genin 1986; Bistritz–Lev-Ari–Kailath 1989): if each pair
   coefficient lived in K, K×L product (84 T) instead of L×L (99) → **−8.9k each way**; K×K pair
   → −34k each way. Against: the per-pair coefficient is generic in L.
2. **Convert scale factor**: C is needed only up to a classical κ(x); whether κ can make the one
   unavoidable inversion cheaper than the base's half-Euclid (40.4k forward / 42.3k back) is
   unpriced.
- Their honest outlook: **0–4% past the frontier**. Our needed +3.21% (T<309k at Q=900) sits at
  the top of that band — possible only via kernel improvement (42→<42) or a lead landing.

## 6. OTHER OPEN-SOURCE SOURCES (all in jakedamico credits, URLs verified)
- https://github.com/jday96314/QuantumAI-archive (Apache-2.0): James Day's continued-fraction
  decoder design — the parent of every frontier decoder. Generators + reports, no .kmb.
- https://github.com/andigu/uncompute (Apache-2.0): Gu/Kemeny/Yelin/Lukin BM decoder + kernels;
  source of the 42-T GF(4) multiplier construction (arXiv 2610.22367).
- https://github.com/any-context/kaggle-google-quantum-ai (Apache-2.0): competing team's EVO_LOG
  (51 runs, Nov 17–Dec 2). Their DQI conclusion: kernel items worth ≤1.7k T; rest needs structural
  change. Their kernel census of mliston's 889q file: 3,430 K-products @42 + 486 L-products @99
  + 380 fused blocks @166 = 281,562 of 333,740 T.
- Kaggle datasets (Apache-2.0): danishlynxthembones/vqcc-thembones-milestone-generators (readable
  source of the frontier's parent kit: decode.py, exp/convert/convert.py, chain kernels);
  mliston/vqcc-milestone-generators-32-30740 (complete rebuild recipe of the 889q decoder);
  manwithacat/vqcc-apache-public-circuits (catalogue: 166 DQI circuits with lineage + licence).
- https://github.com/ashedrack/vqcc-circuit-audit: kmb binary editor/audit suite + an original BM
  decoder in kickmix (verified small-m) + frontier saturation audit (28.23 LB portfolio).
- https://github.com/MaricelPS/verifiable-quantum-compilation (MIT): Bernstein–Yang divsteps
  decoder attempt — 1,075k–1,089k T, NOT competitive (independent confirmation EEA-family dies).
- jackvd/dqi-dual-moment-decoder (licence "other", study only): separate family, Q897 claimed at
  37.7x — far from frontier.

## 7. IMPLICATION FOR OUR PLAN
- Our dqi submission ALREADY = frontier (areeb's re-publish). "Beat areeb by 3.21%" = "beat the
  frontier by 3.21%" = top of jakedamico's 0–4% headroom band.
- Priority order revised:
  1. Study ThemBones kit + jday96314 archive + any-context EVO_LOG (all Apache-2.0) for the exact
     chain/convert/scan structure.
  2. Attack the K-multiplier: 42 is best known, floor is 34. Even 40 = −6k. This is where our
     SAT/estibals-style frame search could pay (they calibrated 2,025 GF(16) rank-9 algorithms;
     GF(2^12) 42 = 14 GF(4) products).
  3. Split Thiele chain probe (brief 7) — low odds, big payoff if K-coefficient pairs exist.
  4. Convert scale factor — unpriced, cheap to price.
- Do NOT build the EEA machine (v3 plan) — dead by Q² word penalty (§3).

## Top-team identity recon (2026-12-19, LB snapshot)
| LB | Team | Found as | Confidence |
|---|---|---|---|
| 1 | Entangled Team (36.81243) | not found publicly | — |
| 2 | Z³C¹onverG¹ence (36.71392) | not found publicly | — |
| 3 | Md Boktiar Mahbub Murad | Kaggle `mbmmurad`, GitHub `MBMMurad` (BUET → Iowa State; Bengali.AI 31st) | high |
| 4 | VAGO Superposition | not found (name collisions only) | — |
| 5 | Qitsune (36.07067) | GitHub user `Qitsune` exists, empty; no comp link | low |
| 6 | Ali Shirvani (35.57255) | GitHub `alishir` (exact name; 5G-security researcher) | medium-high |
| 7 | insane in the m-brane | not found | — |
| 8 | makerY | not found (generic-name collisions) | — |
| 9 | yunix_kyopro (35.20359) | GitHub `yunix-kyopro` (exact handle; AHC/ICFPC/kyopro veteran) | high |
| 10 | ER=EPR | not found | — |
| 11 | Yicheng Guang & Taiseiu | `yichengguang.com` (quantum researcher); Taiseiu unclear | medium |

Notes: no public VQCC solution repos from any top-11 team so far; their working repos are
private. johnlikescarrot/google-verifiable-quantum-circuit-compilation
`analysis/SCORE_LEDGER.md` tracks the LB snapshot we cross-checked.
