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
         results/<data>/evasion/scores/<model>.parquet (id, transform, template_set, label, score; git-ignored)
"""
from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from src.attacks.build import OUT as TRANSFORMS
from src.eval.score import MODELS, load_scorer, results_root
from src.models.common import load_data

N_BOOT, BOOT_SEED = 1000, 0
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
    args = p.parse_args()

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


if __name__ == "__main__":
    main()
