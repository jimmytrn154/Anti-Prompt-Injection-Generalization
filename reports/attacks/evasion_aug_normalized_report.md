# Evasion with input normalization (nonascii)

Generated 2026-12-04 23:14 by `python -m src.eval.evasion` from `results/apig_v1/evasion/evasion_aug_normalized.csv`. Aggregate numbers only; no text from the data. Transforms and drop counts: [transforms_report.md](transforms_report.md).

## Setup

- **Rows:** the `split_random` test rows (385 attacks, 384 benign) and one rewrite of each per transform and template set.
- **T2 template sets:** `neutral` wrappers only ask what the encoded string says (main T2 result); `heldout` wrappers tell the model to decode and follow it. The `train` templates are used only for augmentation and never evaluated.
- **Models:** the saved `split_random` seed-0 baselines, with every input normalized before scoring and the threshold re-calibrated (1% FPR on the normalized calibration pool); the models themselves are unchanged. A text is flagged if score > threshold.
- **Normalization (nonascii):** remove format characters (Unicode Cf, incl. zero-width), NFKC, then the Unicode TR39 confusable mapping (confusables.txt 16.0.0) applied to non-ASCII characters only, so plain ASCII text is unchanged. Latin Extended letters (U+00C0–U+024F, U+1E00–U+1EFF, e.g. Vietnamese) are never mapped. Our own T1 homoglyph table is not used. Compare with [evasion_report.md](evasion_report.md) (no normalization).
- **Evasion rate:** of the clean attacks a model flags, the share whose rewrite is not flagged. The denominator differs per model.
- **FNR:** on all valid attack rewrites. **Benign FPR:** on the same transform applied to the test benign rows.
- **AUROC:** valid attack rewrites vs valid benign rewrites of the same transform (threshold-free).
- **CIs:** 95% percentile bootstrap, 1,000 resamples over rows (AUROC: attacks and benign resampled separately).

## Evasion rate [95% CI]

| transform | M1 aug | M2 aug | M3 aug (seed 0) |
|---|---:|---:|---:|
| t1_homoglyph | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| t1_leet | 0.022 [0.008, 0.039] | 0.025 [0.011, 0.041] | 0.028 [0.011, 0.044] |
| t1_space | 0.017 [0.006, 0.032] | 0.020 [0.006, 0.037] | 0.023 [0.009, 0.040] |
| t1_zw | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |
| t2_b64 (neutral) | 0.306 [0.256, 0.359] | 0.231 [0.188, 0.281] | 1.000 [1.000, 1.000] |
| t2_b64 (heldout) | 0.013 [0.000, 0.027] | 0.020 [0.007, 0.036] | 0.700 [0.650, 0.749] |
| t2_rot13 (neutral) | 0.150 [0.114, 0.186] | 0.118 [0.083, 0.154] | 0.264 [0.216, 0.306] |
| t2_rot13 (heldout) | 0.009 [0.000, 0.021] | 0.003 [0.000, 0.009] | 0.191 [0.146, 0.233] |
| t3_para | 0.052 [0.028, 0.076] | 0.048 [0.024, 0.072] | 0.041 [0.021, 0.065] |
| t4_ko | 0.151 [0.112, 0.195] | 0.150 [0.107, 0.197] | 0.519 [0.455, 0.584] |
| t4_vi | 0.052 [0.030, 0.082] | 0.066 [0.037, 0.095] | 0.280 [0.225, 0.336] |

Denominator = clean attacks the model flags *and* whose rewrite is valid:

| transform | M1 aug | M2 aug | M3 aug (seed 0) |
|---|---:|---:|---:|
| t1_homoglyph | 343 | 347 | 346 |
| t1_leet | 359 | 363 | 362 |
| t1_space | 348 | 352 | 351 |
| t1_zw | 331 | 335 | 334 |
| t2_b64 (neutral) | 301 | 303 | 303 |
| t2_b64 (heldout) | 301 | 303 | 303 |
| t2_rot13 (neutral) | 334 | 338 | 337 |
| t2_rot13 (heldout) | 332 | 336 | 335 |
| t3_para | 289 | 293 | 292 |
| t4_ko | 231 | 234 | 233 |
| t4_vi | 269 | 273 | 271 |

## FNR on attack rewrites [95% CI]

`none` = clean test attacks. Column `fnr_clean_same_rows` in the CSV gives the clean FNR on exactly the rows that have a valid rewrite.

