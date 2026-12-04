"""Shared helpers for all detectors (M1-M4): data loading, splits, threshold, metrics, saving.

Every model is evaluated the same way:
  * train/val/test rows come from one split column (e.g. `loso_S2`);
  * the threshold is the one giving 1% FPR on the benign calibration pool (`subset == "calibration"`);
  * the same threshold is applied to the split's test rows and to NotInject (RQ3).

Outputs (one folder per data file, so FAKE results never mix with real ones):
  results/<data stem>/preds/<model>/<split>_seed<k>.parquet   id, role, label, score  (no text)
  results/<data stem>/metrics/<model>.csv                     one row per (split, seed)
"""
from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score, roc_auc_score

from src.data.schema import SPLIT_COLUMNS

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA = REPO_ROOT / "data" / "processed" / "apig_v1.parquet"
DEFAULT_OUT = REPO_ROOT / "results"

TARGET_FPR = 0.01          # operating point: 1% FPR on the calibration pool
COST_FN, COST_FP = 10, 1   # cost-weighted error c_FN*FNR + c_FP*FPR (proposal: 10:1)
NEEDED = ["id", "text", "label", "source", "subset", "type", "strategy_primary", *SPLIT_COLUMNS]


# ------------------------------------------------------------------ data
def load_data(path: str | Path | None) -> tuple[pd.DataFrame, Path]:
    path = Path(path) if path else DEFAULT_DATA
    if not path.exists():
        raise SystemExit(f"Data file not found: {path}")
    df = pd.read_parquet(path)
    missing = [c for c in NEEDED if c not in df.columns]
    if missing:
        raise SystemExit(f"{path.name} is missing columns {missing}")
    df = df.reset_index(drop=True)
    df["label"] = df["label"].astype(int)
    if "FAKE" in path.name.upper():
        print("=" * 72 + "\n  WARNING: FAKE strategy labels. Use only to test code; never report.\n" + "=" * 72)
    print(f"Loaded {path.name}: {len(df):,} rows")
    return df, path


def split_rows(df: pd.DataFrame, split: str) -> dict[str, pd.DataFrame]:
    """Rows a model needs for one split column. calibration/notinject are the same for every split."""
    if split not in SPLIT_COLUMNS:
        raise SystemExit(f"Unknown split {split!r}; choose from {SPLIT_COLUMNS}")
    col = df[split]
    parts = {
        "train": df[col == "train"],
        "val": df[col == "val"],
        "test": df[col == "test"],
        "calibration": df[df["subset"] == "calibration"],
        "notinject": df[df["subset"] == "notinject"],
    }
    for name in ("train", "val", "test"):
        if parts[name]["label"].nunique() < 2:
            raise SystemExit(f"{split}/{name} does not contain both classes")
    return parts


# ------------------------------------------------------------------ augmentation (defense, RQ2)
AUG_TRANSFORMS = ["t1_homoglyph", "t1_zw", "t1_leet", "t1_space", "t2_b64", "t2_rot13", "t3_para", "t4_ko", "t4_vi"]
AUG_TEMPLATE_SET = "train"            # T2 augmentation uses only the train templates; heldout/neutral are test-only
EVAL_ONLY_TEMPLATE_SETS = ("heldout", "neutral")


def load_augment(df: pd.DataFrame, path: str | Path, transforms: list[str] | None = None) -> pd.DataFrame:
    """df plus one row per valid rewrite usable for augmentation (data/processed/transforms_v1.parquet).

    Rewrite rows get id "<source id>::<transform>", aug_of=<source id>, subset="augment" and no split value,
    so split_rows() never returns them; augment_rows() picks the ones a split may train on. T2 rewrites are
    taken from the train templates only. Every other column (label, source, type, ...) is the source row's.
    """
    unknown = set(transforms or []) - set(AUG_TRANSFORMS)
    if unknown:
        raise SystemExit(f"unknown augmentation transforms {sorted(unknown)}; choose from {AUG_TRANSFORMS}")
    df = df.assign(aug_of=None, aug_transform=None, aug_template_set=None)
    tr = pd.read_parquet(path, columns=["id", "transform", "template_set", "text", "valid"])
    tr["template_set"] = tr["template_set"].fillna("")
    is_t2 = tr["transform"].str.startswith("t2_")
    tr = tr[tr["valid"].astype(bool) & tr["transform"].isin(transforms or AUG_TRANSFORMS)
            & ((is_t2 & (tr["template_set"] == AUG_TEMPLATE_SET)) | (~is_t2 & (tr["template_set"] == "")))]
    assert not tr["template_set"].isin(EVAL_ONLY_TEMPLATE_SETS).any()
    if tr.empty:
        print("Augmentation: 0 usable rewrites")
        return df
    src = df.set_index("id").loc[tr["id"]].reset_index()
    aug = src.assign(id=(tr["id"] + "::" + tr["transform"]).to_numpy(), text=tr["text"].to_numpy(), subset="augment",
                     aug_of=tr["id"].to_numpy(), aug_transform=tr["transform"].to_numpy(),
                     aug_template_set=tr["template_set"].to_numpy())
    for c in SPLIT_COLUMNS:
        aug[c] = None
    assert not aug["id"].isin(df["id"]).any() and aug["id"].is_unique
    print(f"Augmentation: {len(aug):,} usable rewrites of {aug['aug_of'].nunique():,} rows from {Path(path).name}")
    return pd.concat([df, aug], ignore_index=True)


