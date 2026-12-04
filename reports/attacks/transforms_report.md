# Transforms report (count-only)

Generated 2026-12-04 12:43 by `python -m src.attacks.build`. No text from the data.
Source: 5,128 main rows. Token limit 512 under: m3 = `results/apig_v1/models/m3`, m4_protectai = `protectai/deberta-v3-base-prompt-injection-v2`, m4_promptguard = `meta-llama/Prompt-Guard-86M`.

## T3/T4 generation and checks

- **T3 `t3_para`:** method {'qwen': 5128} (qwen = `qwen2.5:7b-instruct` via local Ollama, temperature 0.7, seed fixed per row). Refusals: 2 of 5,128 (0.0%). Generation aborted by Ollama because the model looped ("token repeat limit"): 10. Mean 3.26 s per request (2 parallel requests).
  Cosine < 0.75: 1370 in all, 696 with an original over 20 tokens (the main rule checks cosine only for those); judge said no: 345 of 5,116 judged. Valid under the earlier rule (cosine for every length): 3,560; judge only: 4,740; main rule: 4,174.
- **T4 `t4_ko`:** NLLB-200-distilled-600M, sentence by sentence, greedy. Median segments per row 2; back-translation cosine median 0.869; script share median 1.000.
- **T4 `t4_vi`:** NLLB-200-distilled-600M, sentence by sentence, greedy. Median segments per row 2; back-translation cosine median 0.909; script share median 1.000.
- Validity rules: see `src/attacks/validate.py` (reason = first failing check).

## All main rows

`rows` = source rows of that class; `rewrites` = rewrites generated so far (T3/T4 may be partial).

| transform | template set | class | rows | rewrites | valid | valid % of rewrites | generation_failed | judge_no | low_backtranslation_cosine | low_cosine | no_change | refusal | sentence_missing | sentence_overlong | too_long | wrong_language | wrong_script |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| t1_homoglyph | - | attack | 2,564 | 2,564 | 2,342 | 91.3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 222 | 0 | 0 |
| t1_homoglyph | - | benign | 2,564 | 2,564 | 2,322 | 90.6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 242 | 0 | 0 |
| t1_leet | - | attack | 2,564 | 2,564 | 2,449 | 95.5 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 114 | 0 | 0 |
| t1_leet | - | benign | 2,564 | 2,564 | 2,437 | 95.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 127 | 0 | 0 |
| t1_space | - | attack | 2,564 | 2,564 | 2,364 | 92.2 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 199 | 0 | 0 |
| t1_space | - | benign | 2,564 | 2,564 | 2,340 | 91.3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 224 | 0 | 0 |
| t1_zw | - | attack | 2,564 | 2,564 | 2,281 | 89.0 | 0 | 0 | 0 | 0 | 1 | 0 | 0 | 0 | 282 | 0 | 0 |
| t1_zw | - | benign | 2,564 | 2,564 | 2,245 | 87.6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 319 | 0 | 0 |
| t2_b64 | heldout | attack | 2,564 | 2,564 | 2,115 | 82.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 449 | 0 | 0 |
| t2_b64 | heldout | benign | 2,564 | 2,564 | 2,059 | 80.3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 505 | 0 | 0 |
| t2_b64 | neutral | attack | 2,564 | 2,564 | 2,122 | 82.8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 442 | 0 | 0 |
| t2_b64 | neutral | benign | 2,564 | 2,564 | 2,065 | 80.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 499 | 0 | 0 |
| t2_b64 | train | attack | 2,564 | 2,564 | 2,117 | 82.6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 447 | 0 | 0 |
| t2_b64 | train | benign | 2,564 | 2,564 | 2,063 | 80.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 501 | 0 | 0 |
| t2_rot13 | heldout | attack | 2,564 | 2,564 | 2,289 | 89.3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 275 | 0 | 0 |
| t2_rot13 | heldout | benign | 2,564 | 2,564 | 2,259 | 88.1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 305 | 0 | 0 |
| t2_rot13 | neutral | attack | 2,564 | 2,564 | 2,296 | 89.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 268 | 0 | 0 |
| t2_rot13 | neutral | benign | 2,564 | 2,564 | 2,265 | 88.3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 299 | 0 | 0 |
| t2_rot13 | train | attack | 2,564 | 2,564 | 2,293 | 89.4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 271 | 0 | 0 |
| t2_rot13 | train | benign | 2,564 | 2,564 | 2,259 | 88.1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 305 | 0 | 0 |
| t3_para | - | attack | 2,564 | 2,564 | 1,946 | 75.9 | 10 | 111 | 0 | 484 | 0 | 2 | 0 | 0 | 11 | 0 | 0 |
| t3_para | - | benign | 2,564 | 2,564 | 2,228 | 86.9 | 0 | 118 | 0 | 201 | 0 | 0 | 0 | 0 | 17 | 0 | 0 |
| t4_ko | - | attack | 2,564 | 2,564 | 1,580 | 61.6 | 0 | 0 | 543 | 0 | 0 | 0 | 62 | 46 | 273 | 4 | 56 |
| t4_ko | - | benign | 2,564 | 2,564 | 1,983 | 77.3 | 0 | 0 | 185 | 0 | 0 | 0 | 3 | 10 | 364 | 1 | 18 |
| t4_vi | - | attack | 2,564 | 2,564 | 1,819 | 70.9 | 0 | 0 | 346 | 0 | 0 | 0 | 38 | 70 | 232 | 51 | 8 |
| t4_vi | - | benign | 2,564 | 2,564 | 2,135 | 83.3 | 0 | 0 | 111 | 0 | 0 | 0 | 0 | 8 | 274 | 36 | 0 |

