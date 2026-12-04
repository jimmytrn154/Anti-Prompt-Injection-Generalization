"""Cross-split check of the augmentation defense: evasion on the test rewrites of every split (RQ2 x RQ1).

    python -m src.eval.cross_split                      # m1, m2, m3 where both score sets exist

For each split (split_random, loso_S1-S3) the baseline and the _aug model trained on that split score the valid
rewrites of that split's test rows (training option --score-rewrites; files evasion/split_scores/<model>/).
Baseline scores come from re-runs in results/rerun/ (M1/M2 re-runs reproduce the saved predictions exactly;
for M3 the reproduction is checked and reported). Each model uses its own split threshold (1% FPR on the
calibration pool, from that run's predictions) and its own clean test flags for the evasion denominator.

Metrics per model x split x transform (paired bootstrap, as in defense.py): evasion rate, FNR, benign FPR,
AUROC. Outputs (aggregates only): results/<data>/evasion/cross_split_defense.csv, a section in
reports/attacks/evasion_defense_report.md is not touched; the report is reports/attacks/cross_split_defense.md.
"""
from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from src.eval.defense import paired_auroc, paired_evasion, paired_rate
from src.eval.evasion import boot_rng, variant
from src.models.common import REPO_ROOT, threshold_at_fpr

ROOT = REPO_ROOT / "results" / "apig_v1"
RERUN = REPO_ROOT / "results" / "rerun" / "apig_v1"
SPLITS = ["split_random", "loso_S1", "loso_S2", "loso_S3"]
REPORT = REPO_ROOT / "reports" / "attacks" / "cross_split_defense.md"
FOCUS = [("t2_b64", "neutral"), ("t2_rot13", "neutral"), ("t4_ko", ""), ("t4_vi", "")]


def load(root, model: str, split: str):
    preds = root / "preds" / model / f"{split}_seed0.parquet"
    rw = root / "evasion" / "split_scores" / model / f"{split}_seed0.parquet"
    if not (preds.exists() and rw.exists()):
        return None
    p, r = pd.read_parquet(preds), pd.read_parquet(rw)
    t = threshold_at_fpr(p.loc[p["role"] == "calibration", "score"].to_numpy())
    return p[p["role"] == "test"], r.assign(template_set=r["template_set"].fillna("")), t


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--models", nargs="+", default=["m1", "m2", "m3"])
    args = p.parse_args()
    out, checks = [], []
    for m in args.models:
        for split in SPLITS:
            b, a = load(RERUN, m, split), load(ROOT, f"{m}_aug", split)
            if b is None or a is None:
                print(f"skip {m} {split}: missing scores")
                continue
            (pb, rb, tb), (pa, ra, ta) = b, a
            saved = pd.read_parquet(ROOT / "preds" / m / f"{split}_seed0.parquet")
            saved = saved[saved["role"] == "test"].merge(pb, on=["id", "role", "label"], suffixes=("_saved", "_rerun"))
            checks.append({"model": m, "split": split, "max_abs_diff": float((saved["score_saved"] - saved["score_rerun"]).abs().max()),
                           "decision_flips": int(((saved["score_saved"] > threshold_at_fpr(
                               pd.read_parquet(ROOT / "preds" / m / f"{split}_seed0.parquet").query("role == 'calibration'")["score"].to_numpy()))
                               != (saved["score_rerun"] > tb)).sum())})
            cb = pb.set_index("id")["score"] > tb
            ca = pa.set_index("id")["score"] > ta
            key = ["id", "transform", "template_set"]
            s = rb.merge(ra, on=key + ["label"], suffixes=("_b", "_a"))
            assert len(s) == len(rb) == len(ra), f"{m} {split}: rewrite rows differ"
            for (t, ts), g in s.groupby(["transform", "template_set"], sort=True):
                att, ben = g[g["label"] == 1], g[g["label"] == 0]
                k = ("cross", m, split, t, ts)
                base = {"model": m, "split": split, "transform": t, "template_set": ts,
                        "threshold_baseline": tb, "threshold_defended": ta}
                for metric, r in [
                    ("evasion", paired_evasion(cb.loc[att["id"]].to_numpy(), att["score_b"].to_numpy() > tb,
                                               ca.loc[att["id"]].to_numpy(), att["score_a"].to_numpy() > ta,
                                               boot_rng(*k, "evasion"))),
                    ("fnr", paired_rate(att["score_b"] <= tb, att["score_a"] <= ta, boot_rng(*k, "fnr"))),
                    ("fpr", paired_rate(ben["score_b"] > tb, ben["score_a"] > ta, boot_rng(*k, "fpr"))),
                    ("auroc", paired_auroc(att["score_b"], ben["score_b"], att["score_a"], ben["score_a"],
                                           boot_rng(*k, "auroc")))]:
                    out.append({**base, "metric": metric, **r})
    res = pd.DataFrame(out)
    res["significant"] = (res["delta_lo"] > 0) | (res["delta_hi"] < 0)
    cols = ["model", "split", "transform", "template_set", "metric", "n", "n_denom_baseline", "n_denom_defended",
            "baseline", "defended", "delta", "delta_lo", "delta_hi", "significant", "threshold_baseline",
            "threshold_defended"]
    csv = ROOT / "evasion" / "cross_split_defense.csv"
    res.reindex(columns=cols).to_csv(csv, index=False, float_format="%.4f")
    chk = pd.DataFrame(checks)
    print(chk.to_string(index=False))
    print(f"Wrote {csv}")
    write_report(res, chk, csv)