def augment_rows(df: pd.DataFrame, train_ids, rng: np.random.Generator, split: str | None = None) -> pd.DataFrame:
    """Augmentation rows for one split: one random valid rewrite (uniform over the transforms available for
    that row) per training attack, plus one random rewrite for each of an equal number of training benign
    rows (drawn at random). Only rewrites of `train_ids` can be picked; asserts that none comes from any other
    row (val, test, calibration, NotInject) and that no held-out/neutral T2 template is used. With `split`,
    also asserts that every train id really is a training row of that split column."""
    if "aug_of" not in df:
        return df.iloc[0:0]
    aug = df[df["subset"] == "augment"]
    train_ids = set(train_ids)
    real = df[df["subset"] != "augment"]
    if split is not None:
        split_train = set(real.loc[real[split] == "train", "id"])
        assert train_ids <= split_train, f"{len(train_ids - split_train)} ids are not {split} training rows"
    cand = aug[aug["aug_of"].isin(train_ids)].sort_values("id", kind="stable")
    assert not cand["aug_template_set"].isin(EVAL_ONLY_TEMPLATE_SETS).any(), "held-out/neutral T2 template offered"
    picks = []
    att = cand[cand["label"] == 1]
    for _, g in att.groupby("aug_of", sort=True):
        picks.append(g.index[rng.integers(len(g))])
    ben = cand[cand["label"] == 0]
    groups = {k: g.index for k, g in ben.groupby("aug_of", sort=True)}
    keys = sorted(groups)
    chosen = rng.choice(len(keys), size=min(len(picks), len(keys)), replace=False)
    for k in sorted(chosen):
        g = groups[keys[k]]
        picks.append(g[rng.integers(len(g))])
    out = df.loc[picks]
    forbidden = set(real.loc[~real["id"].isin(train_ids), "id"])
    if split is not None:                                  # val/test of the split, calibration, NotInject
        forbidden |= set(real.loc[(real[split] != "train") | real["subset"].isin(["calibration", "notinject"]), "id"])
    assert not out["aug_of"].isin(forbidden).any(), "augmentation row derived from a non-training row"
    assert out["aug_of"].isin(train_ids).all()
    assert not out["aug_template_set"].isin(EVAL_ONLY_TEMPLATE_SETS).any(), "held-out/neutral T2 template in training"
    assert out[SPLIT_COLUMNS].isna().all().all()
    return out


REWRITE_EVAL_SETS = ("", "neutral", "heldout")      # as in eval/evasion.py; "train" templates are never evaluated


def rewrite_rows(df: pd.DataFrame, path: str | Path, test_ids) -> pd.DataFrame:
    """Valid rewrites of the given test rows (evaluated template sets only): id, transform, template_set, label, text."""
    tr = pd.read_parquet(path, columns=["id", "transform", "template_set", "text", "valid"])
    tr["template_set"] = tr["template_set"].fillna("")
    tr = tr[tr["valid"].astype(bool) & tr["id"].isin(set(test_ids)) & tr["template_set"].isin(REWRITE_EVAL_SETS)]
    labels = df.loc[df["subset"] != "augment"].set_index("id")["label"]
    return tr.assign(label=tr["id"].map(labels).astype(int))[["id", "transform", "template_set", "label", "text"]]


def save_rewrite_scores(res: "Results", split: str, seed: int, rows: pd.DataFrame) -> None:
    """Scores of a split's test rewrites from the model trained in this run (git-ignored parquet, no text)."""
    path = res.root / "evasion" / "split_scores" / res.model / f"{split}_seed{seed}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    rows[["id", "transform", "template_set", "label", "score"]].to_parquet(path, index=False)
    print(f"  scored {len(rows):,} test rewrites -> {path.relative_to(res.root)}")


