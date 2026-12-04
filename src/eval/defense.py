"""Augmentation defense (RQ2): baseline vs defended models, with paired-bootstrap deltas.

    python -m src.eval.defense                    # every base model whose <base>_aug exists (m1, m2, m3)
    python -m src.eval.defense --models m1 m2

Variants of each base model (m1, m2, m3), all compared with the unnormalized baseline:
  aug        <base>_aug: retrained with augment_rows() (common.py), its own 1%-FPR threshold
  norm       <base> with input normalization (score.py, "nonascii"), threshold re-calibrated
  aug+norm   <base>_aug with input normalization, threshold re-calibrated
Rows: the same split_random test rows and valid rewrites as evasion.py (T2: neutral and heldout templates;
the train templates used for augmentation are never evaluated), plus NotInject (benign over-defense set).

Every delta (variant - baseline) uses a paired bootstrap: 1,000 resamples of row ids, the same ids for
both models, CI = 2.5/97.5 percentiles of the per-resample difference; "significant" if it excludes 0.
  evasion   resample valid attack rewrites; each model's evasion = not flagged / its own clean detections
  fnr       resample valid attack rewrites (transform "none": clean test attacks)
  fpr       resample valid benign rewrites (transform "none": clean test benign; "notinject": NotInject)
  auroc     resample attacks and benign separately

Leave-one-transform-out (models <base>_aug_noT4 / _aug_noT2, if trained): compared with the baseline
(reference "baseline") and with the full-augmentation model (reference "aug"), same paired bootstrap.

Also, from the training runs' prediction files (no re-scoring), per split (split_random, loso_S1-S3):
the change in test FNR, test FPR, NotInject FPR and AUROC between <base> and <base>_aug, same paired bootstrap.

Outputs (aggregates only): results/<data>/evasion/evasion_defense.csv, results/<data>/evasion/defense_splits.csv,
                           reports/attacks/evasion_defense_report.md
"""
from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from src.attacks.build import OUT as TRANSFORMS
from src.eval.evasion import N_BOOT, auc_rows, boot_rng, get_scores, rows_to_score, variant
from src.eval.score import load_scorer, results_root
from src.models.common import REPO_ROOT, load_data, threshold_at_fpr

VARIANTS = [("aug", "_aug", None), ("norm", "", "nonascii"), ("aug+norm", "_aug", "nonascii")]
# leave-one-transform-out (if trained): augmentation without that family; held-out family -> transforms tested on
LOTO = {"aug_noT4": ("_aug_noT4", ("t4_ko", "t4_vi")), "aug_noT2": ("_aug_noT2", ("t2_b64", "t2_rot13"))}
SPLITS = ["split_random", "loso_S1", "loso_S2", "loso_S3"]
REPORT = REPO_ROOT / "reports" / "attacks" / "evasion_defense_report.md"
NAMES = {"m1": "M1 (TF-IDF+LR)", "m2": "M2 (TF-IDF+SVM)", "m3": "M3 (DistilBERT)"}


def pct(x: np.ndarray) -> tuple[float, float]:
    return float(np.percentile(x, 2.5)), float(np.percentile(x, 97.5))


