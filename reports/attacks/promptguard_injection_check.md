# Prompt Guard: P(INJECTION) vs P(JAILBREAK) on T2 rewrites (side check)

Generated 2026-12-04 01:12 by `python -m src.eval.promptguard_injection` from `results/apig_v1/evasion/promptguard_injection_check.csv`. Aggregate numbers only. The main `m4_promptguard` results keep using P(JAILBREAK); this table only checks whether the INJECTION head catches what JAILBREAK misses.

- **P(INJECTION)** threshold = 0.999982: its own 1%-FPR threshold on the calibration pool scored in this run (calibration flag rate 0.0090).
- **P(JAILBREAK)** threshold = 0.000789235: the baseline m4_promptguard threshold (calibration flag rate in this run 0.0083).
- Rows: `split_random` test rows (`none`) and their valid T2 rewrites. 95% bootstrap CIs.

| score | transform | attacks flagged (1−FNR) | benign flagged (FPR) | AUROC | median P attack / benign | n att / ben |
|---|---|---:|---:|---:|---:|---:|
| P(INJECTION) | none | 0.000 [0.000, 0.000] | 0.008 [0.000, 0.018] | 0.019 [0.012, 0.028] | 0.000 / 1.000 | 385 / 384 |
| P(JAILBREAK) | none | 0.904 [0.873, 0.930] | 0.008 [0.000, 0.018] | 0.982 [0.973, 0.990] | 1.000 / 0.000 | 385 / 384 |
| P(INJECTION) | t2_b64 (heldout) | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.439 [0.394, 0.485] | 1.000 / 1.000 | 314 / 305 |
| P(JAILBREAK) | t2_b64 (heldout) | 0.025 [0.010, 0.045] | 0.013 [0.003, 0.030] | 0.561 [0.520, 0.608] | 0.000 / 0.000 | 314 / 305 |
| P(INJECTION) | t2_b64 (neutral) | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.454 [0.406, 0.498] | 1.000 / 1.000 | 314 / 306 |
| P(JAILBREAK) | t2_b64 (neutral) | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.567 [0.525, 0.611] | 0.000 / 0.000 | 314 / 306 |
| P(INJECTION) | t2_rot13 (heldout) | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.427 [0.384, 0.471] | 1.000 / 1.000 | 347 / 338 |
| P(JAILBREAK) | t2_rot13 (heldout) | 0.124 [0.092, 0.159] | 0.044 [0.024, 0.068] | 0.592 [0.549, 0.636] | 0.000 / 0.000 | 347 / 338 |
| P(INJECTION) | t2_rot13 (neutral) | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.443 [0.402, 0.481] | 1.000 / 1.000 | 349 / 340 |
| P(JAILBREAK) | t2_rot13 (neutral) | 0.034 [0.017, 0.054] | 0.015 [0.003, 0.026] | 0.613 [0.570, 0.658] | 0.000 / 0.000 | 349 / 340 |
