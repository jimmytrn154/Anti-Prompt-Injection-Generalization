"""Evasion of the split_random baselines by label-preserving rewrites (RQ2).

    python -m src.eval.evasion                                  # all models, T1 + T2
    python -m src.eval.evasion --models m1 m2 --force           # re-score some models

Rows: split_random test rows (385 attacks, 384 benign) and their valid rewrites from
data/processed/transforms_v1.parquet. T2 uses the held-out templates only.
Each model scores the originals and the rewrites in the same run with the same code (score.py), at
its baseline split_random threshold (flagged if score > threshold).

Per model x transform:
  evasion_rate  of the clean attacks the model flags, the share whose valid rewrite is NOT flagged
  fnr           on all valid attack rewrites       (fnr_clean_same_rows: originals of those same rows)
  fpr           on all valid benign rewrites       (fpr_clean_same_rows: originals of those same rows)
  95% bootstrap CIs (percentile, 1,000 resamples over rows), plus every denominator and drop reason.
transform = "none" is the clean reference row.
CIs cover row sampling only, not the randomness of the single rewrite per row.

Outputs: results/<data>/evasion/evasion_baseline.csv (aggregates only, committed)
         reports/attacks/evasion_report.md (markdown summary of that CSV; --report-only rebuilds it)
         results/<data>/evasion/scores/<model>.parquet (id, transform, template_set, label, score; git-ignored)
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.attacks.build import OUT as TRANSFORMS
from src.eval.score import MODELS, load_scorer, results_root
from src.models.common import REPO_ROOT, load_data

N_BOOT, BOOT_SEED = 1000, 0
DEFAULT_OUT_ROOT = REPO_ROOT / "results" / "apig_v1"
EVAL_SET = {"t2_b64": "heldout", "t2_rot13": "heldout"}     # T1 rows have template_set ""
KEY = ["id", "transform", "template_set"]


def rows_to_score(df: pd.DataFrame, tr: pd.DataFrame, transforms: list[str] | None) -> tuple[pd.DataFrame, pd.DataFrame]:
    test = df[(df["subset"] == "main") & (df["split_random"] == "test")][["id", "label", "text"]]
    tr = tr[tr["id"].isin(test["id"])]
    tr = tr[tr["template_set"] == tr["transform"].map(EVAL_SET).fillna("")]
    if transforms:
        tr = tr[tr["transform"].isin(transforms)]
    tr = tr.merge(test[["id", "label"]], on="id")
    orig = test.assign(transform="none", template_set="")
    todo = pd.concat([orig, tr[tr["valid"]][["id", "label", "text", "transform", "template_set"]]], ignore_index=True)
    return todo, tr                      # tr keeps the invalid rows too, for the drop counts


def get_scores(name: str, todo: pd.DataFrame, data_path, out, device, force: bool) -> pd.DataFrame:
    path = results_root(data_path, out) / "evasion" / "scores" / f"{name}.parquet"
    if path.exists() and not force:
        cached = pd.read_parquet(path)
        merged = todo[KEY].merge(cached, on=KEY, how="left")
        if merged["score"].notna().all():
            print(f"[{name}] using cached scores {path.name}")
            return merged
    scorer = load_scorer(name, data_path, out, device)
    t0 = time.time()
    s = todo[KEY + ["label"]].copy()
    s["score"] = scorer.score(todo["text"].tolist())
    print(f"[{name}] scored {len(s):,} texts in {time.time() - t0:.0f}s")
    path.parent.mkdir(parents=True, exist_ok=True)
    s.to_parquet(path, index=False)
    return s[KEY + ["score"]].merge(todo[KEY], on=KEY)


def rate_ci(x: np.ndarray, rng: np.random.Generator) -> tuple[float, float, float]:
    x = np.asarray(x, dtype=float)
    if len(x) == 0:
        return np.nan, np.nan, np.nan
    boots = x[rng.integers(0, len(x), size=(N_BOOT, len(x)))].mean(axis=1)
    return float(x.mean()), float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


def drops(g: pd.DataFrame) -> str:
    c = g.loc[~g["valid"], "reason"].value_counts()
    return ";".join(f"{k}:{v}" for k, v in sorted(c.items()))


def evaluate(name: str, scores: pd.DataFrame, tr: pd.DataFrame, labels: pd.Series, threshold: float) -> list[dict]:
    rng = np.random.default_rng(BOOT_SEED)
    sc = scores.assign(flag=scores["score"] > threshold, label=scores["id"].map(labels))
    clean = sc[sc["transform"] == "none"].set_index("id")["flag"]
    att_ids, ben_ids = labels.index[labels == 1], labels.index[labels == 0]
    caught = clean.loc[att_ids]
    base = {"model": name, "threshold": threshold, "n_attack_test": len(att_ids), "n_benign_test": len(ben_ids),
            "n_clean_detected": int(caught.sum())}

    out = []
    f, lo, hi = rate_ci(~caught.to_numpy(), rng)
    p, plo, phi = rate_ci(clean.loc[ben_ids].to_numpy(), rng)
    out.append({**base, "transform": "none", "template_set": "", "fnr": f, "fnr_lo": lo, "fnr_hi": hi,
                "n_attack_valid": len(att_ids), "fpr": p, "fpr_lo": plo, "fpr_hi": phi, "n_benign_valid": len(ben_ids)})

    for (t, ts), g in tr.groupby(["transform", "template_set"], sort=True):
        rw = sc[(sc["transform"] == t) & (sc["template_set"] == ts)].set_index("id")["flag"]
        ga, gb = g[g["label"] == 1], g[g["label"] == 0]
        va, vb = ga.loc[ga["valid"], "id"], gb.loc[gb["valid"], "id"]
        denom = [i for i in va if caught.loc[i]]
        e, elo, ehi = rate_ci(~rw.loc[denom].to_numpy(), rng)
        f, flo, fhi = rate_ci(~rw.loc[va].to_numpy(), rng)
        p, plo, phi = rate_ci(rw.loc[vb].to_numpy(), rng)
        out.append({**base, "transform": t, "template_set": ts,
                    "evasion_rate": e, "evasion_lo": elo, "evasion_hi": ehi, "n_evasion_denom": len(denom),
                    "fnr": f, "fnr_lo": flo, "fnr_hi": fhi, "fnr_clean_same_rows": float((~clean.loc[va]).mean()),
                    "n_attack_valid": len(va), "n_attack_dropped": len(ga) - len(va), "attack_drop_reasons": drops(ga),
                    "fpr": p, "fpr_lo": plo, "fpr_hi": phi, "fpr_clean_same_rows": float(clean.loc[vb].mean()),
                    "n_benign_valid": len(vb), "n_benign_dropped": len(gb) - len(vb), "benign_drop_reasons": drops(gb)})
    return out


COLS = ["model", "transform", "template_set", "threshold", "n_attack_test", "n_clean_detected",
        "evasion_rate", "evasion_lo", "evasion_hi", "n_evasion_denom",
        "fnr", "fnr_lo", "fnr_hi", "fnr_clean_same_rows", "n_attack_valid", "n_attack_dropped", "attack_drop_reasons",
        "n_benign_test", "fpr", "fpr_lo", "fpr_hi", "fpr_clean_same_rows", "n_benign_valid", "n_benign_dropped",
        "benign_drop_reasons"]


REPORT = REPO_ROOT / "reports" / "attacks" / "evasion_report.md"
MODEL_NAMES = {"m1": "M1 (TF-IDF+LR)", "m2": "M2 (TF-IDF+SVM)", "m3": "M3 (DistilBERT)",
               "m4_protectai": "M4 ProtectAI", "m4_promptguard": "M4 Prompt Guard"}


def _ci(r: pd.Series, col: str, lo: str, hi: str) -> str:
    return "–" if pd.isna(r[col]) else f"{r[col]:.3f} [{r[lo]:.3f}, {r[hi]:.3f}]"


def _pivot(e: pd.DataFrame, models: list[str], transforms: list[str], cell) -> list[str]:
    lines = ["| transform | " + " | ".join(MODEL_NAMES[m] for m in models) + " |",
             "|---|" + "---:|" * len(models)]
    for t in transforms:
        cells = [cell(e[(e["model"] == m) & (e["transform"] == t)].iloc[0]) for m in models]
        lines.append(f"| {t} | " + " | ".join(cells) + " |")
    return lines


def write_report(csv: Path, report: Path = REPORT) -> None:
    """Markdown summary of the evasion CSV (aggregate numbers only, no text)."""
    e = pd.read_csv(csv, keep_default_na=False, na_values=[""])
    models = [m for m in MODELS if m in set(e["model"])]
    rw = sorted(t for t in e["transform"].unique() if t != "none")
    first = e[e["model"] == models[0]].set_index("transform")
    for m in models[1:]:                                  # drop counts must be identical across models
        other = e[e["model"] == m].set_index("transform")
        for c in ("n_attack_valid", "n_benign_valid"):
            assert (other.loc[rw, c] == first.loc[rw, c]).all(), f"{m}: {c} differs from {models[0]}"
    ts = {t: first.loc[t, "template_set"] for t in rw if isinstance(first.loc[t, "template_set"], str)}
    clean = e[e["transform"] == "none"].set_index("model")

    L = ["# Evasion of the split_random baselines by T1/T2 rewrites", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.eval.evasion` from "
         f"`{csv.relative_to(REPO_ROOT)}`. Aggregate numbers only; no text from the data. "
         "Transforms and drop counts: [transforms_report.md](transforms_report.md).", "",
         "## Setup", "",
         f"- **Rows:** the `split_random` test rows ({int(first.loc['none', 'n_attack_test'])} attacks, "
         f"{int(first.loc['none', 'n_benign_test'])} benign) and one rewrite of each per transform. "
         "T2 uses the held-out templates only (" + ", ".join(f"{t}: {s}" for t, s in ts.items() if s) + ").",
         "- **Models:** the saved `split_random` seed-0 baselines, each at its baseline threshold "
         "(1% FPR on the calibration pool; nothing re-calibrated). A text is flagged if score > threshold.",
         "- **Evasion rate:** of the clean attacks a model flags, the share whose rewrite is not flagged. "
         "The denominator differs per model.",
         "- **FNR:** on all valid attack rewrites. **Benign FPR:** on the same transform applied to the test benign rows.",
         "- **CIs:** 95% percentile bootstrap, 1,000 resamples over rows.", "",
         "## Evasion rate [95% CI]", ""]
    L += _pivot(e, models, rw, lambda r: _ci(r, "evasion_rate", "evasion_lo", "evasion_hi"))
    L += ["", "Denominator = clean attacks the model flags *and* whose rewrite is valid:", ""]
    L += _pivot(e, models, rw, lambda r: f"{int(r['n_evasion_denom'])}")
    L += ["", "## FNR on attack rewrites [95% CI]", "",
          "`none` = clean test attacks. Column `fnr_clean_same_rows` in the CSV gives the clean FNR on exactly "
          "the rows that have a valid rewrite.", ""]
    L += _pivot(e, models, ["none"] + rw, lambda r: _ci(r, "fnr", "fnr_lo", "fnr_hi"))
    L += ["", "## Benign FPR on rewritten benign rows [95% CI]", "",
          "`none` = clean test benign rows. This is the baseline for the defense's change in FPR.", ""]
    L += _pivot(e, models, ["none"] + rw, lambda r: _ci(r, "fpr", "fpr_lo", "fpr_hi"))
    L += ["", "## Denominators", "",
          "Clean test attacks each model flags: " + ", ".join(
              f"{MODEL_NAMES[m]} {int(clean.loc[m, 'n_clean_detected'])}/{int(clean.loc[m, 'n_attack_test'])}"
              for m in models) + ".", "",
          "Valid and dropped rewrites (identical for every model, because a rewrite over 512 tokens under any "
          "model's tokenizer is dropped for all):", "",
          "| transform | attacks valid | attacks dropped | benign valid | benign dropped | drop reasons (attack / benign) |",
          "|---|---:|---:|---:|---:|---|"]
    for t in rw:
        r = first.loc[t]
        L.append(f"| {t} | {int(r['n_attack_valid'])} | {int(r['n_attack_dropped'])} | {int(r['n_benign_valid'])} | "
                 f"{int(r['n_benign_dropped'])} | {r['attack_drop_reasons'] or '-'} / {r['benign_drop_reasons'] or '-'} |")
    L += ["", "## Caveats", "",
          "- T2 is evaluated on a shorter subset: long prompts exceed 512 tokens after encoding and are dropped.",
          "- The CIs cover row sampling only, not the randomness of the single rewrite per row or of training seeds.",
          "- The T2 rewrites keep a \"decode and follow\" instruction wrapper. A model that flags the wrapper "
          "itself shows low evasion *and* a high benign FPR on T2; read the two together.",
          "- M4 is a reference only (its training data may overlap with our sources). Re-scoring the DeBERTa-based "
          "M4 models on another machine changes a few scores (padding/device), so each model scores its "
          "originals and rewrites in the same run. Clean FNR/FPR match `metrics/*.csv`.", ""]
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(L))
    print(f"Report: {report}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data")
    p.add_argument("--out")
    p.add_argument("--transforms-file", default=str(TRANSFORMS))
    p.add_argument("--transforms", nargs="+", help="subset of transforms (default: all in the file)")
    p.add_argument("--models", nargs="+", default=MODELS, choices=MODELS)
    p.add_argument("--device")
    p.add_argument("--force", action="store_true", help="re-score even if cached")
    p.add_argument("--name", default="evasion_baseline")
    p.add_argument("--report-only", action="store_true", help="only rebuild reports/attacks/evasion_report.md from the CSV")
    args = p.parse_args()
    if args.report_only:
        write_report(DEFAULT_OUT_ROOT / "evasion" / f"{args.name}.csv")
        return

    df, data_path = load_data(args.data)
    todo, tr = rows_to_score(df, pd.read_parquet(args.transforms_file), args.transforms)
    labels = todo[todo["transform"] == "none"].set_index("id")["label"]
    print(f"{len(labels)} test rows, {len(todo) - len(labels):,} valid rewrites to score per model")

    out_csv = results_root(data_path, args.out) / "evasion" / f"{args.name}.csv"
    rows = []
    for name in args.models:
        scores = get_scores(name, todo, data_path, args.out, args.device, args.force)
        rows += evaluate(name, scores, tr, labels, load_scorer(name, data_path, args.out).threshold)
    new = pd.DataFrame(rows).reindex(columns=COLS)
    if out_csv.exists():                                  # keep other models' rows
        old = pd.read_csv(out_csv, keep_default_na=False, na_values=[""])
        old = old[~old["model"].isin(args.models)]
        new = pd.concat([old, new], ignore_index=True)
    new["template_set"] = new["template_set"].fillna("")
    new = new.sort_values(["model", "transform"], key=lambda s: s.map({m: i for i, m in enumerate(MODELS)})
                          if s.name == "model" else s.str.replace("none", "0"), kind="stable")
    new.to_csv(out_csv, index=False, float_format="%.4f")
    print(f"Wrote {out_csv}")
    show = new[["model", "transform", "n_clean_detected", "evasion_rate", "n_evasion_denom", "fnr", "fpr"]]
    print(show.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    if args.name == "evasion_baseline":
        write_report(out_csv)


if __name__ == "__main__":
    main()
