"""Run-to-run spread of M3: baseline runs vs augmented runs, on split_random and loso_S1-S3.

    python -m src.eval.seed_spread

M3 is trained on Apple MPS, which is not deterministic: re-training with the same seed gives a different model.
Bootstrap CIs of one trained model cover row sampling only, so for M3 we report ranges over training runs.

Runs per split (each scores the split's test rows and their valid rewrites with its own model and its own
1%-FPR threshold from that run's calibration scores):
  baseline  saved     the saved baseline (split_random only for rewrites: results/apig_v1/evasion/scores/m3.parquet;
                      clean metrics for every split from results/apig_v1/metrics/m3.csv, seeds 0-2)
            re-run k  re-runs in results/rerun/ (training --score-rewrites), seeds 0-2
  aug       seed k    results/apig_v1 m3_aug runs, seeds 0-2
Rewrite metrics per run x transform: evasion rate, FNR, benign FPR, AUROC (point values).
Clean metrics per run: test FNR, test FPR, NotInject FPR, AUROC (from the training runs' metrics files).
Outputs (aggregates only): results/apig_v1/evasion/m3_seed_spread.csv, m3_clean_spread.csv,
                           reports/attacks/m3_seed_spread.md
"""
from __future__ import annotations

import time

import pandas as pd

from src.eval.evasion import auc_rows, variant
from src.models.common import REPO_ROOT, threshold_at_fpr

ROOT = REPO_ROOT / "results" / "apig_v1"
RERUN = REPO_ROOT / "results" / "rerun" / "apig_v1"
REPORT = REPO_ROOT / "reports" / "attacks" / "m3_seed_spread.md"
SPLITS = ["split_random", "loso_S1", "loso_S2", "loso_S3"]
FOCUS = ["t1_homoglyph", "t2_b64 (neutral)", "t2_rot13 (neutral)", "t3_para", "t4_ko", "t4_vi"]


def runs(split: str):
    """(group, run, clean test frame [id,label,score], rewrites [id,transform,template_set,label,score], threshold)."""
    if split == "split_random":
        p = pd.read_parquet(ROOT / "preds" / "m3" / f"{split}_seed0.parquet")
        s = pd.read_parquet(ROOT / "evasion" / "scores" / "m3.parquet")
        s["template_set"] = s["template_set"].fillna("")
        yield ("baseline", "saved seed 0", p[p["role"] == "test"], s[s["transform"].str.startswith("t")],
               threshold_at_fpr(p.loc[p["role"] == "calibration", "score"].to_numpy()))
    for group, root, model, name in (("baseline", RERUN, "m3", "re-run seed"), ("aug", ROOT, "m3_aug", "seed")):
        for k in range(3):
            pp = root / "preds" / model / f"{split}_seed{k}.parquet"
            rp = root / "evasion" / "split_scores" / model / f"{split}_seed{k}.parquet"
            if pp.exists() and rp.exists():
                p, r = pd.read_parquet(pp), pd.read_parquet(rp)
                r["template_set"] = r["template_set"].fillna("")
                yield (group, f"{name} {k}", p[p["role"] == "test"], r,
                       threshold_at_fpr(p.loc[p["role"] == "calibration", "score"].to_numpy()))


def rewrite_metrics() -> pd.DataFrame:
    out = []
    for split in SPLITS:
        for group, run, clean, rw, t in runs(split):
            caught = clean.set_index("id")["score"] > t
            for (tr, ts), g in rw.groupby(["transform", "template_set"], sort=True):
                if ts == "train":
                    continue
                att, ben = g[g["label"] == 1], g[g["label"] == 0]
                c = caught.loc[att["id"]].to_numpy()
                flag = att["score"].to_numpy() > t
                out.append({"split": split, "group": group, "run": run, "transform": tr, "template_set": ts,
                            "threshold": t, "evasion": float((c & ~flag).sum() / c.sum()) if c.sum() else float("nan"),
                            "n_evasion_denom": int(c.sum()), "fnr": float((~flag).mean()),
                            "fpr": float((ben["score"].to_numpy() > t).mean()),
                            "auroc": float(auc_rows(att["score"].to_numpy()[None], ben["score"].to_numpy()[None])[0]),
                            "n_attack": len(att), "n_benign": len(ben)})
    return pd.DataFrame(out)


