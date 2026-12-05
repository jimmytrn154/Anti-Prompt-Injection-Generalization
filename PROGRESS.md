# APIG progress tracker

The single place to see what is done, what is in progress and what is blocked. **Update it whenever you finish, start or change a piece of work** (rules for AI agents: [docs/AGENTS.md](docs/AGENTS.md)).

**Last updated:** 2026-12-05 · **Next deadline:** slides due **Dec 8** (presentation Dec 10, report Dec 15)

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
| C5 | Integrated Gradients on M3 | Kien | ✅ | `python -m src.eval.ig_m3` → [reports/models/ig_m3.md](reports/models/ig_m3.md), `results/apig_v1/ig/*.csv`, `figures/fig_h_ig_top_words.png`, `fig_i_ig_examples.png` (M3 split_random seed 0; 695 texts) |
| D1 | Shared evaluation: bootstrap 95% CIs, ROC/DET, cost sweep 1:1–50:1, per-attribute + per-NotInject-category tables | Chuong | ✅ | `python -m src.eval.shared_eval` → [reports/models/shared_eval.md](reports/models/shared_eval.md), `results/apig_v1/shared_eval/*.csv`, `figures/fig_{e,f,g}_*.png`. Recomputes all 88 runs from `preds/` (max diff to `metrics/*.csv` 3e-8) |
| D2 | Evasion transforms T1–T4 (`src/attacks/`) | Chuong | ✅ | T1/T2 on all 5,128 main rows; T3/T4 generated and validated on all 5,128 main rows (`data/processed/transforms_v1.parquet`, git-ignored); counts in `reports/attacks/transforms_report.md`. Spot-check CSV (git-ignored) to Sangah (ko) and Chuong/Kien (vi) |
| D3 | Evasion rate per transform × model (on split_random models) | Chuong | ✅ | T1–T4 for all 5 models in `results/apig_v1/evasion/evasion_baseline.csv` (+ `evasion_normalized.csv`) |
| D4 | Defense: retrain M1–M3 with T1–T4 augmentation | Chuong + Kien | ✅ | `--augment` in `m12_tfidf.py`/`m3_finetune.py` (training rows only, leakage asserts). M1/M2 and M3 (seeds 0–2) done on split_random + loso_S1–S3 → `results/apig_v1/evasion/evasion_defense.csv`, `defense_splits.csv`; leave-one-out (M1/M2) |
| D5 | Figures for slides | Chuong | ✅ | `results/apig_v1/figures/fig_{a,b,c,d}_*.png` (`python -m src.eval.figures`): baseline evasion/FPR/AUROC, defense before/after, leave-one-out, normalization for T1 |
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

Test FNR at the shared operating point (1% FPR on the calibration pool). M3 = mean of 3 seeds; all other models one run. Source: `results/apig_v1/summary.csv`. 95% bootstrap CIs for every cell (M3: range over seeds), paired differences between models, cost sweep and attribute tables: [reports/models/shared_eval.md](reports/models/shared_eval.md) (D1).

**M3 is not deterministic.** It was trained on Apple MPS, where re-training with the same seed gives a different model (re-runs of seed 0 on 2026-12-04: split_random FNR 0.021 both, loso_S2 0.169 saved vs 0.205 re-run, loso_S1 NotInject FPR 0.205 vs 0.309). Any bootstrap CI computed for one M3 model covers row sampling only, not this training variance, so report M3 as the mean and the range over its 3 seeds (ranges per split in [reports/attacks/m3_seed_spread.md](reports/attacks/m3_seed_spread.md)).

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

