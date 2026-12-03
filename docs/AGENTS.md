# Instructions for AI coding agents

Read this before doing anything in this repository. It applies to every contributor's agent (Claude Code, Codex, Cursor, Copilot, …).

## 1. Read first

1. [PROGRESS.md](../PROGRESS.md): what is done, who owns what, open issues. **Source of truth for status.**
2. [README.md](../README.md): project goal, research questions, splits, metrics.
3. The guide for the area you touch: [data/SCHEMA.md](../data/SCHEMA.md) (data), [docs/labeling_guidelines.md](labeling_guidelines.md) (labels), [src/models/README.md](../src/models/README.md) (models, output format).
4. [IE30601_Proposal_Group7.pdf](../IE30601_Proposal_Group7.pdf) for the original plan. Deviations agreed since are marked **(changed)** in the README.

## 2. Always update PROGRESS.md

At the end of every session that changes code, data, results or decisions:

1. Update the row(s) in **§1 Status board**: status key (✅ 🔄 ⏳ ⚠️) and the output path.
2. Add one line at the top of **§5 Log**: `- **YYYY-MM-DD, <person> (with <agent>):** what changed; where the output is.`
3. If you produced new metrics, update **§3 Results snapshot** from `results/apig_v1/summary.csv`, never from memory or console output you did not save.
4. Add new problems or decisions to **§4 Open issues**; mark resolved ones instead of deleting them.
5. Change **Last updated**.

Keep edits short and factual. Do not rewrite other people's entries.

## 3. Rules

- **Never commit data or model files.** Datasets, prediction files and weights are git-ignored (licences: Alpaca is CC BY-NC, Dolly CC BY-SA). Only count-only reports and metric CSVs go into git. Never put dataset text into a report.
- **Never invent numbers.** Every result must come from a file in `results/` or `reports/`. If something wasn't run, write "not run".
- **Never report anything computed on `apig_v1_FAKE.parquet`** (random labels, for testing code only).
- **Don't create splits.** Use the split columns in `apig_v1.parquet` (`split_random`, `loso_*`, `wsloso_*`, `lodo_*`). Calibration and NotInject rows are never used for training.
- **One operating point:** threshold at 1% FPR on the calibration pool (`src/models/common.py`). Report FNR and FPR together.
- **Augmentation (defense) is applied to training rows only.** A test attack's rewrite must never reach training.
- Keep the output layout from `src/models/common.py`: `results/<data stem>/{metrics,preds/<model>,models}/`. New evaluation code should read predictions from `preds/` instead of re-scoring.
- Use the terms from the proposal: LOSO (not LOFO); indirect injection is out of scope; NotInject is test-only.
- Ask the owner (see PROGRESS.md) before replacing or deleting their results or scripts.
- Work on a branch, not `main`; open a PR.

## 4. Paths and commands

Default paths (all git-ignored except metrics and summary):

```
data/processed/apig_v1.parquet
results/apig_v1/metrics/<model>.csv      results/apig_v1/summary.csv
results/apig_v1/preds/<model>/<split>_seed<k>.parquet
results/apig_v1/models/
```

Run everything from the repo root as modules, e.g. `python -m src.models.m12_tfidf`, then `python -m src.models.summarize`. Environment setup: [SETUP.md](../SETUP.md).
