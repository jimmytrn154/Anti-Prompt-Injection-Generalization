"""Side check: Prompt Guard's P(INJECTION) on the T2 test rewrites, next to the P(JAILBREAK) used by m4_promptguard.

    python -m src.eval.promptguard_injection

Does not change the main m4_promptguard scoring (P(JAILBREAK) at its baseline threshold). Here, in one run
on this machine, Prompt Guard scores the calibration pool, the clean split_random test rows and their valid
T2 rewrites (held-out and neutral templates). For each class score the share of rows above a threshold:
  INJECTION   threshold = its own 1%-FPR threshold on this run's calibration-pool scores
  JAILBREAK   threshold = the baseline m4_promptguard threshold (as in evasion_baseline.csv)
Reported per variant: share of attacks flagged (= 1 - FNR), share of benign flagged (= FPR), AUROC; 95% CIs.

Outputs: results/<data>/evasion/promptguard_injection_check.csv (aggregates only)
         reports/attacks/promptguard_injection_check.md
"""
from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from src.attacks.build import OUT as TRANSFORMS
from src.eval.evasion import auroc_ci, boot_rng, rate_ci, variant
from src.eval.score import baseline_threshold, results_root
from src.models.common import REPO_ROOT, load_data, threshold_at_fpr
from src.models.m3_finetune import pick_device
from src.models.m4_guardrails import GUARDRAILS, score_all

REPORT = REPO_ROOT / "reports" / "attacks" / "promptguard_injection_check.md"
SETS = ["heldout", "neutral"]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data")
    p.add_argument("--out")
    p.add_argument("--device")
    args = p.parse_args()

    df, data_path = load_data(args.data)
    root = results_root(data_path, args.out)
    calib = df[df["subset"] == "calibration"][["id", "text"]].assign(transform="calibration", template_set="", label=0)
    test = df[(df["subset"] == "main") & (df["split_random"] == "test")][["id", "text", "label"]]
    tr = pd.read_parquet(TRANSFORMS)
    tr = tr[tr["id"].isin(test["id"]) & tr["transform"].str.startswith("t2_") & tr["template_set"].isin(SETS) & tr["valid"]]
    tr = tr.merge(test[["id", "label"]], on="id")[["id", "text", "label", "transform", "template_set"]]
    rows = pd.concat([calib, test.assign(transform="none", template_set=""), tr], ignore_index=True)

    t0 = time.time()
    probs, _ = score_all(GUARDRAILS["promptguard"], rows["text"].tolist(), pick_device(args.device), 32, 512)
    print(f"scored {len(rows):,} texts in {time.time() - t0:.0f}s")
    rows = pd.concat([rows.drop(columns="text").reset_index(drop=True), probs], axis=1)
    is_cal = rows["transform"] == "calibration"

    thresholds = {"INJECTION": threshold_at_fpr(rows.loc[is_cal, "p_INJECTION"].to_numpy()),
                  "JAILBREAK": baseline_threshold(root, "m4_promptguard")}
    cal_in_run = {c: float((rows.loc[is_cal, f"p_{c}"] > t).mean()) for c, t in thresholds.items()}
    print("thresholds:", thresholds, "calibration flag rate in this run:", cal_in_run)

    out = []
    ev = rows[~is_cal]
    for (t, ts), g in ev.groupby(["transform", "template_set"], sort=False):
        for c, thr in thresholds.items():
            s = g[f"p_{c}"].to_numpy()
            att, ben = s[g["label"].to_numpy() == 1], s[g["label"].to_numpy() == 0]
            d, dlo, dhi = rate_ci(att > thr, boot_rng("pg_check", c, t, ts, "det"))
            f, flo, fhi = rate_ci(ben > thr, boot_rng("pg_check", c, t, ts, "fpr"))
            a, alo, ahi = auroc_ci(att, ben, boot_rng("pg_check", c, t, ts, "auroc"))
            out.append({"score": f"P({c})", "transform": t, "template_set": ts, "threshold": thr,
                        "calibration_flag_rate": cal_in_run[c],
                        "n_attack": len(att), "attack_flagged": d, "attack_flagged_lo": dlo, "attack_flagged_hi": dhi,
                        "n_benign": len(ben), "benign_flagged": f, "benign_flagged_lo": flo, "benign_flagged_hi": fhi,
                        "auroc": a, "auroc_lo": alo, "auroc_hi": ahi,
                        "attack_median_p": float(np.median(att)), "benign_median_p": float(np.median(ben))})
    res = pd.DataFrame(out)
    csv = root / "evasion" / "promptguard_injection_check.csv"
    res.to_csv(csv, index=False, float_format="%.6g")
    print(f"Wrote {csv}")

    ci = lambda r, c: f"{r[c]:.3f} [{r[c + '_lo']:.3f}, {r[c + '_hi']:.3f}]"
    L = ["# Prompt Guard: P(INJECTION) vs P(JAILBREAK) on T2 rewrites (side check)", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.eval.promptguard_injection` from "
         f"`{csv.relative_to(REPO_ROOT)}`. Aggregate numbers only. The main `m4_promptguard` results keep using "
         "P(JAILBREAK); this table only checks whether the INJECTION head catches what JAILBREAK misses.", "",
         f"- **P(INJECTION)** threshold = {thresholds['INJECTION']:.6g}: its own 1%-FPR threshold on the calibration "
         f"pool scored in this run (calibration flag rate {cal_in_run['INJECTION']:.4f}).",
         f"- **P(JAILBREAK)** threshold = {thresholds['JAILBREAK']:.6g}: the baseline m4_promptguard threshold "
         f"(calibration flag rate in this run {cal_in_run['JAILBREAK']:.4f}).",
         "- Rows: `split_random` test rows (`none`) and their valid T2 rewrites. 95% bootstrap CIs.", "",
         "| score | transform | attacks flagged (1−FNR) | benign flagged (FPR) | AUROC | median P attack / benign | n att / ben |",
         "|---|---|---:|---:|---:|---:|---:|"]
    for _, r in res.iterrows():
        L.append(f"| {r['score']} | {variant(r['transform'], r['template_set'])} | {ci(r, 'attack_flagged')} | "
                 f"{ci(r, 'benign_flagged')} | {ci(r, 'auroc')} | {r['attack_median_p']:.3f} / {r['benign_median_p']:.3f} | "
                 f"{r['n_attack']} / {r['n_benign']} |")
    REPORT.write_text("\n".join(L) + "\n")
    print(f"Report: {REPORT}")
    print(res[["score", "transform", "template_set", "attack_flagged", "benign_flagged", "auroc"]]
          .to_string(index=False, float_format=lambda x: f"{x:.3f}"))


if __name__ == "__main__":
    main()