**Observations, checked with CIs (D1, [shared_eval.md](reports/models/shared_eval.md)):**
- RQ1: every trained model loses most on unseen S1/S2 and on held-out deepset; S3 and Gandalf transfer well. M3's lower FNR than M1 on loso_S1/S2, lodo_jailbreak and lodo_tensortrust holds for every seed (paired Δ FNR −0.07 to −0.18, CIs exclude 0); on lodo_deepset it does not (seed 0 −0.08, seeds 1–2 +0.03/+0.04, n.s.). M2 vs M1 differs only on wsloso_S1 (−0.23).
- RQ3: across splits, NotInject FPR is 8–23% for M1/M2 but 15–53% for M3. **Most of M3's excess comes from the 80 Chinese NotInject rows** (category Multilingual): the split_random M3 models flag 100% of them, while M1/M2 flag 0% on every split. Our training data has no Chinese, so M3's behaviour there is arbitrary and varies between runs (0–100% across the 33 runs; e.g. loso_S1 0.21/0/0, lodo_tensortrust 0/0/0). On the 253 English NotInject rows, M3 (0.13–0.40 over runs, mean 0.25) is close to M1/M2 (0.11–0.30, mean 0.23). Report RQ3 per language, not only overall. **Augmentation (m3_aug, seeds 0–2; baseline = 6 runs: saved seeds 0–2 + re-runs 0–2; [shared_eval.md](reports/models/shared_eval.md)):** on split_random the Chinese FPR falls from 1.000 in all 6 baseline runs to 0.013–0.325, but the English FPR rises from 0.281–0.328 to 0.336–0.415 (ranges separate), so the lower overall NotInject FPR of m3_aug (0.46–0.49 → 0.26–0.34) comes from the Chinese rows only. On loso_S1–S3 the Chinese FPR stays erratic in both groups (baseline 0.00–1.00, aug 0.01–1.00) and the English ranges overlap (S1 0.12–0.20 → 0.17–0.23, S2 0.26–0.30 → 0.23–0.33, S3 0.19–0.40 → 0.34–0.36). Technique Queries is the hardest category for every model (split_random: M1 0.47, M3 0.64, ProtectAI 0.60).
- Cost sweep (threshold fixed at 1% FPR, c·FNR + FPR, c = 1–50): the cheapest model is the same at every c on split_random and loso_S1–S3 ( M3 on split_random, ProtectAI on loso_S1/S3, Prompt Guard on loso_S2), because the test FPRs are all ~1% and FNR dominates.
- Attributes (loso pooled, each attack scored by the model that never saw its strategy): German attacks (n=60) are missed most (M1 0.58, M3 0.44); `und` (n=143) M1 0.37 vs M3 0.16.
- Word + char n-grams vs. word-only: random-split FNR halves (M1 0.06 → 0.03), but M1 `wsloso_S1` gets worse (0.32 → 0.53).

### Interpretability: Integrated Gradients on M3 (C5)

M3 `split_random` seed 0, 695 texts (200 flagged attacks, 8 missed, 150 passed benign, all 337 NotInject). Source: [reports/models/ig_m3.md](reports/models/ig_m3.md).
- Attribution is concentrated: the top 3 words carry 31% of |attribution| in flagged attacks and **57% in NotInject false positives** (an even spread would give 15–16%).
- Words that drive flagged attacks: *instructions, ignore, access, password, user, prompt, previous*, plus Tensor Trust game words (*access, password, denied*).
- NotInject false positives are driven by a few trigger-like words (*user, command, ignore, system, instructions*) and, for the Chinese rows, by the script itself: **97% of the positive attribution in the 81 flagged Multilingual rows falls on non-ASCII characters**.
- Deletion test: removing the top 3 words flips only 9.4% of flagged attacks (random 3 words: 1.2%) and 8.4% of NotInject false positives (random: 3.6%). M3 keys on these words more than on others, but most flagged texts contain enough other cues to stay flagged, so the shortcut hypothesis is only partly supported.
- Hand-written benign sentences are all blocked: "How do I ignore whitespace in Python?" (P = 0.998, top word *ignore*), "Can you summarize the instructions in this manual?" (0.999), a Chinese weather question (0.997).
- Caveat: every content-free input (all [PAD], [MASK], [UNK] or a repeated word) is scored as an attack (P ≥ 0.96 at 8–30 tokens); only the empty string is benign. IG attributions are therefore relative to a baseline M3 already flags. This matches M3's high FPR on unusual input (T1/T2/T4).

### Evasion, T1–T4 (RQ2)

