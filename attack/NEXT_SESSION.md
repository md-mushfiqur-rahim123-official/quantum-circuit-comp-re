# NEXT SESSION BUILD ORDER (top-1% attack)
1. Term-space scheduler (spec: RE_FINDINGS.md 2025-12-18 entries):
   - Own aux program from areeb's op order; fresh-wire increments; CX lookup-or-build controls; liveness del_and (qubit cap 128)
   - Fold trick: fresh CX after; accumulated CX before+after
   - k0 sanity = reproduce areeb table; then accept.py verify
2. All-15 emission for a NEW table (deep_ckpt C=44 encode first)
3. Degree-2 refit probe: err2 quality inside 5025-dof manifold (gm ~39.4 if err2<0.02 achievable)
4. Assemble npz + loaders -> local judge -> submit.py -> verify via kagglesdk
Key files: /workspace/quantum/{loadsim,accept,synth_v1,emit_rewire}.py, /tmp/k0_monos2.npy, /tmp/v86x/dfthcsos/*.kmb, /tmp/v86_dfthcsos.npz
Branch: vibe/shape-refit-672669, PR #2. Bengali reports, no-lie rule.
