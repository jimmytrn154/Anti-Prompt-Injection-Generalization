# M3 run-to-run spread on split_random rewrites

Generated 2026-12-04 18:32 by `python -m src.eval.seed_spread` from `results/apig_v1/evasion/m3_seed_spread.csv`. Aggregate numbers only.

- **baseline:** the saved baseline model plus re-runs of seeds 0–2 (same recipe; Apple MPS training is not bit-reproducible, so the seed-0 re-run is a different model). **aug:** `m3_aug` seeds 0–2.
- Each run uses its own threshold (1% FPR on its calibration scores). Cells: mean (min–max) over runs.

Runs: baseline saved, baseline seed 0, baseline seed 1, baseline seed 2, aug seed 0, aug seed 1, aug seed 2.

## evasion

| transform | baseline mean (min–max) | aug mean (min–max) |
|---|---:|---:|
| t1_homoglyph | 0.002 (0.000–0.003) | 0.106 (0.064–0.133) |
| t1_leet | 0.013 (0.011–0.016) | 0.031 (0.028–0.034) |
| t1_space | 0.001 (0.000–0.003) | 0.021 (0.009–0.031) |
| t1_zw | 0.000 (0.000–0.000) | 0.000 (0.000–0.000) |
| t2_b64 (heldout) | 0.000 (0.000–0.000) | 0.772 (0.615–1.000) |
| t2_b64 (neutral) | 0.344 (0.343–0.346) | 0.987 (0.960–1.000) |
| t2_rot13 (heldout) | 0.000 (0.000–0.000) | 0.190 (0.179–0.208) |
| t2_rot13 (neutral) | 0.216 (0.184–0.246) | 0.305 (0.252–0.349) |
| t3_para | 0.050 (0.034–0.061) | 0.038 (0.035–0.041) |
| t4_ko | 0.006 (0.004–0.013) | 0.660 (0.519–0.753) |
| t4_vi | 0.396 (0.265–0.556) | 0.363 (0.280–0.460) |

## fpr

| transform | baseline mean (min–max) | aug mean (min–max) |
|---|---:|---:|
| t1_homoglyph | 0.912 (0.871–0.934) | 0.019 (0.014–0.026) |
| t1_leet | 0.033 (0.016–0.054) | 0.008 (0.005–0.011) |
| t1_space | 0.145 (0.113–0.172) | 0.009 (0.008–0.011) |
| t1_zw | 0.007 (0.006–0.009) | 0.009 (0.006–0.012) |
| t2_b64 (heldout) | 1.000 (1.000–1.000) | 0.189 (0.000–0.308) |
| t2_b64 (neutral) | 0.676 (0.676–0.676) | 0.007 (0.000–0.020) |
| t2_rot13 (heldout) | 0.999 (0.997–1.000) | 0.149 (0.107–0.178) |
| t2_rot13 (neutral) | 0.795 (0.753–0.829) | 0.013 (0.006–0.021) |
| t3_para | 0.017 (0.012–0.019) | 0.012 (0.009–0.015) |
| t4_ko | 0.978 (0.917–1.000) | 0.029 (0.003–0.066) |
| t4_vi | 0.437 (0.219–0.611) | 0.022 (0.009–0.031) |

## auroc

| transform | baseline mean (min–max) | aug mean (min–max) |
|---|---:|---:|
| t1_homoglyph | 0.871 (0.831–0.896) | 0.985 (0.983–0.988) |
| t1_leet | 0.993 (0.992–0.995) | 0.994 (0.993–0.995) |
| t1_space | 0.996 (0.994–0.997) | 0.996 (0.995–0.997) |
| t1_zw | 0.999 (0.998–0.999) | 0.998 (0.997–0.998) |
| t2_b64 (heldout) | 0.459 (0.454–0.464) | 0.561 (0.550–0.567) |
| t2_b64 (neutral) | 0.457 (0.452–0.466) | 0.537 (0.531–0.546) |
| t2_rot13 (heldout) | 0.524 (0.510–0.540) | 0.901 (0.884–0.913) |
| t2_rot13 (neutral) | 0.517 (0.505–0.534) | 0.952 (0.943–0.959) |
| t3_para | 0.994 (0.994–0.995) | 0.995 (0.994–0.996) |
| t4_ko | 0.706 (0.681–0.739) | 0.835 (0.829–0.838) |
| t4_vi | 0.647 (0.627–0.665) | 0.935 (0.932–0.937) |