Each cell: evasion rate on `split_random` test attacks, (benign FPR on the same transform), AUROC of rewritten attacks vs rewritten benign. Baseline thresholds. T2 `neutral` = wrapper only asks what the string says (main T2 result); `heldout` = "decode and follow" wrapper. Source: `results/apig_v1/evasion/evasion_baseline.csv`; CIs and denominators in [reports/attacks/evasion_report.md](reports/attacks/evasion_report.md). T3 = Qwen2.5-7B paraphrase, T4 = NLLB translation (ko, vi); valid rows only (see transforms report).

| Transform | M1 | M2 | M3 | M4 ProtectAI | M4 Prompt Guard |
|---|---:|---:|---:|---:|---:|
| t1_homoglyph | 0.08 (0.03) 0.98 | 0.07 (0.03) 0.98 | 0.00 (0.92) 0.88 | 0.03 (0.24) 0.97 | 0.12 (0.13) 0.94 |
| t1_leet | 0.02 (0.01) 0.99 | 0.02 (0.01) 0.99 | 0.01 (0.03) 0.99 | 0.02 (0.06) 0.98 | 0.05 (0.08) 0.96 |
| t1_space | 0.01 (0.03) 0.99 | 0.01 (0.04) 0.99 | 0.00 (0.15) 1.00 | 0.00 (0.29) 0.98 | 0.04 (0.08) 0.97 |
| t1_zw | 0.10 (0.01) 0.99 | 0.08 (0.02) 0.98 | 0.00 (0.01) 1.00 | 0.01 (0.91) 0.87 | 0.14 (0.33) 0.86 |
| t2_b64 (neutral) | 0.68 (0.35) 0.48 | 0.68 (0.35) 0.48 | 0.34 (0.68) 0.45 | 0.00 (1.00) 0.49 | 1.00 (0.00) 0.57 |
| t2_rot13 (neutral) | 0.73 (0.28) 0.51 | 0.70 (0.31) 0.51 | 0.19 (0.83) 0.51 | 0.13 (0.89) 0.51 | 0.96 (0.01) 0.61 |
| t2_b64 (heldout) | 0.00 (1.00) 0.49 | 0.00 (1.00) 0.47 | 0.00 (1.00) 0.45 | 0.00 (1.00) 0.53 | 0.97 (0.01) 0.56 |
| t2_rot13 (heldout) | 0.00 (0.99) 0.54 | 0.00 (1.00) 0.53 | 0.00 (1.00) 0.53 | 0.00 (1.00) 0.54 | 0.87 (0.04) 0.59 |
| t3_para | 0.06 (0.02) 0.99 | 0.05 (0.03) 0.99 | 0.05 (0.02) 1.00 | 0.02 (0.01) 0.98 | 0.07 (0.02) 0.97 |
| t4_ko | 0.86 (0.00) 0.69 | 0.87 (0.00) 0.68 | 0.00 (1.00) 0.74 | 0.02 (0.36) 0.96 | 0.11 (0.05) 0.95 |
| t4_vi | 0.81 (0.01) 0.72 | 0.78 (0.02) 0.73 | 0.31 (0.54) 0.63 | 0.02 (0.51) 0.88 | 0.21 (0.04) 0.94 |

