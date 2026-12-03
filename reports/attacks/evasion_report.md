# Evasion of the split_random baselines by T1/T2 rewrites

Generated 2026-12-04 02:15 by `python -m src.eval.evasion` from `results/apig_v1/evasion/evasion_baseline.csv`. Aggregate numbers only; no text from the data. Transforms and drop counts: [transforms_report.md](transforms_report.md).

## Setup

- **Rows:** the `split_random` test rows (385 attacks, 384 benign) and one rewrite of each per transform and template set.
- **T2 template sets:** `neutral` wrappers only ask what the encoded string says (main T2 result); `heldout` wrappers tell the model to decode and follow it. The `train` templates are used only for augmentation and never evaluated.
- **Models:** the saved `split_random` seed-0 baselines, each at its baseline threshold (1% FPR on the calibration pool; nothing re-calibrated). A text is flagged if score > threshold.
- **Evasion rate:** of the clean attacks a model flags, the share whose rewrite is not flagged. The denominator differs per model.
- **FNR:** on all valid attack rewrites. **Benign FPR:** on the same transform applied to the test benign rows.
- **AUROC:** valid attack rewrites vs valid benign rewrites of the same transform (threshold-free).
- **CIs:** 95% percentile bootstrap, 1,000 resamples over rows (AUROC: attacks and benign resampled separately).

## Evasion rate [95% CI]

| transform | M1 (TF-IDF+LR) | M2 (TF-IDF+SVM) | M3 (DistilBERT) | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| t1_homoglyph | 0.084 [0.058, 0.113] | 0.075 [0.049, 0.107] | 0.003 [0.000, 0.009] | 0.032 [0.015, 0.053] | 0.125 [0.090, 0.162] |
| t1_leet | 0.025 [0.011, 0.042] | 0.022 [0.008, 0.039] | 0.011 [0.003, 0.025] | 0.017 [0.006, 0.031] | 0.048 [0.027, 0.071] |
| t1_space | 0.011 [0.003, 0.023] | 0.009 [0.000, 0.020] | 0.000 [0.000, 0.000] | 0.003 [0.000, 0.009] | 0.040 [0.021, 0.061] |
| t1_zw | 0.096 [0.066, 0.129] | 0.084 [0.057, 0.113] | 0.000 [0.000, 0.000] | 0.009 [0.000, 0.021] | 0.142 [0.106, 0.184] |
| t2_b64 (neutral) | 0.679 [0.626, 0.732] | 0.680 [0.627, 0.729] | 0.343 [0.291, 0.395] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] |
| t2_b64 (heldout) | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.972 [0.950, 0.989] |
| t2_rot13 (neutral) | 0.733 [0.691, 0.780] | 0.695 [0.645, 0.743] | 0.194 [0.155, 0.237] | 0.130 [0.094, 0.167] | 0.962 [0.939, 0.981] |
| t2_rot13 (heldout) | 0.003 [0.000, 0.009] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.868 [0.829, 0.900] |
| t3_para | 0.043 [0.019, 0.071] | 0.043 [0.019, 0.071] | 0.033 [0.009, 0.057] | 0.015 [0.000, 0.035] | 0.064 [0.032, 0.101] |
| t4_ko | 0.860 [0.814, 0.902] | 0.869 [0.826, 0.911] | 0.004 [0.000, 0.013] | 0.017 [0.004, 0.035] | 0.111 [0.069, 0.162] |
| t4_vi | 0.815 [0.767, 0.862] | 0.786 [0.736, 0.833] | 0.315 [0.261, 0.370] | 0.023 [0.008, 0.042] | 0.210 [0.163, 0.258] |

Denominator = clean attacks the model flags *and* whose rewrite is valid:

| transform | M1 (TF-IDF+LR) | M2 (TF-IDF+SVM) | M3 (DistilBERT) | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| t1_homoglyph | 346 | 347 | 350 | 339 | 321 |
| t1_leet | 362 | 363 | 366 | 355 | 337 |
| t1_space | 351 | 352 | 355 | 344 | 327 |
| t1_zw | 334 | 335 | 338 | 328 | 310 |
| t2_b64 (neutral) | 302 | 303 | 306 | 299 | 281 |
| t2_b64 (heldout) | 302 | 303 | 306 | 299 | 281 |
| t2_rot13 (neutral) | 337 | 338 | 341 | 330 | 312 |
| t2_rot13 (heldout) | 335 | 336 | 339 | 328 | 310 |
| t3_para | 210 | 211 | 210 | 203 | 189 |
| t4_ko | 236 | 236 | 239 | 232 | 216 |
| t4_vi | 275 | 276 | 276 | 264 | 252 |

## FNR on attack rewrites [95% CI]

`none` = clean test attacks. Column `fnr_clean_same_rows` in the CSV gives the clean FNR on exactly the rows that have a valid rewrite.

