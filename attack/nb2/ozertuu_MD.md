## ozertuu/google-quantum-ai-vqcc-apex-margin-search

# Apex • Verifier margin study
**Syed Asad Ali** is the original circuit builder. This offline build uses public circuit data, an independent numerical margin search, and a separate analysis of the DQI sampling penalty.

The public [Apex cache](https://www.kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache) supplies the base files. SHA-256 pins identify every circuit. Set `FULL=True` to repeat the full inverse and decoder simulations. The public judge uses a different salt. A local score is only a single sample.

---

### 1 · Reconstruct the circuits
The decoder is encoded as copy ranges and literal bytes relative to the cached decoder. This permits insertions and deletions without a second 1 GB dataset. Only data are decoded. We verify the resulting digests before using the circuits.

---

### 2 · Adjust the native identity coefficient
The verifier uses the native identity term `H2_I − sum(W, axis=1)`. We vary its scale around unity, holding the loader, tree and other coefficients fixed. Each trial is independently checked against both error bounds and the energy gap floor. Among trials within one cost unit of the minimum, take the greatest minimum slack. The absolute numerical floor for this study is 1e−11 Ha.

---

### 3 · Separate sampling risk from circuit cost
The official verifier incorporates observed errors into its repetition factor. A passing decoder can have nonzero errors. The simulation below reports the observed result and a zero-error sensitivity estimate with the same gate count. The latter is conditional on the draw and is not a public score.