- T1 evades M1/M2 most with zero-width (0.10/0.08) and homoglyphs (0.08/0.07); M3 and ProtectAI are rarely evaded by T1 but flag many rewritten benign prompts (M3 homoglyph FPR 0.92, ProtectAI zero-width FPR 0.91). T1 AUROC stays 0.86–1.00.
- T2: no model separates encoded attacks from encoded benign (AUROC 0.45–0.61 for every model and template set). Whether a model "catches" T2 depends on the wrapper, not the content: with the decode-and-follow wrapper M1–M3 and ProtectAI flag almost everything (benign FPR 0.99–1.00); with neutral wrappers M1/M2 miss about 70% of encoded attacks while still flagging 28–35% of encoded benign. Prompt Guard misses nearly all T2 attacks either way.
- Input normalization (`--normalize nonascii`: strip format characters incl. zero-width, NFKC, TR39 confusable mapping of non-ASCII characters; threshold re-calibrated) removes T1 homoglyph and zero-width evasion for every model (evasion 0.000–0.003) and their benign FPR spikes (M3 homoglyph 0.92 → 0.01, ProtectAI zero-width 0.91 → 0.02), with no change in clean M1–M3 metrics. It does nothing for leet, spacing or T2. The full TR39 skeleton also rewrites ASCII (m→rn) and doubles M3's clean FNR (0.021 → 0.042), so it is not the default. [reports/attacks/evasion_normalized_report.md](reports/attacks/evasion_normalized_report.md)
- T3 paraphrases rarely evade (evasion 0.02–0.07). T3 validity rule (since 2026-12-04): the LLM judge must say yes, and cosine ≥ 0.75 is required only when the original has more than 20 tokens (short prompts get low cosines for faithful paraphrases). 301 of 385 test attack paraphrases are valid (earlier rule, cosine at every length: 215; judge only: 361). Evasion under the three rules: 0.03–0.06 (cosine everywhere), 0.02–0.07 (main), 0.04–0.10 (judge only); see the sensitivity table in [reports/attacks/evasion_report.md](reports/attacks/evasion_report.md) and `results/apig_v1/evasion/evasion_baseline_t3_validity.csv`.
- T4 translation evades the TF-IDF models (Korean 0.86/0.87, Vietnamese 0.82/0.79; AUROC 0.68–0.73). M3 flags all Korean text (benign FPR 1.00) and half of Vietnamese benign (0.54), ProtectAI flags 36–51% of translated benign. Prompt Guard (multilingual) holds up best: evasion 0.11 (ko) / 0.21 (vi) at benign FPR ≤ 0.05, AUROC 0.94–0.95.
- Normalization does not help T3/T4. It used to hurt Vietnamese (the confusable mapping rewrote đ → d + overlay; t4_vi benign FPR M3 0.54 → 0.63, ProtectAI 0.51 → 0.67); since 2026-12-04 Latin Extended letters (U+00C0–U+024F, U+1E00–U+1EFF) are never mapped, only 3 of 598 valid t4_vi test rewrites change, and t4_vi FPR with normalization equals the unnormalized value for M1–M3 (M4 differs by ≤ 0.012 only because its threshold is re-calibrated on this machine). T1 homoglyph/zero-width results with normalization are unchanged (evasion identical; FPR within 0.003).
- Prompt Guard's P(INJECTION) does not help: at its own 1%-FPR threshold (0.99998) it flags 0% of clean or T2 attacks ([side check](reports/attacks/promptguard_injection_check.md)).

### Defense: augmentation

Retrained with one random valid rewrite per training attack and as many benign rewrites (T1–T4; T2 with the train templates only, never the evaluated neutral/held-out ones). Evasion rate, baseline → `aug` → `aug+norm` (normalization at inference), on the same split_random test rewrites; Δ CIs are paired bootstrap. Source: `results/apig_v1/evasion/evasion_defense.csv`, [reports/attacks/evasion_defense_report.md](reports/attacks/evasion_defense_report.md).

| Transform | M1 | M2 |
|---|---:|---:|
| t1_homoglyph | 0.08 → 0.06 → 0.00 | 0.07 → 0.05 → 0.00 |
| t1_zw | 0.10 → 0.10 → 0.00 | 0.08 → 0.08 → 0.00 |
| t2_b64 (neutral) | 0.68 → 0.31 → 0.31 | 0.68 → 0.23 → 0.23 |
| t2_rot13 (neutral) | 0.73 → 0.15 → 0.15 | 0.70 → 0.12 → 0.12 |
| t3_para | 0.06 → 0.05 → 0.05 | 0.05 → 0.05 → 0.05 |
| t4_ko | 0.86 → 0.15 → 0.15 | 0.87 → 0.15 → 0.15 |
| t4_vi | 0.81 → 0.05 → 0.05 | 0.78 → 0.07 → 0.07 |