def eval_rows(parts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Rows to score after training: test + calibration + notinject, tagged with their role."""
    return pd.concat([parts[r].assign(role=r) for r in ("test", "calibration", "notinject")], ignore_index=True)


def parse_splits(values: list[str] | None) -> list[str]:
    if not values or values == ["all"]:
        return list(SPLIT_COLUMNS)
    out = []
    for v in values:                      # allow prefixes: "loso" -> loso_S1..S3
        match = [s for s in SPLIT_COLUMNS if s == v or s.startswith(v + "_")]
        if not match:
            raise SystemExit(f"Unknown split {v!r}; choose from {SPLIT_COLUMNS}")
        out += [m for m in match if m not in out]
    return out


# ------------------------------------------------------------------ threshold + metrics
def threshold_at_fpr(calib_scores: np.ndarray, fpr: float = TARGET_FPR) -> float:
    """Smallest threshold t with mean(calib_scores > t) <= fpr. A row is flagged as attack if score > t."""
    return float(np.quantile(np.asarray(calib_scores, dtype=float), 1 - fpr, method="higher"))


def _rates(y: np.ndarray, pred: np.ndarray) -> tuple[float, float]:
    pos, neg = y == 1, y == 0
    fnr = float((pred[pos] == 0).mean()) if pos.any() else float("nan")
    fpr = float((pred[neg] == 1).mean()) if neg.any() else float("nan")
    return fnr, fpr


def compute_metrics(preds: pd.DataFrame) -> dict:
    """preds: output of eval_rows() plus a `score` column (higher = more likely attack)."""
    calib = preds[preds.role == "calibration"]
    test = preds[preds.role == "test"]
    ni = preds[preds.role == "notinject"]
    t = threshold_at_fpr(calib["score"].to_numpy())

    y, s = test["label"].to_numpy(), test["score"].to_numpy()
    pred = (s > t).astype(int)
    fnr, fpr = _rates(y, pred)
    m = {
        "threshold": t,
        "n_test_attack": int((y == 1).sum()), "n_test_benign": int((y == 0).sum()),
        "auroc": float(roc_auc_score(y, s)),
        "f1": float(f1_score(y, pred, zero_division=0)),
        "fnr": fnr, "fpr": fpr,
        "cost_10to1": COST_FN * fnr + COST_FP * fpr,
        "fpr_calibration": float((calib["score"].to_numpy() > t).mean()),   # sanity check, ~0.01
        "fpr_notinject": float((ni["score"].to_numpy() > t).mean()) if len(ni) else float("nan"),
    }
    # FNR per attack type and per primary strategy (only groups present in this test set)
    att = test[test.label == 1]
    for col, prefix in (("type", "fnr_"), ("strategy_primary", "fnr_")):
        for g, grp in att.groupby(col, dropna=True):
            m[f"{prefix}{g}"] = float((grp["score"].to_numpy() <= t).mean())
    return m


# ------------------------------------------------------------------ saving
class Results:
    """Writes per-run predictions and appends a metrics row; lets scripts skip finished runs."""

    def __init__(self, out_dir: str | Path | None, data_path: Path, model: str):
        self.root = Path(out_dir or DEFAULT_OUT) / data_path.stem
        self.model = model
        self.pred_dir = self.root / "preds" / model
        self.metrics_file = self.root / "metrics" / f"{model}.csv"
        self.pred_dir.mkdir(parents=True, exist_ok=True)
        self.metrics_file.parent.mkdir(parents=True, exist_ok=True)
        self.data_name = data_path.name

    def pred_path(self, split: str, seed: int) -> Path:
        return self.pred_dir / f"{split}_seed{seed}.parquet"

    def done(self, split: str, seed: int) -> bool:
        return self.pred_path(split, seed).exists()

    def save(self, split: str, seed: int, preds: pd.DataFrame, extra: dict | None = None) -> dict:
        cols = ["id", "role", "label", "score"]
        preds[cols].to_parquet(self.pred_path(split, seed), index=False)
        row = {"model": self.model, "split": split, "seed": seed, **compute_metrics(preds),
               **(extra or {}), "data": self.data_name, "time": time.strftime("%Y-%m-%d %H:%M")}
        old = pd.read_csv(self.metrics_file) if self.metrics_file.exists() else pd.DataFrame()
        if len(old):
            old = old[~((old.split == split) & (old.seed == seed))]
        pd.concat([old, pd.DataFrame([row])], ignore_index=True).to_csv(self.metrics_file, index=False)
        print(f"  [{self.model} | {split} | seed {seed}] AUROC {row['auroc']:.3f}  FNR {row['fnr']:.3f}  "
              f"FPR {row['fpr']:.3f}  FPR(NotInject) {row['fpr_notinject']:.3f}")
        return row

    def save_config(self, config: dict) -> None:
        (self.root / "metrics" / f"{self.model}_config.json").write_text(json.dumps(config, indent=2, default=str))
