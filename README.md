# Verifiable Quantum Circuit Compilation — RE Delivery (v86)

Delivery of the best submission package + reverse-engineering evidence for the
Kaggle competition *Google Quantum AI — Verifiable Quantum Circuit Compilation*.

## Files

| File | Size | SHA256 |
|---|---|---|
| `v86.zip.part-aa` | 90 MB (94,371,840 B) | `f058cdcd6e9ebd4093b40d357d332101af4ac266d5433f0595a6afadfdba2cdd` |
| `v86.zip.part-ab` | 70 MB (73,138,122 B) | `921b6b077ae61dce0c1038d8f5d02cb466940517c8c5c7bac2d090b7327465c2` |

## How to reassemble

```bash
cat v86.zip.part-aa v86.zip.part-ab > v86.zip
sha256sum v86.zip
# expected: ce706ae043493941d18591fa132284b8df9c50afe00361e89035e069d4f1f04f
unzip v86.zip
```

Then submit the resulting `submission.npz` (+ bundled files) manually on Kaggle.

## Key findings (evidence for the claims)

1. **npz-only attack surface is locally optimal.** Full analytic gradients over
   all 5,580 variables (w, W), FD-validated to ~1e-7. KKT residual 9.5%
   (mu1=0, mu2=4218) suggested room, but err1 has pairing-kinks (77 near-tied
   overlaps; Hungarian assignment flips at any t>0, jumps ~+2.5e-4). Tube-entry
   experiment (err1 -> 0.0190) then SLP converged to f=47.11 > 46.862: the
   tube interior is worse. The best public point cannot be improved via npz alone.
2. **Verifier dead keys.** The verifier ignores `U`, `H1_I`, `Hsym_lower` in the
   submission npz; S/beta1 come from a fixed baseline
   (`FeMoCo76o113e.fixed_shifts.npz`) and u-vectors are decoded from the
   circuits. Only `W` and `H2_I` matter.
3. **3x toffoli compression with an arbitrary word table.** The best public
   circuits load a fully arbitrary word table (1,219 distinct rows, not
   GF(2)-linear, not XOR-separable) at 244 toffolis/circuit (6,440 total) vs
   18,255 for the starter-kit reference builder on the same words. Word control
   is quantified to be worth LB ~34.2-35.9 (err2 0.0200 -> 0.0176 at fixed w).
4. **NumPy broadcasting bug** in the Sshift advanced-index assignment: must use
   `S[:,:,None]` / `S[None,:,:]` or axes broadcast silently and gradients are wrong.

Current locked score: **33.63900** (clone of the best public params).