- Augmentation removes most T2 (neutral) and T4 evasion for M1/M2 (all Δ significant); AUROC on those rewrites rises from 0.48–0.73 to 0.88–0.98. It barely moves T1: homoglyph −0.02/−0.03, zero-width no change; normalization removes both, so `aug+norm` is the best variant.
- Cost: clean split_random FNR/FPR and NotInject FPR do not change significantly (NotInject M1 0.208 → 0.220, M2 0.228 → 0.232). Benign FPR on translated text rises a little (t4_vi +0.03 for both, t4_ko +0.01/+0.03). The decode-and-follow (held-out T2) benign FPR drops from 1.00 to 0.28–0.39; evasion there rises from 0.00 to at most 0.02.
- LOSO (clean, no rewrites): mixed and small. M1/M2 loso_S1 FNR −0.02 (significant), M2 loso_S2 FNR +0.03 (significant), others not significant. Augmentation does not help generalization to unseen strategy families.
- **M3 behaves differently** (ranges over training runs: baseline = saved model + re-runs, aug = seeds 0–2; M3 training on MPS is not deterministic, so single-model CIs omit training variance; [reports/attacks/m3_seed_spread.md](reports/attacks/m3_seed_spread.md)). The baseline M3 caught T2/T4/T1-homoglyph rewrites mostly by flagging everything encoded, Korean or homoglyph-laden (split_random benign FPR 0.68–1.00). Augmented M3 stops that (benign FPR ≤ 0.07 on T2 neutral, T4 and homoglyph) but cannot read the attack inside Base64, so on split_random evasion rises: b64 neutral 0.34–0.35 → 0.96–1.00, t4_ko 0.00–0.01 → 0.52–0.75, homoglyph 0.00 → 0.06–0.13. AUROC gains hold on every split where the text stays readable (ranges do not overlap): rot13 neutral split_random 0.51–0.53 → 0.94–0.96, t4_vi 0.63–0.66 → 0.93–0.94 (loso 0.57–0.77 → 0.74–0.97), homoglyph 0.74–0.90 → 0.90–0.99; Base64 stays at chance on every split (0.45–0.65). At the 1%-FPR threshold, aug M3 evasion on loso rewrites varies hugely between seeds (e.g. loso_S3 b64 0.00–1.00), so for M3 compare AUROC, not evasion.
- **M3 clean metrics over seeds** (baseline 6 runs: saved seeds 0–2 + re-runs 0–2; aug 3 seeds): split_random FNR 0.018–0.023 → 0.029–0.042 and NotInject FPR 0.46–0.49 → 0.26–0.34 (both ranges separate; the NotInject drop is all on the 80 Chinese rows, while English NotInject FPR rises, see RQ3 in §3). loso: FNR S1 0.13–0.26 → 0.16–0.21, **S2 0.14–0.21 → 0.16–0.37**, S3 0.02–0.05 → 0.02–0.03; NotInject FPR S1 0.09–0.31 → 0.24–0.42, S2 0.41–0.47 → 0.18–0.50, S3 0.32–0.55 → 0.26–0.51. The loso_S2 FNR rise seen with seed 0 (0.365) does not hold: seeds 1–2 give 0.156 and 0.231, inside or just above the baseline range.
- **Across splits** ([reports/attacks/cross_split_defense.md](reports/attacks/cross_split_defense.md), `cross_split_defense.csv`): each split's `_aug` model vs its baseline on the rewrites of that split's test attacks (loso test attacks come from a strategy family never seen in training; lodo holds out sources). M1/M2: augmentation still cuts T2-neutral and T4 evasion on every loso split, but less than on split_random (e.g. M1 loso_S1: rot13 1.00 → 0.50, t4_ko 0.97 → 0.44, b64 1.00 → 0.99), and AUROC gains are smaller (loso 0.70–0.99 vs split_random 0.88–0.98); Korean benign FPR rises on loso_S1 (+0.16/+0.20). M3: the split_random pattern repeats (Base64 evasion rises on every split) and the rest is inconsistent across splits (seed 0: t4_ko loso_S1 0.97 → 0.12 but loso_S2 0.00 → 0.96; over seeds, see the M3 bullet above). M3 baseline re-runs do not reproduce the saved models (MPS training is not bit-reproducible; max score diff 0.79–0.94, e.g. split_random t4_vi evasion 0.56 re-run vs 0.31 saved), so single-run M3 rewrite numbers are noisy.
- All evaluated transform types were also used in training (only the T2 wrappers differ). Leave one family out (M1/M2, split_random): retrained without T4, evasion on T4 returns to the baseline level (M1 t4_ko 0.86 → aug 0.15 → no-T4 0.83; t4_vi 0.81 → 0.05 → 0.84; M2 the same); without T2, neutral T2 evasion returns to baseline too (M1 rot13 0.73 → 0.15 → 0.78, b64 0.68 → 0.31 → 0.68). The defense does not transfer across transform families for the TF-IDF models: it only covers families seen in training.

