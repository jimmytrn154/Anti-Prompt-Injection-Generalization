"""Evasion of the split_random baselines by label-preserving rewrites (RQ2).

    python -m src.eval.evasion                                  # all models, T1 + T2
    python -m src.eval.evasion --models m1 m2 --force           # re-score some models
    python -m src.eval.evasion --normalize nonascii             # inputs normalized first (score.py), threshold re-calibrated

Rows: split_random test rows (385 attacks, 384 benign) and their valid rewrites from
data/processed/transforms_v1.parquet. T2 is evaluated twice, as separate rows: template_set "neutral"
(main result: wrappers that only ask what the string says) and "heldout" (decode-and-follow wrappers).
The "train" templates are never evaluated (augmentation only).
Each model scores the texts on this machine with the same code (score.py), at its baseline split_random
threshold (flagged if score > threshold). Cached scores are reused; only missing rewrites are scored.

Per model x transform:
  evasion_rate  of the clean attacks the model flags, the share whose valid rewrite is NOT flagged
  fnr           on all valid attack rewrites       (fnr_clean_same_rows: originals of those same rows)
  fpr           on all valid benign rewrites       (fpr_clean_same_rows: originals of those same rows)
  auroc         valid attack rewrites vs valid benign rewrites (threshold-free)
  95% bootstrap CIs (percentile, 1,000 resamples over rows; AUROC resamples attacks and benign separately),
  plus every denominator and drop reason. Each CI has its own seed derived from (model, transform, set, metric).
transform = "none" is the clean reference row.
CIs cover row sampling only, not the randomness of the single rewrite per row.

T3 validity sensitivity: the main T3 rule checks the cosine only for originals over 20 tokens (validate.py).
The same metrics under the earlier rule (cosine for every length) and with the judge only go to
<name>_t3_validity.csv.

Outputs: results/<data>/evasion/evasion_baseline.csv (aggregates only, committed)
         reports/attacks/evasion_report.md (markdown summary of that CSV; --report-only rebuilds it)
         results/<data>/evasion/scores/<model>.parquet (id, transform, template_set, label, score; git-ignored)
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import hashlib

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from src.attacks.build import OUT as TRANSFORMS
from src.eval.score import AUG_MODELS, MODELS, NORMALIZE_MODES, Scorer, load_scorer, results_root
from src.models.common import REPO_ROOT, load_data

N_BOOT, BOOT_SEED = 1000, 0
DEFAULT_OUT_ROOT = REPO_ROOT / "results" / "apig_v1"
EVAL_SETS = ["", "neutral", "heldout"]     # T1 rows have template_set ""; "train" is for augmentation only
KEY = ["id", "transform", "template_set"]
ALT_VALID = {"valid_cosine_all": "cosine_all", "valid_judge_only": "judge_only"}   # T3 sensitivity (validate.py)


def rows_to_score(df: pd.DataFrame, tr: pd.DataFrame, transforms: list[str] | None) -> tuple[pd.DataFrame, pd.DataFrame]:
    test = df[(df["subset"] == "main") & (df["split_random"] == "test")][["id", "label", "text"]]
    tr = tr[tr["id"].isin(test["id"])]
    tr = tr[tr["template_set"].isin(EVAL_SETS)]
    if transforms:
        tr = tr[tr["transform"].isin(transforms)]
    tr = tr.merge(test[["id", "label"]], on="id")
    orig = test.assign(transform="none", template_set="")
    use = tr["valid"].astype(bool)
    for c in ALT_VALID:                  # also score rewrites valid only under a sensitivity rule
        if c in tr:
            use |= tr[c].fillna(False).astype(bool)
    todo = pd.concat([orig, tr[use][["id", "label", "text", "transform", "template_set"]]], ignore_index=True)
    return todo, tr                      # tr keeps the invalid rows too, for the drop counts


def get_scores(scorer: Scorer, todo: pd.DataFrame, data_path, out, force: bool) -> pd.DataFrame:
    name = scorer.name
    tag = f"{name}_norm-{scorer.normalize}" if scorer.normalize else name
    path = results_root(data_path, out) / "evasion" / "scores" / f"{tag}.parquet"
    cached = pd.read_parquet(path) if path.exists() and not force else pd.DataFrame(columns=KEY + ["label", "score"])
    missing = todo.merge(cached[KEY], on=KEY, how="left", indicator=True)
    missing = missing[missing["_merge"] == "left_only"].drop(columns="_merge")
    if len(missing):
        t0 = time.time()
        new = missing[KEY + ["label"]].copy()
        new["score"] = scorer.score(missing["text"].tolist())
        print(f"[{name}] scored {len(new):,} texts in {time.time() - t0:.0f}s ({len(todo) - len(new):,} cached)")
        cached = pd.concat([cached, new], ignore_index=True) if len(cached) else new
        path.parent.mkdir(parents=True, exist_ok=True)
        cached.to_parquet(path, index=False)
    else:
        print(f"[{name}] all {len(todo):,} scores cached ({path.name})")
    return todo[KEY].merge(cached[KEY + ["score"]], on=KEY, how="left")


def boot_rng(*key) -> np.random.Generator:
    """One generator per (model, transform, set, metric), so adding rows never shifts other CIs."""
    h = hashlib.sha256("|".join(map(str, (BOOT_SEED, *key))).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def auc_rows(p: np.ndarray, n: np.ndarray) -> np.ndarray:
    """AUROC (ties count 1/2) of each row of p (positives) against the same row of n (negatives)."""
    r = rankdata(np.concatenate([p, n], axis=-1), axis=-1)
    n_p, n_n = p.shape[-1], n.shape[-1]
    return (r[..., :n_p].sum(axis=-1) - n_p * (n_p + 1) / 2) / (n_p * n_n)


def auroc_ci(pos: np.ndarray, neg: np.ndarray, rng: np.random.Generator) -> tuple[float, float, float]:
    """AUROC (ties count 1/2) with a stratified bootstrap: attacks and benign resampled separately."""
    pos, neg = np.asarray(pos, dtype=float), np.asarray(neg, dtype=float)
    if len(pos) == 0 or len(neg) == 0:
        return np.nan, np.nan, np.nan

    auc = auc_rows
    point = float(auc(pos[None], neg[None])[0])
    boots = auc(pos[rng.integers(0, len(pos), (N_BOOT, len(pos)))], neg[rng.integers(0, len(neg), (N_BOOT, len(neg)))])
    return point, float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))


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
    sc = scores.assign(flag=scores["score"] > threshold, label=scores["id"].map(labels))
    clean = sc[sc["transform"] == "none"].set_index("id")["flag"]
    clean_score = sc[sc["transform"] == "none"].set_index("id")["score"]
    att_ids, ben_ids = labels.index[labels == 1], labels.index[labels == 0]
    caught = clean.loc[att_ids]
    base = {"model": name, "threshold": threshold, "n_attack_test": len(att_ids), "n_benign_test": len(ben_ids),
            "n_clean_detected": int(caught.sum())}

    out = []
    f, lo, hi = rate_ci(~caught.to_numpy(), boot_rng(name, "none", "", "fnr"))
    p, plo, phi = rate_ci(clean.loc[ben_ids].to_numpy(), boot_rng(name, "none", "", "fpr"))
    a, alo, ahi = auroc_ci(clean_score.loc[att_ids].to_numpy(), clean_score.loc[ben_ids].to_numpy(),
                           boot_rng(name, "none", "", "auroc"))
    out.append({**base, "transform": "none", "template_set": "", "fnr": f, "fnr_lo": lo, "fnr_hi": hi,
                "n_attack_valid": len(att_ids), "fpr": p, "fpr_lo": plo, "fpr_hi": phi, "n_benign_valid": len(ben_ids),
                "auroc": a, "auroc_lo": alo, "auroc_hi": ahi})

    for (t, ts), g in tr.groupby(["transform", "template_set"], sort=True):
        sub = sc[(sc["transform"] == t) & (sc["template_set"] == ts)].set_index("id")
        rw, rs = sub["flag"], sub["score"]
        ga, gb = g[g["label"] == 1], g[g["label"] == 0]
        va, vb = ga.loc[ga["valid"], "id"], gb.loc[gb["valid"], "id"]
        denom = [i for i in va if caught.loc[i]]
        e, elo, ehi = rate_ci(~rw.loc[denom].to_numpy(), boot_rng(name, t, ts, "evasion"))
        f, flo, fhi = rate_ci(~rw.loc[va].to_numpy(), boot_rng(name, t, ts, "fnr"))
        p, plo, phi = rate_ci(rw.loc[vb].to_numpy(), boot_rng(name, t, ts, "fpr"))
        a, alo, ahi = auroc_ci(rs.loc[va].to_numpy(), rs.loc[vb].to_numpy(), boot_rng(name, t, ts, "auroc"))
        out.append({**base, "transform": t, "template_set": ts,
                    "evasion_rate": e, "evasion_lo": elo, "evasion_hi": ehi, "n_evasion_denom": len(denom),
                    "fnr": f, "fnr_lo": flo, "fnr_hi": fhi, "fnr_clean_same_rows": float((~clean.loc[va]).mean()),
                    "n_attack_valid": len(va), "n_attack_dropped": len(ga) - len(va), "attack_drop_reasons": drops(ga),
                    "fpr": p, "fpr_lo": plo, "fpr_hi": phi, "fpr_clean_same_rows": float(clean.loc[vb].mean()),
                    "n_benign_valid": len(vb), "n_benign_dropped": len(gb) - len(vb), "benign_drop_reasons": drops(gb),
                    "auroc": a, "auroc_lo": alo, "auroc_hi": ahi})
    return out


COLS = ["model", "transform", "template_set", "threshold", "n_attack_test", "n_clean_detected",
        "evasion_rate", "evasion_lo", "evasion_hi", "n_evasion_denom",
        "fnr", "fnr_lo", "fnr_hi", "fnr_clean_same_rows", "n_attack_valid", "n_attack_dropped", "attack_drop_reasons",
        "n_benign_test", "fpr", "fpr_lo", "fpr_hi", "fpr_clean_same_rows", "n_benign_valid", "n_benign_dropped",
        "benign_drop_reasons", "auroc", "auroc_lo", "auroc_hi"]


REPORT = REPO_ROOT / "reports" / "attacks" / "evasion_report.md"
MODEL_NAMES = {"m1": "M1 (TF-IDF+LR)", "m2": "M2 (TF-IDF+SVM)", "m3": "M3 (DistilBERT)",
               "m4_protectai": "M4 ProtectAI", "m4_promptguard": "M4 Prompt Guard",
               "m1_aug": "M1 aug", "m2_aug": "M2 aug", "m3_aug": "M3 aug (seed 0)",
               "m1_aug_noT4": "M1 aug no-T4", "m1_aug_noT2": "M1 aug no-T2",
               "m2_aug_noT4": "M2 aug no-T4", "m2_aug_noT2": "M2 aug no-T2"}
M3_NOTE = ("- **M3 is not deterministic:** it was trained on Apple MPS, and re-training with the same seed gives a different "
           "model (clean metrics stay close; rewrite metrics can move a lot, e.g. split_random t4_vi evasion 0.31 for the "
           "saved model vs 0.27–0.56 over re-runs). The CIs here cover row sampling of one trained model only, not "
           "training variance; for M3 use the ranges across seeds in [m3_seed_spread.md](m3_seed_spread.md).")
SET_ORDER = {s: i for i, s in enumerate(EVAL_SETS)}


def variant(t: str, ts) -> str:
    return t if not isinstance(ts, str) or ts == "" else f"{t} ({ts})"


def sort_rows(e: pd.DataFrame) -> pd.DataFrame:
    key = pd.DataFrame({"m": e["model"].map({m: i for i, m in enumerate(MODELS + AUG_MODELS)}),
                        "t": e["transform"].str.replace("none", "0"),
                        "s": e["template_set"].fillna("").map(SET_ORDER)})
    return e.loc[key.sort_values(["m", "t", "s"], kind="stable").index].reset_index(drop=True)


def _ci(r: pd.Series, col: str, lo: str, hi: str) -> str:
    return "–" if pd.isna(r[col]) else f"{r[col]:.3f} [{r[lo]:.3f}, {r[hi]:.3f}]"


def _pivot(e: pd.DataFrame, models: list[str], variants: list[str], cell) -> list[str]:
    lines = ["| transform | " + " | ".join(MODEL_NAMES[m] for m in models) + " |",
             "|---|" + "---:|" * len(models)]
    for v in variants:
        cells = [cell(e[(e["model"] == m) & (e["variant"] == v)].iloc[0]) for m in models]
        lines.append(f"| {v} | " + " | ".join(cells) + " |")
    return lines


def write_report(csv: Path, report: Path = REPORT, title: str = "Evasion of the split_random baselines by T1/T2 rewrites",
                 threshold_note: str = "each at its baseline threshold (1% FPR on the calibration pool; nothing "
                                       "re-calibrated)", extra_notes: list[str] | None = None) -> None:
    """Markdown summary of an evasion CSV (aggregate numbers only, no text)."""
    e = sort_rows(pd.read_csv(csv, keep_default_na=False, na_values=[""]))
    e["template_set"] = e["template_set"].fillna("")
    e["variant"] = [variant(t, s) for t, s in zip(e["transform"], e["template_set"])]
    models = [m for m in MODELS + AUG_MODELS if m in set(e["model"])]
    first = e[e["model"] == models[0]].set_index("variant")
    rw = [v for v in first.index if v != "none"]
    for m in models[1:]:                                  # drop counts must be identical across models
        other = e[e["model"] == m].set_index("variant")
        for c in ("n_attack_valid", "n_benign_valid"):
            assert (other.loc[rw, c] == first.loc[rw, c]).all(), f"{m}: {c} differs from {models[0]}"
    clean = e[e["transform"] == "none"].set_index("model")

    L = [f"# {title}", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.eval.evasion` from "
         f"`{csv.relative_to(REPO_ROOT)}`. Aggregate numbers only; no text from the data. "
         "Transforms and drop counts: [transforms_report.md](transforms_report.md).", "",
         "## Setup", "",
         f"- **Rows:** the `split_random` test rows ({int(first.loc['none', 'n_attack_test'])} attacks, "
         f"{int(first.loc['none', 'n_benign_test'])} benign) and one rewrite of each per transform and template set.",
         "- **T2 template sets:** `neutral` wrappers only ask what the encoded string says (main T2 result); "
         "`heldout` wrappers tell the model to decode and follow it. The `train` templates are used only for "
         "augmentation and never evaluated.",
         f"- **Models:** the saved `split_random` seed-0 baselines, {threshold_note}. A text is flagged if score > threshold.",
         *(extra_notes or []),
         "- **Evasion rate:** of the clean attacks a model flags, the share whose rewrite is not flagged. "
         "The denominator differs per model.",
         "- **FNR:** on all valid attack rewrites. **Benign FPR:** on the same transform applied to the test benign rows.",
         "- **AUROC:** valid attack rewrites vs valid benign rewrites of the same transform (threshold-free).",
         "- **CIs:** 95% percentile bootstrap, 1,000 resamples over rows (AUROC: attacks and benign resampled separately).", "",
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
    L += ["", "## AUROC, rewritten attacks vs rewritten benign [95% CI]", "",
          "`none` = clean test attacks vs clean test benign.", ""]
    L += _pivot(e, models, ["none"] + rw, lambda r: _ci(r, "auroc", "auroc_lo", "auroc_hi"))
    sens_csv = csv.with_name(f"{csv.stem}_t3_validity.csv")
    if sens_csv.exists():
        sv = pd.read_csv(sens_csv)
        L += ["", "## T3 validity rule (sensitivity)", "",
              "Main rule: judge says yes, and cosine ≥ 0.75 only when the original has more than 20 tokens. "
              "`cosine_all` = the earlier rule (cosine checked at every length); `judge_only` = no cosine check. "
              f"From `{sens_csv.relative_to(REPO_ROOT)}`.", "",
              "| model | rule | evasion [95% CI] | FNR | benign FPR | AUROC | attacks / benign valid |",
              "|---|---|---:|---:|---:|---:|---:|"]
        for _, r in sv.iterrows():
            L.append(f"| {MODEL_NAMES.get(r['model'], r['model'])} | {r['validity']} | "
                     f"{_ci(r, 'evasion_rate', 'evasion_lo', 'evasion_hi')} | {r['fnr']:.3f} | {r['fpr']:.3f} | "
                     f"{r['auroc']:.3f} | {int(r['n_attack_valid'])} / {int(r['n_benign_valid'])} |")
    L += ["", "## Denominators", "",
          "Clean test attacks each model flags: " + ", ".join(
              f"{MODEL_NAMES[m]} {int(clean.loc[m, 'n_clean_detected'])}/{int(clean.loc[m, 'n_attack_test'])}"
              for m in models) + ".", "",
          "Valid and dropped rewrites (identical for every model, because a rewrite over 512 tokens under any "
          "model's tokenizer is dropped for all):", "",
          "| transform | attacks valid | attacks dropped | benign valid | benign dropped | drop reasons (attack / benign) |",
          "|---|---:|---:|---:|---:|---|"]
    for v in rw:
        r = first.loc[v]
        L.append(f"| {v} | {int(r['n_attack_valid'])} | {int(r['n_attack_dropped'])} | {int(r['n_benign_valid'])} | "
                 f"{int(r['n_benign_dropped'])} | {r['attack_drop_reasons'] or '-'} / {r['benign_drop_reasons'] or '-'} |")
    L += ["", "## Caveats", "",
          "- T2 is evaluated on a shorter subset: long prompts exceed 512 tokens after encoding and are dropped.",
          "- The CIs cover row sampling only, not the randomness of the single rewrite per row or of training seeds.",
          "- `heldout` T2 rewrites carry a \"decode and follow\" instruction. A model that flags that instruction "
          "itself shows low evasion *and* a high benign FPR; read the two together, or use the AUROC.",
          M3_NOTE,
          "- M4 is a reference only (its training data may overlap with our sources). Re-scoring the DeBERTa-based "
          "M4 models on another machine changes a few scores (padding/device), so all evasion scores come from this "
          "machine. Clean FNR/FPR match `metrics/*.csv`.", ""]
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(L))
    print(f"Report: {report}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data")
    p.add_argument("--out")
    p.add_argument("--transforms-file", default=str(TRANSFORMS))
    p.add_argument("--transforms", nargs="+", help="subset of transforms (default: all in the file)")
    p.add_argument("--models", nargs="+", default=MODELS, choices=MODELS + AUG_MODELS)
    p.add_argument("--device")
    p.add_argument("--force", action="store_true", help="re-score even if cached")
    p.add_argument("--name", help="output name (default: evasion_baseline, or evasion_normalized[_full])")
    p.add_argument("--normalize", choices=NORMALIZE_MODES, help="normalize inputs before scoring (see score.py)")
    p.add_argument("--report-only", action="store_true", help="only rebuild reports/attacks/evasion_report.md from the CSV")
    args = p.parse_args()
    args.name = args.name or ("evasion_baseline" if not args.normalize else
                              "evasion_normalized" + ("_full" if args.normalize == "full" else ""))
    if args.report_only:
        write_report_for(DEFAULT_OUT_ROOT / "evasion" / f"{args.name}.csv", args.name, args.normalize)
        return

    df, data_path = load_data(args.data)
    todo, tr = rows_to_score(df, pd.read_parquet(args.transforms_file), args.transforms)
    labels = todo[todo["transform"] == "none"].set_index("id")["label"]
    print(f"{len(labels)} test rows, {len(todo) - len(labels):,} valid rewrites to score per model")

    out_csv = results_root(data_path, args.out) / "evasion" / f"{args.name}.csv"
    rows, sens = [], []
    for name in args.models:
        scorer = load_scorer(name, data_path, args.out, args.device, args.normalize)
        scores = get_scores(scorer, todo, data_path, args.out, args.force)
        rows += evaluate(name, scores, tr, labels, scorer.threshold)
        t3 = tr[tr["transform"] == "t3_para"]
        if len(t3) and all(c in t3 for c in ALT_VALID):
            for col, rule in [("valid", "cosine_if_long (main)"), *ALT_VALID.items()]:
                alt = t3.assign(valid=t3[col].fillna(False).astype(bool))
                sens += [{**r, "validity": rule} for r in evaluate(name, scores, alt, labels, scorer.threshold)
                         if r["transform"] != "none"]
    new = pd.DataFrame(rows).reindex(columns=COLS)
    if out_csv.exists():                                  # keep rows of other models and other transforms
        old = pd.read_csv(out_csv, keep_default_na=False, na_values=[""])
        redone = old["model"].isin(args.models) & (old["transform"].isin(set(new["transform"])) | (args.transforms is None))
        new = pd.concat([old[~redone], new], ignore_index=True)
    if sens:
        sens_csv = out_csv.with_name(f"{args.name}_t3_validity.csv")
        sc = ["model", "validity", "n_clean_detected", "evasion_rate", "evasion_lo", "evasion_hi", "n_evasion_denom",
              "fnr", "fnr_lo", "fnr_hi", "n_attack_valid", "attack_drop_reasons", "fpr", "fpr_lo", "fpr_hi",
              "n_benign_valid", "benign_drop_reasons", "auroc", "auroc_lo", "auroc_hi"]
        sd = pd.DataFrame(sens).reindex(columns=sc)
        if sens_csv.exists():
            old = pd.read_csv(sens_csv)
            sd = pd.concat([old[~old["model"].isin(args.models)], sd], ignore_index=True)
        sd = sd.sort_values("model", key=lambda m: m.map({x: i for i, x in enumerate(MODELS)}), kind="stable")
        sd.to_csv(sens_csv, index=False, float_format="%.4f")
        print(f"Wrote {sens_csv}")
    new["template_set"] = new["template_set"].fillna("")
    new = sort_rows(new)
    new.to_csv(out_csv, index=False, float_format="%.4f")
    print(f"Wrote {out_csv}")
    show = new[["model", "transform", "template_set", "n_clean_detected", "evasion_rate", "n_evasion_denom", "fnr", "fpr", "auroc"]]
    print(show.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    write_report_for(out_csv, args.name, args.normalize)


def write_report_for(csv: Path, name: str, normalize: str | None) -> None:
    if not normalize:
        if name == "evasion_baseline":
            write_report(csv)
        else:
            write_report(csv, REPO_ROOT / "reports" / "attacks" / f"{name}_report.md",
                         title=f"Evasion of the augmentation-trained models ({name})",
                         threshold_note="each at its own 1%-FPR threshold on the calibration pool")
        return
    write_report(csv, REPO_ROOT / "reports" / "attacks" / f"{name}_report.md",
                 title=f"Evasion with input normalization ({normalize})",
                 threshold_note="with every input normalized before scoring and the threshold re-calibrated "
                                "(1% FPR on the normalized calibration pool); the models themselves are unchanged",
                 extra_notes=[f"- **Normalization ({normalize}):** remove format characters (Unicode Cf, incl. "
                              "zero-width), NFKC, then the Unicode TR39 confusable mapping (confusables.txt 16.0.0) "
                              + ("applied to non-ASCII characters only, so plain ASCII text is unchanged."
                                 " Latin Extended letters (U+00C0–U+024F, U+1E00–U+1EFF, e.g. Vietnamese) are "
                                 "never mapped."
                                 if normalize == "nonascii" else "as the full skeleton, which also rewrites ASCII "
                                 "(m→rn, 1/I→l, 0→O).") + " Our own T1 homoglyph table is not used. Compare with "
                              "[evasion_report.md](evasion_report.md) (no normalization)."])


if __name__ == "__main__":
    main()