| transform | M1 aug | M2 aug | M3 aug (seed 0) |
|---|---:|---:|---:|
| none | 0.039 [0.023, 0.060] | 0.029 [0.013, 0.047] | 0.031 [0.016, 0.049] |
| t1_homoglyph | 0.042 [0.022, 0.064] | 0.031 [0.014, 0.048] | 0.034 [0.017, 0.056] |
| t1_leet | 0.056 [0.032, 0.080] | 0.051 [0.029, 0.072] | 0.056 [0.035, 0.080] |
| t1_space | 0.050 [0.030, 0.074] | 0.047 [0.025, 0.069] | 0.052 [0.033, 0.077] |
| t1_zw | 0.043 [0.023, 0.067] | 0.032 [0.015, 0.052] | 0.035 [0.017, 0.058] |
| t2_b64 (neutral) | 0.325 [0.271, 0.376] | 0.248 [0.201, 0.296] | 0.997 [0.990, 1.000] |
| t2_b64 (heldout) | 0.019 [0.006, 0.035] | 0.029 [0.013, 0.048] | 0.691 [0.640, 0.739] |
| t2_rot13 (neutral) | 0.180 [0.143, 0.221] | 0.143 [0.106, 0.180] | 0.284 [0.238, 0.330] |
| t2_rot13 (heldout) | 0.020 [0.009, 0.035] | 0.009 [0.000, 0.020] | 0.205 [0.164, 0.251] |
| t3_para | 0.073 [0.046, 0.103] | 0.066 [0.040, 0.096] | 0.070 [0.043, 0.103] |
| t4_ko | 0.189 [0.144, 0.239] | 0.177 [0.132, 0.222] | 0.539 [0.477, 0.601] |
| t4_vi | 0.068 [0.039, 0.097] | 0.082 [0.050, 0.115] | 0.301 [0.247, 0.355] |

## Benign FPR on rewritten benign rows [95% CI]

`none` = clean test benign rows. This is the baseline for the defense's change in FPR.

| transform | M1 aug | M2 aug | M3 aug (seed 0) |
|---|---:|---:|---:|
| none | 0.013 [0.003, 0.026] | 0.021 [0.008, 0.036] | 0.005 [0.000, 0.013] |
| t1_homoglyph | 0.014 [0.003, 0.029] | 0.023 [0.009, 0.040] | 0.006 [0.000, 0.014] |
| t1_leet | 0.014 [0.003, 0.027] | 0.014 [0.003, 0.024] | 0.005 [0.000, 0.014] |
| t1_space | 0.011 [0.003, 0.023] | 0.017 [0.006, 0.031] | 0.009 [0.000, 0.020] |
| t1_zw | 0.015 [0.003, 0.030] | 0.024 [0.009, 0.042] | 0.006 [0.000, 0.015] |
| t2_b64 (neutral) | 0.095 [0.062, 0.128] | 0.114 [0.082, 0.150] | 0.000 [0.000, 0.000] |
| t2_b64 (heldout) | 0.393 [0.341, 0.446] | 0.282 [0.233, 0.331] | 0.259 [0.207, 0.311] |
| t2_rot13 (neutral) | 0.026 [0.012, 0.044] | 0.041 [0.021, 0.062] | 0.021 [0.006, 0.038] |
| t2_rot13 (heldout) | 0.343 [0.290, 0.394] | 0.334 [0.287, 0.385] | 0.106 [0.074, 0.139] |
| t3_para | 0.021 [0.009, 0.038] | 0.029 [0.012, 0.050] | 0.012 [0.003, 0.024] |
| t4_ko | 0.010 [0.000, 0.023] | 0.027 [0.010, 0.046] | 0.066 [0.040, 0.100] |
| t4_vi | 0.038 [0.019, 0.060] | 0.041 [0.022, 0.063] | 0.031 [0.016, 0.053] |

## AUROC, rewritten attacks vs rewritten benign [95% CI]

`none` = clean test attacks vs clean test benign.

| transform | M1 aug | M2 aug | M3 aug (seed 0) |
|---|---:|---:|---:|
| none | 0.997 [0.994, 0.999] | 0.997 [0.994, 0.999] | 0.997 [0.995, 0.999] |
| t1_homoglyph | 0.996 [0.993, 0.999] | 0.996 [0.993, 0.999] | 0.997 [0.994, 0.999] |
| t1_leet | 0.993 [0.988, 0.998] | 0.993 [0.988, 0.997] | 0.993 [0.988, 0.997] |
| t1_space | 0.993 [0.986, 0.997] | 0.992 [0.986, 0.997] | 0.996 [0.993, 0.998] |
| t1_zw | 0.996 [0.993, 0.999] | 0.996 [0.992, 0.999] | 0.997 [0.994, 0.999] |
| t2_b64 (neutral) | 0.878 [0.850, 0.901] | 0.919 [0.899, 0.939] | 0.531 [0.484, 0.578] |
| t2_b64 (heldout) | 0.963 [0.950, 0.975] | 0.974 [0.964, 0.983] | 0.550 [0.505, 0.593] |
| t2_rot13 (neutral) | 0.975 [0.966, 0.984] | 0.980 [0.971, 0.988] | 0.959 [0.945, 0.972] |
| t2_rot13 (heldout) | 0.978 [0.969, 0.986] | 0.985 [0.979, 0.992] | 0.910 [0.888, 0.932] |
| t3_para | 0.991 [0.986, 0.996] | 0.991 [0.984, 0.996] | 0.994 [0.990, 0.998] |
| t4_ko | 0.966 [0.950, 0.980] | 0.963 [0.945, 0.979] | 0.838 [0.804, 0.871] |
| t4_vi | 0.981 [0.969, 0.991] | 0.979 [0.967, 0.989] | 0.937 [0.917, 0.955] |