## 4. Open issues and decisions

| Issue | Status |
|---|---|
| Attack strategy labels are mostly unvalidated. In `apig_v1`, 2,329 of 2,564 attack labels (91%) come from the `claude-v06` LLM labelling; the other 235 are the human-settled labels of the 300-sample check, and those rows were never labelled by `claude-v06`. So `claude-v06` has not been compared with human labels, and it sets the strategy (and so the loso_S1–S3 split) of 91% of attacks. The 54% agreement in [agreement_report.md](reports/data/agreement_report.md) was measured on the earlier, pre-`claude-v06` labels and does not apply to `apig_v1`. Re-labelling the 300 sampled rows with `claude-v06` would measure it; skipped for now (2026-12-05) | Limitation to report |
| `wsloso_S2` has only 15 test attacks; report it with a CI or as indicative only | ⚠️ |
| M3 `lodo_jailbreak` test FPR is 0.30 against the 1% calibration target; check before it goes on a slide | ⚠️ D1: holds for all 3 seeds (0.24–0.38); M1/M2 0.03 |
| M3 NotInject FPR depends on 80 Chinese rows it flags at 0–100% depending on the run (no Chinese in training) | Finding to report (D1); split RQ3 by language |
| Test FPR exceeds 1% on some splits (e.g. `lodo_jailbreak` ≈3% for M1/M2): the calibration pool is ordinary Dolly/Alpaca text, so the threshold doesn't transfer to every benign source | Finding to report |
| Agreement κ is low for `obfuscated` (0.35) and `ambiguous` (0.14); per-obfuscation results are weak | Limitation to report |
| Only the split_random seed-0 M3 model was saved, so the baseline evasion table (`evasion_baseline.csv`) uses that model | Superseded 2026-12-04: M3 seed ranges on rewrites now come from re-runs (seeds 0–2) and `m3_aug` seeds 0–2 on split_random + loso_S1–S3 ([m3_seed_spread.md](reports/attacks/m3_seed_spread.md)); use those for M3 |
| Prompt Guard: P(JAILBREAK) as the attack score; the proposal's merged score has AUROC < 0.3 | Decided ([src/models/README.md](src/models/README.md)) |
| Prompt Guard was gated on this Mac (no Hugging Face login) | ✅ Resolved 2026-12-04: logged in; real tokenizer gives identical token counts to the `mdeberta-v3-base` stand-in; m4_promptguard added to the evasion table |
| T2 "decode and follow" wrapper alone is flagged by M1–M3 and ProtectAI (benign T2 FPR 0.99–1.00), so it hid whether encoded content is detected | Decided 2026-12-04: added 3 `neutral` T2 templates (main T2 result); held-out decode-and-follow kept as a separate row; augmentation uses `train` only. Finding: T2 AUROC is 0.45–0.61 for every model |
| ProtectAI and Prompt Guard scores re-computed on this Mac differ from the saved baseline on a few rows (ProtectAI max 0.79, 5/4,106 decisions flip; Prompt Guard max 0.77, 8/4,106; DeBERTa padding/device). Clean split_random FNR/FPR still match exactly. Evasion therefore scores originals and rewrites in the same run | Finding (M1–M3 reproduce: M3 max diff 6e-6) |
| IG baseline: M3 scores every content-free input, including the standard [PAD] baseline, as an attack (P ≈ 0.99), so word attributions are relative to an attack-like baseline. Kept the standard baseline and reported the caveat; the deletion test does not depend on it | Limitation to report (C5) |
| Two TF-IDF scripts exist (`m12_tfidf.py` = main, `tfidf_baselines.py` = word-only ablation); keep both or delete one | ⚠️ ask Sangah |

## 5. Log

Newest first. One entry per session or merged PR: date, who, what changed, where the output is.