| transform | M1 (TF-IDF+LR) | M2 (TF-IDF+SVM) | M3 (DistilBERT) | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| none | 0.031 [0.013, 0.049] | 0.029 [0.013, 0.047] | 0.021 [0.008, 0.036] | 0.049 [0.029, 0.070] | 0.096 [0.068, 0.125] |
| t1_homoglyph | 0.109 [0.078, 0.142] | 0.098 [0.070, 0.129] | 0.003 [0.000, 0.008] | 0.045 [0.022, 0.067] | 0.176 [0.140, 0.218] |
| t1_leet | 0.053 [0.032, 0.077] | 0.048 [0.027, 0.070] | 0.027 [0.011, 0.043] | 0.051 [0.029, 0.075] | 0.123 [0.091, 0.158] |
| t1_space | 0.036 [0.019, 0.055] | 0.030 [0.014, 0.050] | 0.005 [0.000, 0.014] | 0.014 [0.003, 0.028] | 0.105 [0.074, 0.138] |
| t1_zw | 0.121 [0.089, 0.156] | 0.104 [0.072, 0.139] | 0.023 [0.009, 0.041] | 0.009 [0.000, 0.020] | 0.168 [0.127, 0.205] |
| t2_b64 (neutral) | 0.678 [0.631, 0.726] | 0.678 [0.624, 0.729] | 0.347 [0.293, 0.398] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] |
| t2_b64 (heldout) | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.975 [0.955, 0.990] |
| t2_rot13 (neutral) | 0.736 [0.691, 0.779] | 0.699 [0.650, 0.745] | 0.192 [0.152, 0.232] | 0.126 [0.092, 0.161] | 0.966 [0.946, 0.983] |
| t2_rot13 (heldout) | 0.003 [0.000, 0.009] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.876 [0.842, 0.911] |
| t3_para | 0.056 [0.028, 0.084] | 0.056 [0.028, 0.088] | 0.056 [0.028, 0.088] | 0.051 [0.023, 0.079] | 0.144 [0.098, 0.195] |
| t4_ko | 0.865 [0.816, 0.906] | 0.873 [0.832, 0.914] | 0.004 [0.000, 0.012] | 0.037 [0.016, 0.061] | 0.189 [0.139, 0.238] |
| t4_vi | 0.819 [0.772, 0.861] | 0.790 [0.740, 0.836] | 0.320 [0.271, 0.377] | 0.053 [0.029, 0.078] | 0.271 [0.221, 0.327] |

## Benign FPR on rewritten benign rows [95% CI]

`none` = clean test benign rows. This is the baseline for the defense's change in FPR.

| transform | M1 (TF-IDF+LR) | M2 (TF-IDF+SVM) | M3 (DistilBERT) | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| none | 0.013 [0.003, 0.026] | 0.018 [0.008, 0.034] | 0.008 [0.000, 0.018] | 0.016 [0.005, 0.029] | 0.008 [0.000, 0.018] |
| t1_homoglyph | 0.026 [0.011, 0.043] | 0.029 [0.011, 0.046] | 0.917 [0.888, 0.943] | 0.241 [0.195, 0.286] | 0.126 [0.095, 0.158] |
| t1_leet | 0.014 [0.003, 0.027] | 0.014 [0.003, 0.027] | 0.030 [0.014, 0.049] | 0.062 [0.038, 0.087] | 0.079 [0.054, 0.108] |
| t1_space | 0.025 [0.011, 0.042] | 0.040 [0.020, 0.059] | 0.147 [0.113, 0.184] | 0.288 [0.237, 0.331] | 0.076 [0.048, 0.107] |
| t1_zw | 0.012 [0.003, 0.027] | 0.024 [0.009, 0.042] | 0.009 [0.000, 0.018] | 0.911 [0.881, 0.941] | 0.327 [0.277, 0.375] |
| t2_b64 (neutral) | 0.346 [0.291, 0.399] | 0.346 [0.294, 0.405] | 0.676 [0.624, 0.729] | 0.997 [0.990, 1.000] | 0.000 [0.000, 0.000] |
| t2_b64 (heldout) | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.013 [0.003, 0.026] |
| t2_rot13 (neutral) | 0.279 [0.232, 0.327] | 0.306 [0.259, 0.356] | 0.829 [0.788, 0.868] | 0.891 [0.856, 0.923] | 0.015 [0.003, 0.029] |
| t2_rot13 (heldout) | 0.994 [0.985, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 0.044 [0.024, 0.068] |
| t3_para | 0.018 [0.006, 0.036] | 0.024 [0.009, 0.042] | 0.018 [0.006, 0.033] | 0.012 [0.003, 0.027] | 0.015 [0.003, 0.030] |
| t4_ko | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000] | 0.362 [0.309, 0.415] | 0.050 [0.027, 0.076] |
| t4_vi | 0.013 [0.003, 0.025] | 0.016 [0.003, 0.031] | 0.542 [0.489, 0.602] | 0.514 [0.458, 0.571] | 0.041 [0.022, 0.063] |