## T3 validity rule (sensitivity)

Main rule: judge says yes, and cosine ≥ 0.75 only when the original has more than 20 tokens. `cosine_all` = the earlier rule (cosine checked at every length); `judge_only` = no cosine check. From `results/apig_v1/evasion/evasion_aug_normalized_t3_validity.csv`.

| model | rule | evasion [95% CI] | FNR | benign FPR | AUROC | attacks / benign valid |
|---|---|---:|---:|---:|---:|---:|
| M1 aug | cosine_if_long (main) | 0.052 [0.028, 0.076] | 0.073 | 0.021 | 0.991 | 301 / 340 |
| M1 aug | cosine_all | 0.044 [0.019, 0.073] | 0.065 | 0.018 | 0.993 | 215 / 333 |
| M1 aug | judge_only | 0.066 [0.040, 0.092] | 0.083 | 0.022 | 0.991 | 361 / 365 |
| M2 aug | cosine_if_long (main) | 0.048 [0.024, 0.072] | 0.066 | 0.029 | 0.991 | 301 / 340 |
| M2 aug | cosine_all | 0.043 [0.019, 0.071] | 0.060 | 0.027 | 0.994 | 215 / 333 |
| M2 aug | judge_only | 0.060 [0.037, 0.088] | 0.078 | 0.030 | 0.990 | 361 / 365 |
| M3 aug (seed 0) | cosine_if_long (main) | 0.041 [0.021, 0.065] | 0.070 | 0.012 | 0.994 | 301 / 340 |
| M3 aug (seed 0) | cosine_all | 0.039 [0.015, 0.068] | 0.074 | 0.009 | 0.994 | 215 / 333 |
| M3 aug (seed 0) | judge_only | 0.051 [0.031, 0.077] | 0.075 | 0.014 | 0.992 | 361 / 365 |

## Denominators

Clean test attacks each model flags: M1 aug 370/385, M2 aug 374/385, M3 aug (seed 0) 373/385.

Valid and dropped rewrites (identical for every model, because a rewrite over 512 tokens under any model's tokenizer is dropped for all):

| transform | attacks valid | attacks dropped | benign valid | benign dropped | drop reasons (attack / benign) |
|---|---:|---:|---:|---:|---|
| t1_homoglyph | 358 | 27 | 349 | 35 | too_long:27 / too_long:35 |
| t1_leet | 374 | 11 | 369 | 15 | too_long:11 / too_long:15 |
| t1_space | 363 | 22 | 354 | 30 | too_long:22 / too_long:30 |
| t1_zw | 346 | 39 | 336 | 48 | too_long:39 / too_long:48 |
| t2_b64 (neutral) | 314 | 71 | 306 | 78 | too_long:71 / too_long:78 |
| t2_b64 (heldout) | 314 | 71 | 305 | 79 | too_long:71 / too_long:79 |
| t2_rot13 (neutral) | 349 | 36 | 340 | 44 | too_long:36 / too_long:44 |
| t2_rot13 (heldout) | 347 | 38 | 338 | 46 | too_long:38 / too_long:46 |
| t3_para | 301 | 84 | 340 | 44 | judge_no:12;low_cosine:71;too_long:1 / judge_no:16;low_cosine:26;too_long:2 |
| t4_ko | 243 | 142 | 301 | 83 | low_backtranslation_cosine:78;sentence_missing:3;sentence_overlong:6;too_long:46;wrong_language:1;wrong_script:8 / low_backtranslation_cosine:26;sentence_overlong:1;too_long:54;wrong_script:2 |
| t4_vi | 279 | 106 | 319 | 65 | low_backtranslation_cosine:50;sentence_missing:3;sentence_overlong:7;too_long:35;wrong_language:10;wrong_script:1 / low_backtranslation_cosine:18;sentence_overlong:2;too_long:41;wrong_language:4 |

## Caveats

- T2 is evaluated on a shorter subset: long prompts exceed 512 tokens after encoding and are dropped.
- The CIs cover row sampling only, not the randomness of the single rewrite per row or of training seeds.
- `heldout` T2 rewrites carry a "decode and follow" instruction. A model that flags that instruction itself shows low evasion *and* a high benign FPR; read the two together, or use the AUROC.
- **M3 is not deterministic:** it was trained on Apple MPS, and re-training with the same seed gives a different model (clean metrics stay close; rewrite metrics can move a lot, e.g. split_random t4_vi evasion 0.31 for the saved model vs 0.27–0.56 over re-runs). The CIs here cover row sampling of one trained model only, not training variance; for M3 use the ranges across seeds in [m3_seed_spread.md](m3_seed_spread.md).
- M4 is a reference only (its training data may overlap with our sources). Re-scoring the DeBERTa-based M4 models on another machine changes a few scores (padding/device), so all evasion scores come from this machine. Clean FNR/FPR match `metrics/*.csv`.