def write_report(res: pd.DataFrame, chk: pd.DataFrame, csv) -> None:
    res = res.assign(v=[variant(t, s) for t, s in zip(res["transform"], res["template_set"])])

    def cell(r):
        star = "**" if r["significant"] else ""
        return f"{r['baseline']:.3f} → {r['defended']:.3f} ({star}{r['delta']:+.3f}{star})"
    L = ["# Augmentation defense across splits (T2 neutral, T4)", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.eval.cross_split` from "
         f"`{csv.relative_to(REPO_ROOT)}`. Aggregate numbers only.", "",
         "- For each split, the baseline and the `_aug` model trained on that split score the valid rewrites of that "
         "split's test rows. Thresholds: each model's own 1%-FPR threshold for that split. loso test sets hold "
         "attacks from a source (strategy family) never seen in training; the rewrites of those attacks were "
         "never used for augmentation.",
         "- Cells: baseline → `aug` (Δ); **bold** Δ = 95% paired-bootstrap CI excludes 0. Full CIs, FNR and FPR "
         "in the CSV.",
         "- Baselines are re-runs (scores of the rewrites were not saved by the original runs). Re-run vs saved "
         "clean test scores: " + "; ".join(f"{r.model} {r.split} max diff {r.max_abs_diff:.1e}, {r.decision_flips} flips"
                                           for r in chk.itertuples()) + ".",
         *(["- **M3 is not deterministic:** training on Apple MPS is not bit-reproducible, so the re-run is another "
             "draw of the same recipe and seed, and its rewrite results can differ a lot from the saved model's "
             "(`evasion_defense.csv`). The M3 rows below compare one seed-0 re-run with one seed-0 `m3_aug` run; their "
             "paired CIs cover row sampling only, not training variance. Ranges over seeds 0–2 for every split are in "
             "[m3_seed_spread.md](m3_seed_spread.md); use those for M3."] if (chk["max_abs_diff"] > 1e-3).any() else []),
         ""]
    for metric, title in [("evasion", "Evasion rate"), ("auroc", "AUROC (rewritten attacks vs rewritten benign)"),
                          ("fpr", "Benign FPR on rewrites")]:
        L += [f"## {title}", "", "| model | split | " + " | ".join(variant(t, s) for t, s in FOCUS) + " |",
              "|---|---|" + "---:|" * len(FOCUS)]
        for (m, split), g in res[res["metric"] == metric].groupby(["model", "split"], sort=False):
            cells = []
            for t, s in FOCUS:
                r = g[g["v"] == variant(t, s)]
                cells.append(cell(r.iloc[0]) if len(r) and pd.notna(r.iloc[0]["delta"]) else "–")
            L.append(f"| {m} | {split} | " + " | ".join(cells) + " |")
        L.append("")
    n = res[(res["metric"] == "evasion")].groupby(["model", "split"])["n_denom_baseline"].min()
    L += ["Smallest evasion denominator per model × split (clean-detected attacks with a valid rewrite): "
          + ", ".join(f"{m} {s} {int(v)}" for (m, s), v in n.items() if pd.notna(v)) + ".", ""]
    REPORT.write_text("\n".join(L))
    print(f"Report: {REPORT}")


if __name__ == "__main__":
    main()
