"""Run-to-run spread of M3 rewrite results on split_random: baseline runs vs augmented runs.

    python -m src.eval.seed_spread

Runs (each scores the split_random test rows and their valid rewrites with its own model and its own 1%-FPR
threshold from that run's calibration scores):
  baseline  saved     the saved baseline model (results/apig_v1/evasion/scores/m3.parquet, as in evasion_baseline.csv)
            seed k    re-runs in results/rerun/ (training --score-rewrites); MPS training is not bit-reproducible,
                      so the seed-0 re-run differs from the saved model
  aug       seed k    results/apig_v1 m3_aug runs
Per run x transform: evasion rate, FNR, benign FPR, AUROC (point values). Summary: mean, sd, min, max per group.
Outputs (aggregates only): results/apig_v1/evasion/m3_seed_spread.csv, reports/attacks/m3_seed_spread.md
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from src.eval.evasion import auc_rows, variant
from src.models.common import REPO_ROOT, threshold_at_fpr

ROOT = REPO_ROOT / "results" / "apig_v1"
RERUN = REPO_ROOT / "results" / "rerun" / "apig_v1"
REPORT = REPO_ROOT / "reports" / "attacks" / "m3_seed_spread.md"
SPLIT = "split_random"


def runs():
    """(group, run, clean test frame [id,label,score], rewrites [id,transform,template_set,label,score], threshold)."""
    p = pd.read_parquet(ROOT / "preds" / "m3" / f"{SPLIT}_seed0.parquet")
    s = pd.read_parquet(ROOT / "evasion" / "scores" / "m3.parquet")
    s["template_set"] = s["template_set"].fillna("")
    yield ("baseline", "saved", p[p["role"] == "test"], s[s["transform"].str.startswith("t")],
           threshold_at_fpr(p.loc[p["role"] == "calibration", "score"].to_numpy()))
    for group, root, model in (("baseline", RERUN, "m3"), ("aug", ROOT, "m3_aug")):
        for k in range(3):
            pp = root / "preds" / model / f"{SPLIT}_seed{k}.parquet"
            rp = root / "evasion" / "split_scores" / model / f"{SPLIT}_seed{k}.parquet"
            if pp.exists() and rp.exists():
                p, r = pd.read_parquet(pp), pd.read_parquet(rp)
                r["template_set"] = r["template_set"].fillna("")
                yield (group, f"seed {k}", p[p["role"] == "test"], r,
                       threshold_at_fpr(p.loc[p["role"] == "calibration", "score"].to_numpy()))


def main() -> None:
    out = []
    for group, run, clean, rw, t in runs():
        caught = clean.set_index("id")["score"] > t
        for (tr, ts), g in rw.groupby(["transform", "template_set"], sort=True):
            if ts == "train":
                continue
            att, ben = g[g["label"] == 1], g[g["label"] == 0]
            c = caught.loc[att["id"]].to_numpy()
            flag = att["score"].to_numpy() > t
            out.append({"group": group, "run": run, "transform": tr, "template_set": ts, "threshold": t,
                        "evasion": float((c & ~flag).sum() / c.sum()), "n_evasion_denom": int(c.sum()),
                        "fnr": float((~flag).mean()), "fpr": float((ben["score"].to_numpy() > t).mean()),
                        "auroc": float(auc_rows(att["score"].to_numpy()[None], ben["score"].to_numpy()[None])[0]),
                        "n_attack": len(att), "n_benign": len(ben)})
    res = pd.DataFrame(out)
    csv = ROOT / "evasion" / "m3_seed_spread.csv"
    res.to_csv(csv, index=False, float_format="%.4f")
    print(f"Wrote {csv}")

    res["v"] = [variant(a, b) for a, b in zip(res["transform"], res["template_set"])]
    L = ["# M3 run-to-run spread on split_random rewrites", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.eval.seed_spread` from "
         f"`{csv.relative_to(REPO_ROOT)}`. Aggregate numbers only.", "",
         "- **baseline:** the saved baseline model plus re-runs of seeds 0–2 (same recipe; Apple MPS training is not "
         "bit-reproducible, so the seed-0 re-run is a different model). **aug:** `m3_aug` seeds 0–2.",
         "- Each run uses its own threshold (1% FPR on its calibration scores). Cells: mean (min–max) over runs.", "",
         "Runs: " + ", ".join(f"{g} {r}" for g, r in res[["group", "run"]].drop_duplicates().itertuples(index=False))
         + ".", ""]
    for metric in ("evasion", "fpr", "auroc"):
        L += [f"## {metric}", "", "| transform | baseline mean (min–max) | aug mean (min–max) |", "|---|---:|---:|"]
        for v in res["v"].unique():
            cells = []
            for grp in ("baseline", "aug"):
                x = res[(res["v"] == v) & (res["group"] == grp)][metric]
                cells.append(f"{x.mean():.3f} ({x.min():.3f}–{x.max():.3f})" if len(x) else "–")
            L.append(f"| {v} | " + " | ".join(cells) + " |")
        L.append("")
    REPORT.write_text("\n".join(L))
    print(f"Report: {REPORT}")
    print(res.pivot_table(index="v", columns=["group", "run"], values="evasion").round(3).to_string())


if __name__ == "__main__":
    main()