def paired_rate(a: np.ndarray, b: np.ndarray, rng) -> dict:
    """a, b: 0/1 per row for baseline and variant (same rows)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) == 0:
        return {"n": 0}
    idx = rng.integers(0, len(a), (N_BOOT, len(a)))
    lo, hi = pct(b[idx].mean(1) - a[idx].mean(1))
    return {"n": len(a), "baseline": a.mean(), "defended": b.mean(), "delta": b.mean() - a.mean(),
            "delta_lo": lo, "delta_hi": hi}


def paired_evasion(ca, ra, cb, rb, rng) -> dict:
    """c*: clean attack flagged, r*: rewrite flagged; evasion = (c & ~r).sum() / c.sum(), per model."""
    ca, ra, cb, rb = (np.asarray(x, bool) for x in (ca, ra, cb, rb))
    if len(ca) == 0 or ca.sum() == 0 or cb.sum() == 0:
        return {"n": len(ca)}
    ea, eb = (ca & ~ra), (cb & ~rb)
    idx = rng.integers(0, len(ca), (N_BOOT, len(ca)))
    with np.errstate(invalid="ignore", divide="ignore"):
        d = eb[idx].sum(1) / cb[idx].sum(1) - ea[idx].sum(1) / ca[idx].sum(1)
    lo, hi = pct(d[np.isfinite(d)])
    va, vb = ea.sum() / ca.sum(), eb.sum() / cb.sum()
    return {"n": len(ca), "n_denom_baseline": int(ca.sum()), "n_denom_defended": int(cb.sum()),
            "baseline": va, "defended": vb, "delta": vb - va, "delta_lo": lo, "delta_hi": hi}


def paired_auroc(pa, na, pb, nb, rng) -> dict:
    """p*/n*: attack/benign scores of baseline (a) and variant (b) on the same rows."""
    pa, na, pb, nb = (np.asarray(x, float) for x in (pa, na, pb, nb))
    if len(pa) == 0 or len(na) == 0:
        return {"n": 0}
    ip, ineg = rng.integers(0, len(pa), (N_BOOT, len(pa))), rng.integers(0, len(na), (N_BOOT, len(na)))
    d = auc_rows(pb[ip], nb[ineg]) - auc_rows(pa[ip], na[ineg])
    a, b = float(auc_rows(pa[None], na[None])[0]), float(auc_rows(pb[None], nb[None])[0])
    lo, hi = pct(d)
    return {"n": len(pa) + len(na), "baseline": a, "defended": b, "delta": b - a, "delta_lo": lo, "delta_hi": hi}


def compare(base: str, var: str, sb: pd.DataFrame, sv: pd.DataFrame, tb: float, tv: float,
            tr: pd.DataFrame, labels: pd.Series) -> list[dict]:
    """sb/sv: scores (id, transform, template_set, score) of baseline/variant on the same rows."""
    key = ["id", "transform", "template_set"]
    s = sb.merge(sv, on=key, suffixes=("_b", "_v"))
    s["fb"], s["fv"] = s["score_b"] > tb, s["score_v"] > tv
    clean = s[s["transform"] == "none"].set_index("id")
    att, ben = labels.index[labels == 1], labels.index[labels == 0]
    out = []

    def add(t, ts, metric, r):
        out.append({"model": base, "variant": var, "transform": t, "template_set": ts, "metric": metric,
                    "threshold_baseline": tb, "threshold_defended": tv, **r})

    k = (base, var, "none", "")
    add("none", "", "fnr", paired_rate(~clean.loc[att, "fb"], ~clean.loc[att, "fv"], boot_rng(*k, "fnr")))
    add("none", "", "fpr", paired_rate(clean.loc[ben, "fb"], clean.loc[ben, "fv"], boot_rng(*k, "fpr")))
    add("none", "", "auroc", paired_auroc(clean.loc[att, "score_b"], clean.loc[ben, "score_b"],
                                          clean.loc[att, "score_v"], clean.loc[ben, "score_v"], boot_rng(*k, "auroc")))
    ni = s[s["transform"] == "notinject"]
    add("notinject", "", "fpr", paired_rate(ni["fb"], ni["fv"], boot_rng(base, var, "notinject", "", "fpr")))

    for (t, ts), g in tr.groupby(["transform", "template_set"], sort=True):
        sub = s[(s["transform"] == t) & (s["template_set"] == ts)].set_index("id")
        va = [i for i in g.loc[g["valid"] & (g["label"] == 1), "id"]]
        vb = [i for i in g.loc[g["valid"] & (g["label"] == 0), "id"]]
        k = (base, var, t, ts)
        add(t, ts, "evasion", paired_evasion(clean.loc[va, "fb"], sub.loc[va, "fb"], clean.loc[va, "fv"],
                                             sub.loc[va, "fv"], boot_rng(*k, "evasion")))
        add(t, ts, "fnr", paired_rate(~sub.loc[va, "fb"], ~sub.loc[va, "fv"], boot_rng(*k, "fnr")))
        add(t, ts, "fpr", paired_rate(sub.loc[vb, "fb"], sub.loc[vb, "fv"], boot_rng(*k, "fpr")))
        add(t, ts, "auroc", paired_auroc(sub.loc[va, "score_b"], sub.loc[vb, "score_b"], sub.loc[va, "score_v"],
                                         sub.loc[vb, "score_v"], boot_rng(*k, "auroc")))
    return out


def split_deltas(root, base: str) -> list[dict]:
    """Change in clean metrics per split, from the training runs' prediction files (seed 0)."""
    out = []
    for split in SPLITS:
        pb, pv = (root / "preds" / m / f"{split}_seed0.parquet" for m in (base, base + "_aug"))
        if not (pb.exists() and pv.exists()):
            continue
        a, b = pd.read_parquet(pb), pd.read_parquet(pv)
        s = a.merge(b, on=["id", "role", "label"], suffixes=("_b", "_v"))
        assert len(s) == len(a) == len(b), f"{base} {split}: prediction rows differ"
        th = {}
        for c in ("b", "v"):
            cal = s.loc[s["role"] == "calibration", f"score_{c}"].to_numpy()
            th[c] = threshold_at_fpr(cal)
            s[f"f{c}"] = s[f"score_{c}"] > th[c]
        test, ni = s[s["role"] == "test"], s[s["role"] == "notinject"]
        ta, tb_ = test[test["label"] == 1], test[test["label"] == 0]
        k = (base, "aug", split)
        for metric, r in [("fnr", paired_rate(~ta["fb"], ~ta["fv"], boot_rng(*k, "fnr"))),
                          ("fpr", paired_rate(tb_["fb"], tb_["fv"], boot_rng(*k, "fpr"))),
                          ("fpr_notinject", paired_rate(ni["fb"], ni["fv"], boot_rng(*k, "fpr_ni"))),
                          ("auroc", paired_auroc(ta["score_b"], tb_["score_b"], ta["score_v"], tb_["score_v"],
                                                 boot_rng(*k, "auroc")))]:
            out.append({"model": base, "variant": "aug", "split": split, "metric": metric,
                        "threshold_baseline": th["b"], "threshold_defended": th["v"], **r})
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data")
    p.add_argument("--out")
    p.add_argument("--models", nargs="+", default=["m1", "m2", "m3"], choices=["m1", "m2", "m3"])
    p.add_argument("--device")
    args = p.parse_args()

    df, data_path = load_data(args.data)
    root = results_root(data_path, args.out)
    todo, tr = rows_to_score(df, pd.read_parquet(TRANSFORMS), None)
    tr = tr.assign(valid=tr["valid"].astype(bool))
    ni = df[df["subset"] == "notinject"][["id", "label", "text"]].assign(transform="notinject", template_set="")
    todo = pd.concat([todo, ni], ignore_index=True)
    labels = todo[todo["transform"] == "none"].set_index("id")["label"]
    models = [m for m in args.models if (root / "preds" / f"{m}_aug" / "split_random_seed0.parquet").exists()]
    print(f"Models with an _aug run: {models}; {len(todo):,} texts per scorer")

    rows, splits = [], []
    for base in models:
        sb = load_scorer(base, data_path, args.out, args.device)
        score_b = get_scores(sb, todo, data_path, args.out, False)
        for var, suffix, norm in VARIANTS:
            sv = load_scorer(base + suffix, data_path, args.out, args.device, norm)
            score_v = get_scores(sv, todo, data_path, args.out, False)
            rows += [{**r, "reference": "baseline"}
                     for r in compare(base, var, score_b, score_v, sb.threshold, sv.threshold, tr, labels)]
            if var == "aug":
                sa, score_a = sv, score_v
        for var, (suffix, _) in LOTO.items():
            if not (root / "preds" / f"{base}{suffix}" / "split_random_seed0.parquet").exists():
                continue
            sl = load_scorer(base + suffix, data_path, args.out, args.device)
            score_l = get_scores(sl, todo, data_path, args.out, False)
            rows += [{**r, "reference": "baseline"}
                     for r in compare(base, var, score_b, score_l, sb.threshold, sl.threshold, tr, labels)]
            rows += [{**r, "variant": var, "reference": "aug"}
                     for r in compare(base, var + "_vs_aug", score_a, score_l, sa.threshold, sl.threshold, tr, labels)]
        splits += split_deltas(root, base)

    cols = ["model", "variant", "reference", "transform", "template_set", "metric", "n", "n_denom_baseline", "n_denom_defended",
            "baseline", "defended", "delta", "delta_lo", "delta_hi", "significant",
            "threshold_baseline", "threshold_defended"]
    res = pd.DataFrame(rows)
    res["significant"] = (res["delta_lo"] > 0) | (res["delta_hi"] < 0)
    csv = root / "evasion" / "evasion_defense.csv"
    res = merge_old(csv, res.reindex(columns=cols), models)
    res.to_csv(csv, index=False, float_format="%.4f")
    sp = pd.DataFrame(splits)
    sp["significant"] = (sp["delta_lo"] > 0) | (sp["delta_hi"] < 0)
    sp_csv = root / "evasion" / "defense_splits.csv"
    sp = merge_old(sp_csv, sp, models)
    sp.to_csv(sp_csv, index=False, float_format="%.4f")
    print(f"Wrote {csv}\nWrote {sp_csv}")
    write_report(csv, sp_csv)