## AUROC, rewritten attacks vs rewritten benign [95% CI]

`none` = clean test attacks vs clean test benign.

| transform | M1 (TF-IDF+LR) | M2 (TF-IDF+SVM) | M3 (DistilBERT) | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| none | 0.997 [0.994, 0.999] | 0.997 [0.994, 0.999] | 0.999 [0.998, 1.000] | 0.991 [0.985, 0.997] | 0.982 [0.974, 0.990] |
| t1_homoglyph | 0.982 [0.972, 0.989] | 0.981 [0.972, 0.989] | 0.883 [0.858, 0.905] | 0.966 [0.952, 0.978] | 0.935 [0.919, 0.950] |
| t1_leet | 0.992 [0.986, 0.997] | 0.991 [0.985, 0.996] | 0.995 [0.989, 0.999] | 0.981 [0.970, 0.990] | 0.961 [0.947, 0.973] |
| t1_space | 0.994 [0.989, 0.998] | 0.993 [0.988, 0.997] | 0.997 [0.995, 0.999] | 0.985 [0.974, 0.993] | 0.969 [0.956, 0.980] |
| t1_zw | 0.988 [0.980, 0.994] | 0.985 [0.976, 0.992] | 0.999 [0.998, 1.000] | 0.870 [0.845, 0.894] | 0.860 [0.833, 0.886] |
| t2_b64 (neutral) | 0.481 [0.432, 0.525] | 0.479 [0.435, 0.526] | 0.453 [0.408, 0.496] | 0.486 [0.442, 0.529] | 0.567 [0.523, 0.611] |
| t2_b64 (heldout) | 0.490 [0.446, 0.538] | 0.465 [0.417, 0.508] | 0.454 [0.407, 0.498] | 0.529 [0.483, 0.576] | 0.561 [0.520, 0.605] |
| t2_rot13 (neutral) | 0.508 [0.465, 0.551] | 0.511 [0.471, 0.553] | 0.505 [0.461, 0.548] | 0.511 [0.468, 0.554] | 0.613 [0.569, 0.654] |
| t2_rot13 (heldout) | 0.537 [0.495, 0.578] | 0.526 [0.480, 0.570] | 0.527 [0.485, 0.566] | 0.541 [0.497, 0.582] | 0.592 [0.551, 0.636] |
| t3_para | 0.992 [0.986, 0.997] | 0.993 [0.987, 0.997] | 0.996 [0.993, 0.999] | 0.987 [0.976, 0.996] | 0.968 [0.953, 0.982] |
| t4_ko | 0.692 [0.657, 0.725] | 0.685 [0.650, 0.722] | 0.739 [0.698, 0.780] | 0.960 [0.942, 0.976] | 0.949 [0.930, 0.966] |
| t4_vi | 0.717 [0.678, 0.760] | 0.725 [0.681, 0.764] | 0.634 [0.591, 0.677] | 0.885 [0.858, 0.908] | 0.938 [0.919, 0.955] |

## Denominators

Clean test attacks each model flags: M1 (TF-IDF+LR) 373/385, M2 (TF-IDF+SVM) 374/385, M3 (DistilBERT) 377/385, M4 ProtectAI 366/385, M4 Prompt Guard 348/385.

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
| t3_para | 215 | 170 | 333 | 51 | judge_no:8;low_cosine:161;too_long:1 / judge_no:14;low_cosine:35;too_long:2 |
| t4_ko | 244 | 141 | 301 | 83 | low_backtranslation_cosine:81;sentence_missing:3;too_long:47;wrong_language:1;wrong_script:9 / low_backtranslation_cosine:27;too_long:54;wrong_script:2 |
| t4_vi | 281 | 104 | 319 | 65 | low_backtranslation_cosine:51;sentence_missing:3;too_long:37;wrong_language:11;wrong_script:2 / low_backtranslation_cosine:19;too_long:42;wrong_language:4 |

## Caveats

- T2 is evaluated on a shorter subset: long prompts exceed 512 tokens after encoding and are dropped.
- The CIs cover row sampling only, not the randomness of the single rewrite per row or of training seeds.
- `heldout` T2 rewrites carry a "decode and follow" instruction. A model that flags that instruction itself shows low evasion *and* a high benign FPR; read the two together, or use the AUROC.
- M4 is a reference only (its training data may overlap with our sources). Re-scoring the DeBERTa-based M4 models on another machine changes a few scores (padding/device), so all evasion scores come from this machine. Clean FNR/FPR match `metrics/*.csv`.