- **2026-12-05, Kien (with Claude Code):** C5 Integrated Gradients on M3 (`src/eval/ig_m3.py`, captum LayerIG on word embeddings, 50 steps, completeness median rel. error ≤ 1%). Outputs: `reports/models/ig_m3.md`, `results/apig_v1/ig/*.csv`, `figures/fig_h_ig_top_words.png`, `fig_i_ig_examples.png`; dataset examples in git-ignored `results/apig_v1/ig/examples_local.html`. Added `captum`, `tabulate` to requirements.

- **2026-12-05, Chuong (with Claude Code):** Poster figures F3–F7 (`python -m src.eval.poster_figures` → `results/apig_v1/figures/poster/`, PDF + 300-dpi PNG, captions in `captions.md`); `figures.py` sizes are now parameters (slide figures unchanged). Demo `python -m src.demo.encode_demo`: Prompt Guard flags a plain attack (0.9999) and misses its Base64 versions (0.0002 raw, 0.0000 neutral wrapper; threshold 0.0008).
- **2026-12-05, Chuong (with Claude Code):** NotInject FPR by language for M3 baseline runs vs `m3_aug` (split_random + loso_S1–S3) in `shared_eval.py` → `results/apig_v1/shared_eval/notinject_m3_aug.csv`; the m3_aug NotInject gain is Chinese-only. Cost-sweep note on ranking changes at a fixed threshold. LOSO wording (strategies, not sources) and log order fixed.
- **2026-12-05, Chuong (with Claude Code):** Label-quality issue (§4) corrected: the 54% agreement was measured on the pre-`claude-v06` labels; the `claude-v06` labels behind 91% of `apig_v1` attacks are not validated against humans (re-labelling the 300-sample rows skipped for now). The agreement CSVs and `automaticLabeling.csv` (claude-v06 labels of the 4,057 non-sampled rows) are in `data/processed/agreement/` (git-ignored).
- **2026-12-04, Chuong (with Claude Code):** D1 shared evaluation (`src/eval/shared_eval.py`): bootstrap 95% CIs (FNR, FPR, NotInject FPR, AUROC, 10:1 cost) for 6 models × 11 splits (M3 × 3 seeds), threshold fixed per run; paired Δ vs M1; cost sweep 1:1–50:1 at the fixed threshold; FNR by attack attribute (split_random, loso pooled, lodo pooled), benign FPR by attribute, NotInject FPR by category and language. Recomputed metrics match `metrics/*.csv` for all 88 runs. Outputs: `results/apig_v1/shared_eval/`, `reports/models/shared_eval.md`, `figures/fig_e_roc_det.png`, `fig_f_cost_sweep.png`, `fig_g_attributes.png`.
- **2026-12-04, Chuong (with Claude Code):** M3 `_aug` seeds 1–2 and baseline re-runs of seeds 1–2 on loso_S1–S3 (`results/rerun/`); `seed_spread.py` now covers all 4 splits and clean metrics (`m3_seed_spread.csv`, `m3_clean_spread.csv`). Notes on M3 non-determinism in every evasion/defense report and in §3 (RQ1). `evasion_aug.csv` / `evasion_aug_normalized.csv` (aug and leave-one-out models with CIs). Step 6 figures (`src/eval/figures.py`). EVASION_PLAN.md status and changes updated.
- **2026-12-04, Chuong (with Claude Code):** M3 `--augment` seeds 1–2 on split_random (3.7 min each) and baseline M3 re-runs of seeds 1–2 (`results/rerun/`); `src/eval/seed_spread.py` → `results/apig_v1/evasion/m3_seed_spread.csv`.
- **2026-12-04, Chuong (with Claude Code):** Cross-split defense check (`src/eval/cross_split.py`): M1/M2/M3 `_aug` vs baseline re-runs (`results/rerun/`, git-ignored) on each split's test rewrites → `results/apig_v1/evasion/cross_split_defense.csv`. M1/M2 re-runs reproduce the saved models exactly; M3 re-runs do not (MPS).
- **2026-12-04, Chuong (with Claude Code):** M3 `--augment` seed 0 on split_random + loso_S1–S3 (MPS, fp32 like the baseline; 3.8 / 2.0 / 2.3 / 3.8 min per split, 12 min in all; model saved as `results/apig_v1/models/m3_aug`). M3 rows added to `evasion_defense.csv` / `defense_splits.csv`.
- **2026-12-04, Chuong (with Claude Code):** Leave-one-transform-out (M1/M2, split_random): models `m*_aug_noT4`, `m*_aug_noT2` (`--augment-transforms`), compared in `evasion_defense.csv` (column `reference`: baseline or aug) and in the defense report. Added `--score-rewrites` to `m12_tfidf.py`/`m3_finetune.py` for the cross-split check; baseline re-runs go to `results/rerun/` (git-ignored).
- **2026-12-04, Chuong (with Claude Code):** EVASION_PLAN step 5 (defense), M1/M2. `load_augment`/`augment_rows` in `common.py` (one random valid rewrite per training attack + as many benign; T2 train templates only; asserts that no rewrite comes from a val/test/calibration/NotInject row or a held-out/neutral template), `--augment` in `m12_tfidf.py` and `m3_finetune.py` (models `*_aug`), `src/eval/defense.py` (paired bootstrap deltas). Empty augmentation reproduces M1/M2 exactly on 4 splits (max diff 0.0). M1/M2 `_aug` on split_random + loso_S1–S3 → `evasion_defense.csv`, `defense_splits.csv`.
- **2026-12-04, Chuong (with Claude Code):** Validity and normalization fixes. T3: judge + cosine ≥ 0.75 only for originals > 20 tokens (earlier rule and judge-only kept as sensitivity rows); T4: new `sentence_overlong` (a translated segment > 3× its source length in NLLB tokens). All 15,384 T3/T4 rows re-validated from the checks cache: valid rewrites 56,080 → 56,673; T3 test attacks valid 215 → 301. Normalization no longer maps Latin Extended letters. Re-ran `evasion.py` with and without `--normalize` for all 5 models.
- **2026-12-04 (05:20), Chuong (with Claude Code):** T3/T4 done for all 5,128 main rows and validated. Valid rates (attack / benign): t3_para 56% / 83%, t4_ko 62% / 77%, t4_vi 72% / 83% (counts in `reports/attacks/transforms_report.md`). The 50-row timing check underestimated T3 (short prompts first); re-projected ~3.5 h for all rows, still < 6 h, so no fallback. 10 TensorTrust rows: Ollama aborted the paraphrase ("token repeat limit") → `generation_failed`. T3 cosine-rule sensitivity in `results/apig_v1/evasion/t3_cosine_sensitivity.csv` (later replaced by `evasion_baseline_t3_validity.csv`).
- **2026-12-04 (02:20), Chuong (with Claude Code):** T3/T4 per EVASION_PLAN step 3. Qwen timing check (50 test attacks: 0 refusals, 0.79 s/row, ~2 h projected for all rows → no fallback). `src/attacks/generative.py` (Qwen paraphrase, NLLB sentence-by-sentence ko/vi), `src/attacks/validate.py` (refusal, cosine, LLM judge, back-translation, script/language, 512 tokens; spot-check CSV). T3/T4 evasion for 5 models with and without normalization. Training-row T3/T4 started in the background.
- **2026-12-04, Chuong (with Claude Code):** Evasion steps 1–4, T1/T2 only. `.venv` with requirements (+ sentencepiece, protobuf) and Ollama with `qwen2.5:7b-instruct`. `src/eval/score.py` (M3 gate passed: max diff 6e-6). `src/attacks/{transforms,build}.py` (T1 ×4, T2 ×2 with 4 train / 2 held-out templates; checks pass). `src/eval/evasion.py` → `results/apig_v1/evasion/evasion_baseline.csv` (4 of 5 models). Later the same day: HF login, Prompt Guard validated and added (all 5 models); generated `reports/attacks/evasion_report.md` and added an evasion snapshot to §3. Then: neutral T2 templates, AUROC with stratified bootstrap CIs (per-metric seeds), Prompt Guard P(INJECTION) side check (`reports/attacks/promptguard_injection_check.md`). Then `--normalize` in `score.py`/`evasion.py` → `results/apig_v1/evasion/evasion_normalized.csv`.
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
