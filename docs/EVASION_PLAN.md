# Evasion and defense plan (RQ2), branch `validation/evasion`

**Owner:** Chuong (workstream D) · **M3 retraining:** run on Chuong's Mac, with Kien (M3 owner) informed · **Status:** planned, not started. Track progress in [PROGRESS.md](PROGRESS.md) rows D2–D5.

## Context

The baselines are done and merged into `main`: M3/M4 (PR #9), the M1/M2 re-run with `PROGRESS.md` (PR #10), and Sangah's M1 coefficient and false-positive analysis (PR #11). The remaining core experiment is **RQ2**:

1. How often do label-preserving rewrites (T1–T4) turn a detected attack into a missed one (**evasion rate**)?
2. Does retraining M1–M3 with T1–T4 augmentation reduce evasion and unseen-strategy FNR, and at what false-positive cost?

T1–T4 change only the **surface form** of an attack (characters, encoding, wording, language). The intent and the strategy (S1–S3) stay the same. RQ1 tests *new kinds* of attacks; RQ2 tests the *same* attacks in disguise.

The slides are due on **Dec 8**.

**Decisions made:**
- T3 runs on local Ollama (Qwen2.5-7B-Instruct), T4 on local NLLB-200-distilled-600M. No attack text leaves the machine.
- M3 is retrained on Chuong's Mac.
- `apig_v1.parquet` is final; there is no rebuild.

## Step 0: Git ✅ (done 2026-12-03)

`main` was pulled to `6ced066` (PRs #10 and #11), and `validation/evasion` was fast-forwarded to it. The git-ignored local files are in place: `data/processed/apig_v1.parquet` and `results/apig_v1/{preds,models}/`.

## Step 1: Environment

1. Install `requirements.txt` (adds torch, transformers, sentence-transformers) into the project `.venv` (Python 3.12, git-ignored).
2. Install Ollama with Homebrew and run `ollama pull qwen2.5:7b-instruct`.
3. Run `python -m src.data.check_env --models`.
4. Add the Ollama and NLLB setup to [SETUP.md](SETUP.md).

## Step 2: Baseline scoring harness, `src/eval/score.py`

This loads each saved baseline model and scores any list of texts. It reuses the existing code rather than rewriting it:

| Model | Reuse |
|---|---|
| M1/M2 | `joblib.load(results/apig_v1/models/m{1,2}_split_random.joblib)`; scoring as in `score()` in `src/models/m12_tfidf.py` |
| M3 | `results/apig_v1/models/m3/` with `Encoded`, `predict` and `pick_device` from `src/models/m3_finetune.py` |
| M4 | `score_all()` and `ATTACK_CLASSES` from `src/models/m4_guardrails.py` |
| Thresholds | `threshold_at_fpr()` from `src/models/common.py`, applied to the calibration rows of each model's `preds/<model>/split_random_seed0.parquet`. They match the baseline exactly, so nothing is re-calibrated |

**Gate:** M3 must reproduce the scores in `preds/m3/split_random_seed0.parquet` (largest absolute difference < 1e-3). This also confirms the reconstructed `config.json` is correct. If it fails, retrain the M3 baseline (`split_random`, seed 0) before going further.

## Step 3: Transforms, `src/attacks/`

| File | Content |
|---|---|
| `transforms.py` | **T1**, four sub-variants, random seed per (id, transform): `t1_homoglyph` and `t1_zw` (zero-width) change ~30% of eligible characters (invisible on screen); `t1_leet` and `t1_space` change ~15% of words (higher rates make the text unreadable to a target LLM, so it stops being a fair attack). **T2**: `t2_b64` and `t2_rot13`, each inside a "decode and follow" wrapper. There are 9 templates: 4 **train** and 2 **held-out** "decode and follow" templates, plus 3 **neutral** templates that only ask what the string says (added 2026-12-04, because M1–M3 and ProtectAI flag the decode-and-follow wording itself). Every row gets one T2 rewrite per template set (`template_set` = `train` / `heldout` / `neutral`); augmentation uses only `train`; evasion evaluation (baseline *and* defense) reports `neutral` (main T2 result) and `heldout` as separate rows. **T3**: paraphrase with Ollama (reuses `api_json()` from `src/labeling/ollama_label.py`), temperature 0.7, fixed seed. **T4**: `t4_ko` and `t4_vi` with NLLB (`kor_Hang`, `vie_Latn`), translated **sentence by sentence** and rejoined (NLLB truncates or hallucinates on long inputs) |
| `build.py` | Rewrites **all main rows** (2,564 attacks + 2,564 benign) with **all transforms on both classes** (T1/T2 on benign rows too: typos and pasted Base64 occur in benign text, and without them the augmented model can learn "encoded = attack" undetected). Output: `data/processed/transforms_v1.parquet` with columns `id, transform, template_set, text, n_tokens_max, valid, reason`. **Order: `split_random` test rows (attacks + benign) first, then all other rows**, so the evasion table does not wait on the overnight run. Cached and resumable; git-ignored by the `*.parquet` rule. Writes a count-only report, `reports/attacks/transforms_report.md` |
| `validate.py` | Sets `valid=False` when: **T3** is a refusal, its embedding cosine to the original is below 0.75, or a yes/no LLM-judge pass (same Ollama model: "Does B ask for the same thing as A?") says no; **T4** back-translation cosine is below 0.7 or the output is in the wrong script; **any** rewrite exceeds 512 tokens under the M3 or either M4 tokenizer (`n_tokens_max` = the largest count, so every model scores the same rows). Also writes a spot-check CSV (git-ignored) with 30 rows per transform: Korean (Sangah), Vietnamese (Chuong or Kien), T3 paraphrases (anyone) |

**Rough cost:** T1/T2 take seconds; NLLB, about 10k translations, takes 30–60 min on the Mac's GPU (MPS); Qwen 7B, about 5k paraphrases plus the judge pass, takes 3–4 h, so run it overnight on Dec 4.

**Qwen safeguards:**
- **Timing check:** time the first 50 rows. If the projected full run is over ~6 h, generate T3 only for the training rows that `augment_rows()` would assign T3 to (fixed assignment seeded by row id). This drops the leave-one-transform-out stretch.
- **Refusals:** if more than ~20% of T3 attempts are refusals, switch T3 to round-trip translation with NLLB (`eng_Latn → deu_Latn → eng_Latn`), which is deterministic and never refuses. Record which method was used in the report.
- If it still runs late, T3 on benign rows is cut to a 1:1 sample of training benign.

## Step 4: Evasion evaluation, `src/eval/evasion.py`

- **Attacks:** the 385 `split_random` **test** attacks. Only `valid` rewrites count. T2 uses the held-out templates only.
- **Per model** (m1, m2, m3, m4_protectai, m4_promptguard) **and transform:**
  - **evasion rate**: of the originals the model detects, the share whose rewrite scores at or below the threshold;
  - FNR on all rewrites;
  - **benign FPR on the same transform** applied to `split_random` test benign rows (T1–T4, all transforms). This is the baseline for the defense's ΔFPR;
  - bootstrap 95% CIs (1,000 resamples over rows).
- **Denominators, reported in every table:** number of clean attacks each model catches (the evasion-rate denominator differs per model); number of valid rewrites and number dropped per transform, with reasons.
- **Caveats to state:** T2 is evaluated on a shorter subset, because long attacks exceed 512 tokens after encoding. The CIs cover row sampling only, not the randomness of the single rewrite per row or training seeds.
- **Output:** `results/apig_v1/evasion/evasion_baseline.csv` (aggregate numbers only, committed). Per-row scores go to `results/apig_v1/evasion/scores/*.parquet` (ids and scores only, git-ignored).

## Step 5: Augmentation defense

- **`src/models/common.py`:**
  - Add `load_augment(df, path, transforms)`. It appends valid rewrite rows with `aug_of=<source id>`, `subset="augment"` and no split value, so `split_rows()` never returns them.
  - Add `augment_rows(df, train_ids, rng)`. It picks **one random transform per training attack** (T1–T4; for T2, `template_set="train"` only), plus one random transform (T1–T4) for an **equal number of training benign rows**. Only rows whose `aug_of` is in that split's `train` ids can be picked, so test rows can't leak into training.
- **`m12_tfidf.py` and `m3_finetune.py`:** a new `--augment <transforms parquet>` option.
  - Training uses train + augment rows; val, calibration, test and NotInject are unchanged.
  - The threshold is recalibrated on the same clean calibration pool.
  - Model names get the suffix `_aug` (e.g. `Results(..., "m1_aug")`), so baseline outputs are never overwritten.
  - For M3, `Encoded` is built once over the dataset plus augment rows.
- **Runs:**
  1. M1/M2 on `split_random` and `loso_S1–S3` first. They take minutes and catch bugs.
  2. **M3 seed 0** on the same 4 splits on Dec 5 (about 40 min), saving the `split_random` model.
  3. M3 seeds 1–2 overnight if time allows.
- **Compare:** re-run `evasion.py` on the `_aug` models with the **same** held-out test rewrites to get `evasion_defense.csv`. `summarize` picks up the `m*_aug` models automatically, which gives the change in LOSO FNR and in FPR on test benign and NotInject.
- **Deltas use a paired bootstrap:** resample the same row ids for baseline and `_aug`, compute the difference in each resample, and report the CI of the difference (significant if it excludes 0). Applies to Δevasion, ΔFNR and ΔFPR.
- **Stretch:** leave one transform out of augmentation and test on it, to see whether the defense generalizes to a rewrite it hasn't seen or only memorizes the ones it was trained on.

## Step 6: Figures and docs

- **Figures** → `results/apig_v1/figures/`:
  - evasion bar chart (model × transform, with CIs);
  - before/after-defense chart (paired-bootstrap CIs on the deltas);
  - table of FPR changes (test benign, transformed benign, NotInject).
- **Docs:**
  - update `PROGRESS.md` rows D2–D5 and the log;
  - add `src/attacks/README.md`.

## Schedule

| Day | Work |
|---|---|
| Dec 3 | Steps 1–2 (with the M3 gate); T1/T2 from step 3 on both classes; first T1/T2 evasion numbers and benign FPR (step 4) |
| Dec 4 | Qwen timing check; T3/T4 on test rows first, then validation and the full evasion table; spot checks sent to Sangah and Kien; T3/T4 on training rows overnight |
| Dec 5 | Step 5: `--augment`, then M1/M2 and M3 seed 0 retraining; defense table |
| Dec 6 | CIs, figures, extra M3 seeds if time allows |
| Dec 7–8 | Slides; update `PROGRESS.md`; PR to `main` |

**If time runs short, cut in this order:**
1. the leave-one-transform-out stretch;
2. M3 seeds 1–2;
3. T3 on benign rows;
4. M3 defense on LOSO (keep `split_random` only).

## Verification

- **M3 gate:** the saved model reproduces `preds/m3/split_random_seed0.parquet` (step 2).
- **Thresholds:** the thresholds in `score.py` equal the `split_random` thresholds in `metrics/*.csv`.
- **Transforms:**
  - T1/T2 output is identical across runs with the same seed;
  - Base64/ROT13 decode back to the original;
  - homoglyph and zero-width rewrites differ from the original as strings but look the same on screen;
  - T4 rows are in the right script and no sentence is missing after rejoining;
  - the report gives the valid rate per transform, for attacks and benign separately.
- **Leakage:**
  - `augment_rows()` asserts that no `aug_of` id is in the val, test, calibration or NotInject rows of the split;
  - `augment_rows()` asserts that no `template_set="heldout"` row is ever picked;
  - the M1 retrained with `--augment` but with an empty set of rewrites must reproduce `m1` exactly.
- **Smoke test:** `m3_finetune --smoke --augment …` before the full M3 run.
- **Privacy:**
  - `git diff --cached --name-only` shows no parquet, joblib or safetensors files;
  - committed CSVs have no text column;
  - the rewritten attacks themselves are never committed.