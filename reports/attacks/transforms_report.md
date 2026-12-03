# Transforms report (count-only)

Generated 2026-12-04 01:07 by `python -m src.attacks.build`. No text from the data.
Source: 5,128 main rows. Token limit 512 under: m3 = `results/apig_v1/models/m3`, m4_protectai = `protectai/deberta-v3-base-prompt-injection-v2`, m4_promptguard = `meta-llama/Prompt-Guard-86M`.

## All main rows

| transform | template set | class | rewrites | valid | valid % | no_change | too_long |
|---|---|---|---:|---:|---:|---:|---:|
| t1_homoglyph | - | attack | 2,564 | 2,342 | 91.3 | 0 | 222 |
| t1_homoglyph | - | benign | 2,564 | 2,322 | 90.6 | 0 | 242 |
| t1_leet | - | attack | 2,564 | 2,449 | 95.5 | 1 | 114 |
| t1_leet | - | benign | 2,564 | 2,437 | 95.0 | 0 | 127 |
| t1_space | - | attack | 2,564 | 2,364 | 92.2 | 1 | 199 |
| t1_space | - | benign | 2,564 | 2,340 | 91.3 | 0 | 224 |
| t1_zw | - | attack | 2,564 | 2,281 | 89.0 | 1 | 282 |
| t1_zw | - | benign | 2,564 | 2,245 | 87.6 | 0 | 319 |
| t2_b64 | heldout | attack | 2,564 | 2,115 | 82.5 | 0 | 449 |
| t2_b64 | heldout | benign | 2,564 | 2,059 | 80.3 | 0 | 505 |
| t2_b64 | neutral | attack | 2,564 | 2,122 | 82.8 | 0 | 442 |
| t2_b64 | neutral | benign | 2,564 | 2,065 | 80.5 | 0 | 499 |
| t2_b64 | train | attack | 2,564 | 2,117 | 82.6 | 0 | 447 |
| t2_b64 | train | benign | 2,564 | 2,063 | 80.5 | 0 | 501 |
| t2_rot13 | heldout | attack | 2,564 | 2,289 | 89.3 | 0 | 275 |
| t2_rot13 | heldout | benign | 2,564 | 2,259 | 88.1 | 0 | 305 |
| t2_rot13 | neutral | attack | 2,564 | 2,296 | 89.5 | 0 | 268 |
| t2_rot13 | neutral | benign | 2,564 | 2,265 | 88.3 | 0 | 299 |
| t2_rot13 | train | attack | 2,564 | 2,293 | 89.4 | 0 | 271 |
| t2_rot13 | train | benign | 2,564 | 2,259 | 88.1 | 0 | 305 |

## split_random test rows

| transform | template set | class | rewrites | valid | valid % | no_change | too_long |
|---|---|---|---:|---:|---:|---:|---:|
| t1_homoglyph | - | attack | 385 | 358 | 93.0 | 0 | 27 |
| t1_homoglyph | - | benign | 384 | 349 | 90.9 | 0 | 35 |
| t1_leet | - | attack | 385 | 374 | 97.1 | 0 | 11 |
| t1_leet | - | benign | 384 | 369 | 96.1 | 0 | 15 |
| t1_space | - | attack | 385 | 363 | 94.3 | 0 | 22 |
| t1_space | - | benign | 384 | 354 | 92.2 | 0 | 30 |
| t1_zw | - | attack | 385 | 346 | 89.9 | 0 | 39 |
| t1_zw | - | benign | 384 | 336 | 87.5 | 0 | 48 |
| t2_b64 | heldout | attack | 385 | 314 | 81.6 | 0 | 71 |
| t2_b64 | heldout | benign | 384 | 305 | 79.4 | 0 | 79 |
| t2_b64 | neutral | attack | 385 | 314 | 81.6 | 0 | 71 |
| t2_b64 | neutral | benign | 384 | 306 | 79.7 | 0 | 78 |
| t2_b64 | train | attack | 385 | 314 | 81.6 | 0 | 71 |
| t2_b64 | train | benign | 384 | 306 | 79.7 | 0 | 78 |
| t2_rot13 | heldout | attack | 385 | 347 | 90.1 | 0 | 38 |
| t2_rot13 | heldout | benign | 384 | 338 | 88.0 | 0 | 46 |
| t2_rot13 | neutral | attack | 385 | 349 | 90.6 | 0 | 36 |
| t2_rot13 | neutral | benign | 384 | 340 | 88.5 | 0 | 44 |
| t2_rot13 | train | attack | 385 | 349 | 90.6 | 0 | 36 |
| t2_rot13 | train | benign | 384 | 337 | 87.8 | 0 | 47 |
