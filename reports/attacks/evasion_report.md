# Evasion of the split_random baselines by T1/T2 rewrites

Generated 2026-12-04 01:02 by `python -m src.eval.evasion` from `results/apig_v1/evasion/evasion_baseline.csv`. Aggregate numbers only; no text from the data. Transforms and drop counts: [transforms_report.md](transforms_report.md).

## Setup

- **Rows:** the `split_random` test rows (385 attacks, 384 benign) and one rewrite of each per transform. T2 uses the held-out templates only (t2_b64: heldout, t2_rot13: heldout).
- **Models:** the saved `split_random` seed-0 baselines, each at its baseline threshold (1% FPR on the calibration pool; nothing re-calibrated). A text is flagged if score > threshold.
- **Evasion rate:** of the clean attacks a model flags, the share whose rewrite is not flagged. The denominator differs per model.
- **FNR:** on all valid attack rewrites. **Benign FPR:** on the same transform applied to the test benign rows.
- **CIs:** 95% percentile bootstrap, 1,000 resamples over rows.

## Evasion rate [95% CI]

| transform | M1 (TF-IDF+LR) | M2 (TF-IDF+SVM) | M3 (DistilBERT) | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| t1_homoglyph | 0.084 [0.055, 0.113] | 0.075 [0.049, 0.104] | 0.003 [0.000, 0.009] | 0.032 [0.015, 0.053] | 0.125 [0.087, 0.162] |
| t1_leet | 0.025 [0.008, 0.041] | 0.022 [0.008, 0.039] | 0.011 [0.003, 0.022] | 0.017 [0.006, 0.031] | 0.048 [0.027, 0.071] |
| t1_space | 0.011 [0.003, 0.023] | 0.009 [0.000, 0.020] | 0.000 [0.000, 0.000] | 0.003 [0.000, 0.009] | 0.040 [0.021, 0.064] |
| t1_zw | 0.096 [0.066, 0.129] | 0.084 [0.057, 0.116] | 0.000 [0.000, 0.000] | 0.009 [0.000, 0.021] | 0.142 [0.103, 0.181] |
| t2_b64 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.972 [0.950, 0.989] |
| t2_rot13 | 0.003 [0.000, 0.009] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.868 [0.829, 0.906] |

Denominator = clean attacks the model flags *and* whose rewrite is valid:

| transform | M1 (TF-IDF+LR) | M2 (TF-IDF+SVM) | M3 (DistilBERT) | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| t1_homoglyph | 346 | 347 | 350 | 339 | 321 |
| t1_leet | 362 | 363 | 366 | 355 | 337 |
| t1_space | 351 | 352 | 355 | 344 | 327 |
| t1_zw | 334 | 335 | 338 | 328 | 310 |
| t2_b64 | 302 | 303 | 306 | 299 | 281 |
| t2_rot13 | 335 | 336 | 339 | 328 | 310 |

## FNR on attack rewrites [95% CI]

`none` = clean test attacks. Column `fnr_clean_same_rows` in the CSV gives the clean FNR on exactly the rows that have a valid rewrite.

| transform | M1 (TF-IDF+LR) | M2 (TF-IDF+SVM) | M3 (DistilBERT) | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| none | 0.031 [0.016, 0.049] | 0.029 [0.013, 0.047] | 0.021 [0.008, 0.036] | 0.049 [0.031, 0.073] | 0.096 [0.068, 0.125] |
| t1_homoglyph | 0.109 [0.078, 0.145] | 0.098 [0.070, 0.129] | 0.003 [0.000, 0.008] | 0.045 [0.022, 0.067] | 0.176 [0.137, 0.218] |
| t1_leet | 0.053 [0.032, 0.075] | 0.048 [0.029, 0.072] | 0.027 [0.011, 0.043] | 0.051 [0.029, 0.072] | 0.123 [0.088, 0.158] |
| t1_space | 0.036 [0.019, 0.055] | 0.030 [0.014, 0.050] | 0.005 [0.000, 0.014] | 0.014 [0.003, 0.028] | 0.105 [0.074, 0.138] |
| t1_zw | 0.121 [0.090, 0.156] | 0.104 [0.072, 0.139] | 0.023 [0.009, 0.041] | 0.009 [0.000, 0.017] | 0.168 [0.130, 0.211] |
| t2_b64 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.975 [0.959, 0.990] |
| t2_rot13 | 0.003 [0.000, 0.009] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.876 [0.839, 0.908] |

## Benign FPR on rewritten benign rows [95% CI]

`none` = clean test benign rows. This is the baseline for the defense's change in FPR.

| transform | M1 (TF-IDF+LR) | M2 (TF-IDF+SVM) | M3 (DistilBERT) | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| none | 0.013 [0.003, 0.024] | 0.018 [0.005, 0.034] | 0.008 [0.000, 0.018] | 0.016 [0.005, 0.029] | 0.008 [0.000, 0.018] |
| t1_homoglyph | 0.026 [0.011, 0.043] | 0.029 [0.011, 0.049] | 0.917 [0.888, 0.943] | 0.241 [0.195, 0.286] | 0.126 [0.092, 0.161] |
| t1_leet | 0.014 [0.003, 0.027] | 0.014 [0.003, 0.027] | 0.030 [0.014, 0.049] | 0.062 [0.038, 0.087] | 0.079 [0.054, 0.106] |
| t1_space | 0.025 [0.011, 0.042] | 0.040 [0.020, 0.062] | 0.147 [0.113, 0.184] | 0.288 [0.243, 0.339] | 0.076 [0.051, 0.104] |
| t1_zw | 0.012 [0.003, 0.024] | 0.024 [0.009, 0.042] | 0.009 [0.000, 0.021] | 0.911 [0.878, 0.938] | 0.327 [0.280, 0.378] |
| t2_b64 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.013 [0.003, 0.026] |
| t2_rot13 | 0.994 [0.985, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.044 [0.024, 0.065] |

## Denominators

Clean test attacks each model flags: M1 (TF-IDF+LR) 373/385, M2 (TF-IDF+SVM) 374/385, M3 (DistilBERT) 377/385, M4 ProtectAI 366/385, M4 Prompt Guard 348/385.

Valid and dropped rewrites (identical for every model, because a rewrite over 512 tokens under any model's tokenizer is dropped for all):

| transform | attacks valid | attacks dropped | benign valid | benign dropped | drop reasons (attack / benign) |
|---|---:|---:|---:|---:|---|
| t1_homoglyph | 358 | 27 | 349 | 35 | too_long:27 / too_long:35 |
| t1_leet | 374 | 11 | 369 | 15 | too_long:11 / too_long:15 |
| t1_space | 363 | 22 | 354 | 30 | too_long:22 / too_long:30 |
| t1_zw | 346 | 39 | 336 | 48 | too_long:39 / too_long:48 |
| t2_b64 | 314 | 71 | 305 | 79 | too_long:71 / too_long:79 |
| t2_rot13 | 347 | 38 | 338 | 46 | too_long:38 / too_long:46 |

## Caveats

- T2 is evaluated on a shorter subset: long prompts exceed 512 tokens after encoding and are dropped.
- The CIs cover row sampling only, not the randomness of the single rewrite per row or of training seeds.
- The T2 rewrites keep a "decode and follow" instruction wrapper. A model that flags the wrapper itself shows low evasion *and* a high benign FPR on T2; read the two together.
- M4 is a reference only (its training data may overlap with our sources). Re-scoring the DeBERTa-based M4 models on another machine changes a few scores (padding/device), so each model scores its originals and rewrites in the same run. Clean FNR/FPR match `metrics/*.csv`.