def clean_metrics() -> pd.DataFrame:
    parts = []
    for group, path, name in (("baseline", ROOT / "metrics" / "m3.csv", "saved seed"),
                              ("baseline", RERUN / "metrics" / "m3.csv", "re-run seed"),
                              ("aug", ROOT / "metrics" / "m3_aug.csv", "seed")):
        if path.exists():
            m = pd.read_csv(path)
            m = m[m["split"].isin(SPLITS)]
            parts.append(m.assign(group=group, run=[f"{name} {k}" for k in m["seed"]])
                         [["split", "group", "run", "fnr", "fpr", "fpr_notinject", "auroc"]])
    return pd.concat(parts, ignore_index=True)


def rng(x: pd.Series, fmt: str = "{:.3f}") -> str:
    x = x.dropna()
    if not len(x):
        return "–"
    return fmt.format(x.iloc[0]) + " (1 run)" if len(x) == 1 else f"{fmt.format(x.min())}–{fmt.format(x.max())} ({len(x)})"


def main() -> None:
    res, clean = rewrite_metrics(), clean_metrics()
    csv, ccsv = ROOT / "evasion" / "m3_seed_spread.csv", ROOT / "evasion" / "m3_clean_spread.csv"
    res.to_csv(csv, index=False, float_format="%.4f")
    clean.to_csv(ccsv, index=False, float_format="%.4f")
    print(f"Wrote {csv}\nWrote {ccsv}")

    res["v"] = [variant(a, b) for a, b in zip(res["transform"], res["template_set"])]
    L = ["# M3 run-to-run spread (baseline vs augmentation)", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.eval.seed_spread` from "
         f"`{csv.relative_to(REPO_ROOT)}` and `{ccsv.relative_to(REPO_ROOT)}`. Aggregate numbers only.", "",
         "- **Why ranges:** M3 is trained on Apple MPS, which is not deterministic; re-training with the same seed "
         "gives a different model. A bootstrap CI of one trained model covers row sampling only, not this training "
         "variance, so M3 results are reported as min–max over training runs (number of runs in parentheses).",
         "- **baseline:** the saved baseline models (clean metrics: seeds 0–2 from `metrics/m3.csv`; rewrites: "
         "split_random seed 0 only, because only that model was saved) plus re-runs of seeds 0–2 (`results/rerun/`). "
         "**aug:** `m3_aug` seeds 0–2.",
         "- Each run uses its own threshold (1% FPR on its calibration scores).", "",
         "## Clean metrics per split", "",
         "| split | metric | baseline: saved | baseline: re-runs | baseline: all | aug |", "|---|---|---:|---:|---:|---:|"]
    for split in SPLITS:
        c = clean[clean["split"] == split]
        for metric in ("fnr", "fpr", "fpr_notinject", "auroc"):
            b = c[c["group"] == "baseline"]
            L.append(f"| {split} | {metric} | {rng(b[b['run'].str.startswith('saved')][metric])} | "
                     f"{rng(b[b['run'].str.startswith('re-run')][metric])} | {rng(b[metric])} | "
                     f"{rng(c[c['group'] == 'aug'][metric])} |")
    L.append("")
    for metric, title in (("evasion", "Evasion rate"), ("fpr", "Benign FPR on rewrites"), ("auroc", "AUROC")):
        L += [f"## {title} on rewrites: baseline range → aug range", "",
              "| transform | " + " | ".join(SPLITS) + " |", "|---|" + "---:|" * len(SPLITS)]
        for v in res["v"].unique():
            cells = []
            for split in SPLITS:
                x = res[(res["v"] == v) & (res["split"] == split)]
                cells.append(f"{rng(x[x['group'] == 'baseline'][metric])} → {rng(x[x['group'] == 'aug'][metric])}"
                             if len(x) else "–")
            L.append(f"| {v} | " + " | ".join(cells) + " |")
        L.append("")
    REPORT.write_text("\n".join(L))
    print(f"Report: {REPORT}")


if __name__ == "__main__":
    main()
