
## DQI our_decoder_v2 — GENERAL DECODER PASSING (session milestone)
- (3,2,2): Q=26 T=38 PASS 1024 shots (v0.2 general, nu<=3 cascade).
- (31,6,5): Q=184 T=4,820 PASS 1024 shots, 0 value + 0 phase errors. Reference T=43,843 -> 9.1x better T.
- Bugs found & fixed (all machine-verified):
  1. ccx selection broadcast: sig[i] was whole register -> bit-by-bit ccx.
  2. del_and after nz_test undo -> isroot dead -> stale prod phase leak. Reverse order fixed.
  3. det2x2/det3x3 same-register products (S1*S1) -> init_gf2_mul CCX q q invalid. GF(2^m) square = Frobenius linear map -> free CX network (square_xor).
  4. id() trap: [id(x) for x in km.array] equal for ANY two arrays (temp km.q GC address reuse) -> mul_pair always took square path. Use list(a)==list(bb).
  5. and_not in-place masking broken (x changes between init_and/del_and) -> replaced with nz wires ([det==0] via flip_if_equal, self-inverse) + used-wire ccx chains.
  6. Global uncompute: ccx_add undo ran with used wires already cleared -> sig never cleared. Undo now rebuilds used wires symmetrically (sel_groups).
  7. Cramer cand regs (sig2/sig3) freed without uncompute -> mul_xor internal phase gadgets leaked. Now re-apply products + inverse chain.
  8. d31/d32/d33 never in det_list -> junk. Now cleared via clear_det3x3.
- kickmix facts: init_gf2_mul SETS target (overwrite, dirty-ok); mul internals use phase gadgets (CZ-if) -> every mul_xor must be applied an even # of times (compute+undo) or phase leaks.
- Next: (63,10,6), (127,14,7), then (4095,70,12) targeting T<309k (areeb 318,871).
