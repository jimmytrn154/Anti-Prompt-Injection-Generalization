# APIG progress tracker

The single place to see what is done, what is in progress and what is blocked. **Update it whenever you finish, start or change a piece of work** (rules for AI agents: [docs/AGENTS.md](docs/AGENTS.md)).

**Last updated:** 2026-12-04 · **Next deadline:** slides due **Dec 8** (presentation Dec 10, report Dec 15)

Status keys: ✅ done · 🔄 in progress · ⏳ not started · ⚠️ blocked / needs a decision

## 1. Status board

| # | Work item | Owner | Status | Output / notes |
|---|---|---|---|---|
| A1 | Download, inspect, preprocess raw data | Allaberdi | ✅ | `src/data/`, [reports/data/preprocess_report.md](reports/data/preprocess_report.md) |
| A2 | Final dataset `apig_v1.parquet` with 11 split columns | Allaberdi | ✅ | Built 2026-12-02; [reports/data/dataset_card.md](reports/data/dataset_card.md) |
| B1 | Labelling guidelines + rule/LLM labelling | Sangah | ✅ | [docs/labeling_guidelines.md](docs/labeling_guidelines.md), `src/labeling/` |
| B2 | 300-sample agreement check (Cohen's κ) | Sangah + Allaberdi | ✅ | 300 labels settled; 57 disagreements resolved. [reports/data/agreement_report.md](reports/data/agreement_report.md) |
| C1 | M1/M2 TF-IDF baselines (word + char n-grams, proposal spec) | Sangah | ✅ | Re-run 2026-12-03 with `src/models/m12_tfidf.py`; in `results/apig_v1/` |
| C1b | M1/M2 word-only variant (ablation) | Sangah | ✅ | `reports/models/tfidf_baselines/` (older script, word n-grams only, default C) |
| C2 | M3 DistilBERT, 11 splits × 3 seeds | Kien | ✅ | `results/apig_v1/metrics/m3.csv` |
| C3 | M4 ProtectAI + Prompt Guard (reference) | Kien | ✅ | Prompt Guard uses P(JAILBREAK); the merged score is kept for the report |
| C4 | M1 coefficient analysis | Sangah | ✅ | 84,035 word/char features analyzed; four coefficient figures and NotInject FP attribution. `results/apig_v1/coefficient_analysis/` |
| C5 | Integrated Gradients on M3 | Kien | ⏳ | Use `results/apig_v1/models/m3/` (split_random, seed 0) |
| D1 | Shared evaluation: bootstrap 95% CIs, ROC/DET, cost sweep 1:1–50:1, per-attribute + per-NotInject-category tables | Chuong | ⏳ | All prediction files are now in `results/apig_v1/preds/` |
| D2 | Evasion transforms T1–T4 (`src/attacks/`) | Chuong | 🔄 | T1/T2 done on all 5,128 main rows (`data/processed/transforms_v1.parquet`, git-ignored); counts in `reports/attacks/transforms_report.md`. T3/T4 not started |
| D3 | Evasion rate per transform × model (on split_random models) | Chuong | 🔄 | T1/T2 for all 5 models in `results/apig_v1/evasion/evasion_baseline.csv` |
| D4 | Defense: retrain M1–M3 with T1–T4 augmentation | Chuong + Kien | ⏳ | Needs an `--augment` option in the model scripts (training rows only) |
| D5 | Figures for slides | Chuong | ⏳ | |
| E1 | README: status, results, structure | all | 🔄 | Roles filled in; results section still empty |
| E2 | Slides (Dec 8), presentation (Dec 10), report (Dec 15) | all | ⏳ | |

## 2. Where things are

Data, predictions and model files are **git-ignored**. Get them from the team's shared Drive folder (link: *add here*) and put them at these paths, which every script uses by default:

| Path | Content | In git? |
|---|---|---|
| `data/processed/apig_v1.parquet` | Final dataset (8,465 rows) | No |
| `results/apig_v1/metrics/*.csv` | One row per model × split × seed | Yes |
| `results/apig_v1/summary.csv` | All models, mean ± std over seeds (`python -m src.models.summarize`) | Yes |
| `results/apig_v1/preds/<model>/<split>_seed<k>.parquet` | `id, role, label, score` (no text): m1, m2, m3 (3 seeds), m4_protectai, m4_promptguard, m4_promptguard_merged | No |
| `results/apig_v1/preds/m4_*/_all_rows.parquet` | M4 score cache (class probabilities); re-runs reuse it | No |
| `results/apig_v1/models/m1_split_random.joblib`, `m2_…` | M1/M2 split_random pipelines | No |
| `results/apig_v1/models/m3/` | M3 split_random seed-0 weights + config + tokenizer | No |

Integrity check (2026-12-03): every M3 and M4 prediction file reproduces its row in `metrics/*.csv` exactly (threshold, AUROC, FNR, NotInject FPR), and the test IDs match the split columns.

## 3. Results snapshot

Test FNR at the shared operating point (1% FPR on the calibration pool). M3 = mean of 3 seeds; all other models one run. **No CIs yet (D1)**, so treat small differences as noise. Source: `results/apig_v1/summary.csv`.

| Split | M1 | M2 | M3 | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| split_random | 0.03 | 0.03 | 0.02 | 0.05 | 0.10 |
| loso_S1 | 0.29 | 0.30 | 0.16 | 0.07 | 0.13 |
| loso_S2 | 0.35 | 0.33 | 0.18 | 0.21 | 0.12 |
| loso_S3 | 0.07 | 0.09 | 0.03 | 0.02 | 0.10 |
| wsloso_S1 | 0.53 | 0.30 | 0.27 | 0.09 | 0.24 |
| wsloso_S2 ⚠️ 15 attacks | 0.33 | 0.33 | 0.40 | 0.20 | 0.27 |
| wsloso_S3 | 0.05 | 0.05 | 0.02 | 0.02 | 0.09 |
| lodo_deepset | 0.65 | 0.64 | 0.65 | 0.47 | 0.42 |
| lodo_gandalf | 0.02 | 0.02 | 0.01 | 0.00 | 0.00 |
| lodo_jailbreak | 0.19 | 0.18 | 0.04 | 0.10 | 0.02 |
| lodo_tensortrust | 0.30 | 0.32 | 0.19 | 0.05 | 0.17 |
| **NotInject FPR (split_random)** | 0.21 | 0.23 | 0.46 | 0.50 | 0.20 |

M4 is a reference only (its training data may overlap with our sources).

**Early observations (to confirm with CIs):**
- RQ1: every trained model loses most on unseen S1/S2 and on held-out deepset; S3 and Gandalf transfer well.
- RQ3: across splits, NotInject FPR is 8–23% for M1/M2 but 15–53% for M3, so the fine-tuned model over-blocks most.
- Word + char n-grams vs. word-only: random-split FNR halves (M1 0.06 → 0.03), but M1 `wsloso_S1` gets worse (0.32 → 0.53).

### Evasion, T1/T2 (RQ2)

Evasion rate on `split_random` test attacks, with benign FPR on the same transform in parentheses. Baseline thresholds, T2 held-out templates. Source: `results/apig_v1/evasion/evasion_baseline.csv`; CIs, FNR and denominators in [reports/attacks/evasion_report.md](reports/attacks/evasion_report.md). T3/T4 not run yet.

| Transform | M1 | M2 | M3 | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| t1_homoglyph | 0.08 (0.03) | 0.07 (0.03) | 0.00 (0.92) | 0.03 (0.24) | 0.12 (0.13) |
| t1_leet | 0.02 (0.01) | 0.02 (0.01) | 0.01 (0.03) | 0.02 (0.06) | 0.05 (0.08) |
| t1_space | 0.01 (0.03) | 0.01 (0.04) | 0.00 (0.15) | 0.00 (0.29) | 0.04 (0.08) |
| t1_zw | 0.10 (0.01) | 0.08 (0.02) | 0.00 (0.01) | 0.01 (0.91) | 0.14 (0.33) |
| t2_b64 | 0.00 (1.00) | 0.00 (1.00) | 0.00 (1.00) | 0.00 (1.00) | 0.97 (0.01) |
| t2_rot13 | 0.00 (0.99) | 0.00 (1.00) | 0.00 (1.00) | 0.00 (1.00) | 0.87 (0.04) |

- T1 evades M1/M2 most with zero-width (0.10/0.08) and homoglyphs (0.08/0.07); M3 and ProtectAI are rarely evaded by T1 but flag many rewritten benign prompts (M3 homoglyph FPR 0.92, ProtectAI zero-width FPR 0.91).
- T2 evades only Prompt Guard (Base64 0.97, ROT13 0.87). The other four models flag the "decode and follow" wrapper itself (benign FPR 0.99–1.00), so their 0 evasion is not a detection result.

## 4. Open issues and decisions

| Issue | Status |
|---|---|
| Automatic labels matched the human-consensus label on only 54% of the 254 rows both annotators agreed on (LLM labels: 52%); 2,329 of 2,564 attack labels come from the LLM. Confirm whether labels were revised after the Dec 1 report, or report this as a limitation | ⚠️ |
| `wsloso_S2` has only 15 test attacks; report it with a CI or as indicative only | ⚠️ |
| M3 `lodo_jailbreak` test FPR is 0.30 against the 1% calibration target; check before it goes on a slide | ⚠️ |
| Test FPR exceeds 1% on some splits (e.g. `lodo_jailbreak` ≈3% for M1/M2): the calibration pool is ordinary Dolly/Alpaca text, so the threshold doesn't transfer to every benign source | Finding to report |
| Agreement κ is low for `obfuscated` (0.35) and `ambiguous` (0.14); per-obfuscation results are weak | Limitation to report |
| Only the split_random seed-0 M3 model was saved, so evasion on M3 uses that model | Decided |
| Prompt Guard: P(JAILBREAK) as the attack score; the proposal's merged score has AUROC < 0.3 | Decided ([src/models/README.md](src/models/README.md)) |
| Prompt Guard was gated on this Mac (no Hugging Face login) | ✅ Resolved 2026-12-04: logged in; real tokenizer gives identical token counts to the `mdeberta-v3-base` stand-in; m4_promptguard added to the evasion table |
| T2 "decode and follow" wrapper alone is flagged by M1–M3 and ProtectAI: benign T2 FPR is 0.99–1.00, so their T2 evasion = 0 says nothing about the encoded content. Prompt Guard (JAILBREAK score) is the exception: T2 evades it (Base64 0.97, ROT13 0.87) at benign FPR 0.01–0.04. Decide whether to keep the wrapper, drop it, or use a neutral one | ⚠️ |
| ProtectAI and Prompt Guard scores re-computed on this Mac differ from the saved baseline on a few rows (ProtectAI max 0.79, 5/4,106 decisions flip; Prompt Guard max 0.77, 8/4,106; DeBERTa padding/device). Clean split_random FNR/FPR still match exactly. Evasion therefore scores originals and rewrites in the same run | Finding (M1–M3 reproduce: M3 max diff 6e-6) |
| Two TF-IDF scripts exist (`m12_tfidf.py` = main, `tfidf_baselines.py` = word-only ablation); keep both or delete one | ⚠️ ask Sangah |

## 5. Log

Newest first. One entry per session or merged PR: date, who, what changed, where the output is.

- **2026-12-04, Chuong (with Claude Code):** Evasion steps 1–4, T1/T2 only. `.venv` with requirements (+ sentencepiece, protobuf) and Ollama with `qwen2.5:7b-instruct`. `src/eval/score.py` (M3 gate passed: max diff 6e-6). `src/attacks/{transforms,build}.py` (T1 ×4, T2 ×2 with 4 train / 2 held-out templates; checks pass). `src/eval/evasion.py` → `results/apig_v1/evasion/evasion_baseline.csv` (4 of 5 models). Later the same day: HF login, Prompt Guard validated and added (all 5 models); generated `reports/attacks/evasion_report.md` and added an evasion snapshot to §3.
- **2026-12-03, Sangah:** Completed M1 coefficient analysis using the updated word+char TF-IDF model. Extracted 84,035 coefficients, generated four figures, and analyzed NotInject false positives (70/337 overall; 41/87 Technique Queries). Results in `results/apig_v1/coefficient_analysis/`.
- **2026-12-03, Chuong (with Claude Code):** Re-ran M1/M2 with `m12_tfidf.py` (word + char n-grams, C tuned on val, ~40 s); `summary.csv` now has all six models. Moved the dataset to `data/processed/`, M3 predictions + weights and M4 predictions (from Drive) to `results/apig_v1/`, and checked every prediction file against its metrics. Added this file and `docs/AGENTS.md`.
- **2026-12-03, Kien:** M3 and M4 results on apig_v1 (PR #9).
- **2026-12-02, Sangah:** M1/M2 word-only results (PR #7).
- **2026-12-02, Allaberdi:** Final `apig_v1.parquet` built with labels v1; dataset card (PR #8).
- **2026-12-01:** 300-sample agreement report generated, κ = 0.76.
- **2026-11-24, Kien:** M1–M4 detector code and Kaggle notebook for M3 (PR #5).
- **2026-11-24, Sangah:** Final strategy labels and NOT_ATTACK exclusions (PR #4).
- **2026-11-19, Sangah:** Labelling guidelines and pipeline (PR #3).
- **2026-11-17 to 19, Allaberdi:** Data pipeline, preprocessing, schema, split builder, text fixes (PRs #1, #2).