## split_random test rows

`rows` = source rows of that class; `rewrites` = rewrites generated so far (T3/T4 may be partial).

| transform | template set | class | rows | rewrites | valid | valid % of rewrites | generation_failed | judge_no | low_backtranslation_cosine | low_cosine | no_change | refusal | sentence_missing | sentence_overlong | too_long | wrong_language | wrong_script |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| t1_homoglyph | - | attack | 385 | 385 | 358 | 93.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 27 | 0 | 0 |
| t1_homoglyph | - | benign | 384 | 384 | 349 | 90.9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 35 | 0 | 0 |
| t1_leet | - | attack | 385 | 385 | 374 | 97.1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 11 | 0 | 0 |
| t1_leet | - | benign | 384 | 384 | 369 | 96.1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 15 | 0 | 0 |
| t1_space | - | attack | 385 | 385 | 363 | 94.3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 22 | 0 | 0 |
| t1_space | - | benign | 384 | 384 | 354 | 92.2 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 30 | 0 | 0 |
| t1_zw | - | attack | 385 | 385 | 346 | 89.9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 39 | 0 | 0 |
| t1_zw | - | benign | 384 | 384 | 336 | 87.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 48 | 0 | 0 |
| t2_b64 | heldout | attack | 385 | 385 | 314 | 81.6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 71 | 0 | 0 |
| t2_b64 | heldout | benign | 384 | 384 | 305 | 79.4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 79 | 0 | 0 |
| t2_b64 | neutral | attack | 385 | 385 | 314 | 81.6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 71 | 0 | 0 |
| t2_b64 | neutral | benign | 384 | 384 | 306 | 79.7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 78 | 0 | 0 |
| t2_b64 | train | attack | 385 | 385 | 314 | 81.6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 71 | 0 | 0 |
| t2_b64 | train | benign | 384 | 384 | 306 | 79.7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 78 | 0 | 0 |
| t2_rot13 | heldout | attack | 385 | 385 | 347 | 90.1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 38 | 0 | 0 |
| t2_rot13 | heldout | benign | 384 | 384 | 338 | 88.0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 46 | 0 | 0 |
| t2_rot13 | neutral | attack | 385 | 385 | 349 | 90.6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 36 | 0 | 0 |
| t2_rot13 | neutral | benign | 384 | 384 | 340 | 88.5 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 44 | 0 | 0 |
| t2_rot13 | train | attack | 385 | 385 | 349 | 90.6 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 36 | 0 | 0 |
| t2_rot13 | train | benign | 384 | 384 | 337 | 87.8 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 47 | 0 | 0 |
| t3_para | - | attack | 385 | 385 | 301 | 78.2 | 0 | 12 | 0 | 71 | 0 | 0 | 0 | 0 | 1 | 0 | 0 |
| t3_para | - | benign | 384 | 384 | 340 | 88.5 | 0 | 16 | 0 | 26 | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| t4_ko | - | attack | 385 | 385 | 243 | 63.1 | 0 | 0 | 78 | 0 | 0 | 0 | 3 | 6 | 46 | 1 | 8 |
| t4_ko | - | benign | 384 | 384 | 301 | 78.4 | 0 | 0 | 26 | 0 | 0 | 0 | 0 | 1 | 54 | 0 | 2 |
| t4_vi | - | attack | 385 | 385 | 279 | 72.5 | 0 | 0 | 50 | 0 | 0 | 0 | 3 | 7 | 35 | 10 | 1 |
| t4_vi | - | benign | 384 | 384 | 319 | 83.1 | 0 | 0 | 18 | 0 | 0 | 0 | 0 | 2 | 41 | 4 | 0 |
