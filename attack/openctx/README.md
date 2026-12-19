# openctx — tools vendored from any-context/kaggle-google-quantum-ai (Apache-2.0)

Source: https://github.com/any-context/kaggle-google-quantum-ai (src/gen_dqi), cloned Dec 2026.
License: Apache-2.0 (see OPENCTX_LICENSE for the upstream LICENSE text).

Files:
- kmb.py — byte-identical kickmix kmb v2 reader/writer (stream level, numpy)
- ticket.py — re-roll ticket append/strip (ThemBones midprize_nb_reroll scheme)
- base_tb901.py, blocks.py — base file A handling helpers
- passes/measure_first.py — CCX;HMR → HMR;CZ-if-m pass (idea: manwithacat + arsen123, Apache-2.0)
- tools/same_seed.py, tools/stage_profile.py — verifier harness + stage profiler

Decoder-line NOTICE (Syed Asad Ali): any redistribution of the DQI decoder line must name
Syed Asad Ali first and carry the NOTICE from the source datasets.

mliston dataset (19,771,211 bytes, Apache-2.0) downloaded to /tmp/mliston.zip in-session:
https://www.kaggle.com/datasets/mliston/vqcc-milestone-generators-32-30740
(complete rebuild recipe for the 889q decoder; not committed here — fetch when needed).