def merge_old(path, new: pd.DataFrame, models: list[str]) -> pd.DataFrame:
    if path.exists():
        old = pd.read_csv(path, keep_default_na=False, na_values=[""])
        new = pd.concat([old[~old["model"].isin(models)], new], ignore_index=True)
    if "template_set" in new:
        new["template_set"] = new["template_set"].fillna("")
    return new.sort_values("model", kind="stable").reset_index(drop=True)


def write_report(csv, sp_csv) -> None:
    d = pd.read_csv(csv, keep_default_na=False, na_values=[""])
    d["template_set"] = d["template_set"].fillna("")
    loto = d[d["variant"].isin(LOTO)]
    d = d[(d["reference"] == "baseline") & ~d["variant"].isin(LOTO)]
    sp = pd.read_csv(sp_csv)
    d["v"] = [variant(t, s) for t, s in zip(d["transform"], d["template_set"])]
    vars_ = [v for v, _, _ in VARIANTS]

    def cell(r):
        if r is None or pd.isna(r.get("delta")):
            return "–"
        star = "**" if r["significant"] else ""
        return f"{r['defended']:.3f} ({star}{r['delta']:+.3f}{star} [{r['delta_lo']:+.3f}, {r['delta_hi']:+.3f}])"

    L = ["# Augmentation defense: evasion and FPR before/after", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.eval.defense` from "
         f"`{csv.relative_to(REPO_ROOT)}` and `{sp_csv.relative_to(REPO_ROOT)}`. Aggregate numbers only.", "",
         "- **Variants** (each compared with the unnormalized baseline model): `aug` = retrained on training rows "
         "plus one random valid rewrite per training attack and as many benign rewrites (T1–T4, T2 train templates "
         "only), own 1%-FPR threshold; `norm` = baseline with input normalization (nonascii, Latin Extended kept), "
         "threshold re-calibrated; `aug+norm` = both.",
         "- **Rows:** the split_random test rows and their valid rewrites (T2 evaluated on neutral and held-out "
         "templates, never on the augmentation templates); NotInject for over-defense.",
         "- **Cells:** defended value (Δ vs baseline [95% paired-bootstrap CI of Δ]); **bold** Δ = CI excludes 0.",
         "- **M3 is not deterministic** (trained on Apple MPS; re-training with the same seed gives a different model). "
         "Its rows below compare one baseline model with one `m3_aug` model (seed 0), and the paired CIs cover row "
         "sampling only, not training variance. Ranges over training runs (baseline: saved model + re-runs; aug: "
         "seeds 0–2) are in the M3 section at the end and in [m3_seed_spread.md](m3_seed_spread.md); use those for M3.", ""]
    for m in d["model"].unique():
        sub = d[d["model"] == m]
        for metric, title in [("evasion", "Evasion rate"), ("fpr", "Benign FPR"), ("auroc", "AUROC"), ("fnr", "FNR")]:
            s = sub[sub["metric"] == metric]
            vs = [v for v in s["v"].unique()]
            if not vs:
                continue
            L += [f"## {NAMES.get(m, m)}: {title}", "",
                  "| transform | baseline | " + " | ".join(vars_) + " |", "|---|---:|" + "---:|" * len(vars_)]
            for v in vs:
                r = {x: s[(s["v"] == v) & (s["variant"] == x)] for x in vars_}
                b = next((x.iloc[0]["baseline"] for x in r.values() if len(x)), np.nan)
                L.append(f"| {v} | {b:.3f} | " + " | ".join(cell(x.iloc[0]) if len(x) else "–" for x in r.values())
                         + " |")
            L.append("")
    if len(sp):
        L += ["## Clean metrics per split, baseline vs `aug` (from the training runs)", "",
              "| model | split | FNR | FPR (test benign) | FPR (NotInject) | AUROC |", "|---|---|---:|---:|---:|---:|"]
        for (m, split), g in sp.groupby(["model", "split"], sort=False):
            g = g.set_index("metric")

            def c(k):
                r = g.loc[k]
                star = "**" if r["significant"] else ""
                return f"{r['baseline']:.3f} → {r['defended']:.3f} ({star}{r['delta']:+.3f}{star})"
            L.append(f"| {m} | {split} | {c('fnr')} | {c('fpr')} | {c('fpr_notinject')} | {c('auroc')} |")
        L.append("")
    if len(loto):
        loto = loto.assign(v=[variant(t, s) for t, s in zip(loto["transform"], loto["template_set"])])
        L += ["## Leave one transform family out (M1/M2, split_random)", "",
              "Retrained with augmentation from every family except the one tested. Evasion rate on the held-out "
              "family: baseline, full augmentation (`aug`), leave-one-out, and Δ leave-one-out vs `aug` "
              "[95% paired-bootstrap CI]. **Bold** = CI excludes 0.", "",
              "| model | left out | transform | metric | baseline | aug | leave-one-out | Δ vs aug [CI] |",
              "|---|---|---|---|---:|---:|---:|---:|"]
        for (m, var), g in loto.groupby(["model", "variant"], sort=False):
            for metric in ("evasion", "auroc"):
                for v in [x for x in g["v"].unique() if x.startswith(LOTO[var][1])]:
                    rb = g[(g["v"] == v) & (g["metric"] == metric) & (g["reference"] == "baseline")].iloc[0]
                    ra = g[(g["v"] == v) & (g["metric"] == metric) & (g["reference"] == "aug")].iloc[0]
                    star = "**" if ra["significant"] else ""
                    L.append(f"| {m} | {var.removeprefix('aug_no')} | {v} | {metric} | {rb['baseline']:.3f} | "
                             f"{ra['baseline']:.3f} | {ra['defended']:.3f} | {star}{ra['delta']:+.3f}{star} "
                             f"[{ra['delta_lo']:+.3f}, {ra['delta_hi']:+.3f}] |")
        L.append("")
    spread = csv.with_name("m3_seed_spread.csv")
    if spread.exists():
        r = pd.read_csv(spread, keep_default_na=False, na_values=[""])
        r = r[r["split"] == "split_random"].assign(template_set=lambda x: x["template_set"].fillna(""))
        r["v"] = [variant(t, s_) for t, s_ in zip(r["transform"], r["template_set"])]
        runs = r.groupby("group")["run"].nunique().to_dict()
        L += ["## M3 over training runs (split_random): baseline range → aug range", "",
              f"min–max over {runs.get('baseline', 0)} baseline runs and {runs.get('aug', 0)} aug runs, each at its "
              "own threshold. aug+norm exists for seed 0 only (table above).", "",
              "| transform | evasion | benign FPR | AUROC |", "|---|---:|---:|---:|"]
        for v in r["v"].unique():
            g = r[r["v"] == v]
            cells = []
            for metric in ("evasion", "fpr", "auroc"):
                b_, a_ = g[g["group"] == "baseline"][metric], g[g["group"] == "aug"][metric]
                cells.append(f"{b_.min():.2f}–{b_.max():.2f} → {a_.min():.2f}–{a_.max():.2f}")
            L.append(f"| {v} | " + " | ".join(cells) + " |")
        L.append("")
    REPORT.write_text("\n".join(L))
    print(f"Report: {REPORT}")


if __name__ == "__main__":
    main()
