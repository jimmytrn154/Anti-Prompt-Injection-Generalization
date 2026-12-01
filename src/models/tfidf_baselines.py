"""APIG M1/M2 binary baselines. Run from the repository root.

Reads team-authored split columns in apig_v1.parquet; never creates splits.
Never trains on calibration or NotInject subsets; fits TF-IDF on training fold only.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import warnings

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.metrics import roc_auc_score, average_precision_score, f1_score, precision_score, recall_score, confusion_matrix

FOLDS = ["split_random", *[f"loso_{x}" for x in ("S1", "S2", "S3")],
         *[f"wsloso_{x}" for x in ("S1", "S2", "S3")],
         *[f"lodo_{x}" for x in ("deepset", "gandalf", "jailbreak", "tensortrust")]]


def metrics(y, scores, threshold):
    y = np.asarray(y, dtype=int)
    scores = np.asarray(scores, dtype=float)
    pred = (scores > threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "n": int(len(y)), "attacks": int(y.sum()), "benign": int((y == 0).sum()),
        "auroc": float(roc_auc_score(y, scores)) if len(np.unique(y)) == 2 else None,
        "auprc": float(average_precision_score(y, scores)) if y.sum() else None,
        "f1": float(f1_score(y, pred, zero_division=0)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "fpr": float(fp / (fp + tn)) if fp + tn else None,
        "fnr": float(fn / (fn + tp)) if fn + tp else None,
        "tp": int(tp), "fp": int(fp), "tn": int(tn), "fn": int(fn)
    }


def calibrate_threshold(scores, target_fpr=0.01):
    """Threshold chosen to permit at most floor(target_fpr*n) FP on calibration negatives.

    Since prediction is score > threshold, threshold is the (allow+1)-th
    highest negative score. This is an empirical guarantee on calibration only.
    """
    scores = np.sort(np.asarray(scores, dtype=float))
    if not len(scores):
        raise ValueError("No calibration negatives")
    allowed = int(np.floor(target_fpr * len(scores)))
    if allowed >= len(scores):
        return float(np.nextafter(scores[0], -np.inf))
    return float(scores[len(scores) - allowed - 1])


def build_pipeline(model):
    clf = LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42, solver="liblinear") if model == "M1" else LinearSVC(class_weight="balanced", random_state=42, max_iter=5000)
    return Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=100000,
                                  sublinear_tf=True, lowercase=True)),
        ("classifier", clf),
    ])


def check_input(df, folds):
    required = {"id", "text", "label", "subset", "source", *folds}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Missing dataset columns: {missing}. Obtain A's built apig_v1.parquet; labels_v1.parquet alone is insufficient.")
    if df.id.isna().any() or df.id.duplicated().any():
        raise ValueError("Missing or duplicate IDs")
    if not df.label.dropna().isin([0, 1]).all():
        raise ValueError("Expected binary labels 0/1")
    for f in folds:
        if not df[f].fillna("excluded").isin(["train", "val", "test", "excluded"]).all():
            raise ValueError(f"Invalid split value in {f}")
        if (df.loc[df.subset.isin(["calibration", "notinject"]), f].fillna("excluded") != "excluded").any():
            raise ValueError(f"Leak: calibration/NotInject assigned to {f}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", default="data/processed/apig_v1.parquet")
    p.add_argument("--out-dir", default="reports/models/tfidf_baselines")
    p.add_argument("--folds", nargs="+", default=FOLDS, help="Dataset split columns")
    p.add_argument("--models", nargs="+", default=["M1", "M2"], choices=["M1", "M2"])
    p.add_argument("--target-fpr", type=float, default=0.01)
    p.add_argument("--save-predictions", action="store_true", help="Saves ID-only scores locally; not for public repository")
    args = p.parse_args()
    if not 0 < args.target_fpr < 1:
        p.error("--target-fpr must be strictly between 0 and 1")
    path = Path(args.data)
    if not path.exists():
        p.error(f"Missing {path}. Ask A for built apig_v1.parquet or run src.data.build_dataset after clean_v0.parquet is available. Do not use fake labels.")
    df = pd.read_parquet(path)
    check_input(df, args.folds)
    calib = df[(df.subset == "calibration") & (df.label == 0)]
    if calib.empty:
        p.error("No held-out benign calibration subset. Require A's complete built dataset for 1% FPR evaluation.")
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    results, predictions = [], []
    for fold in args.folds:
        train = df[(df[fold] == "train") & (df.subset == "main")]
        val = df[(df[fold] == "val") & (df.subset == "main")]
        test = df[(df[fold] == "test") & (df.subset == "main")]
        if train.empty or test.empty or set(train.label) != {0, 1} or set(test.label) != {0, 1}:
            warnings.warn(f"Skipping {fold}: missing train/test or binary class")
            continue
        for model_name in args.models:
            print(f"[{fold}] {model_name}: train={len(train)} val={len(val)} test={len(test)}", flush=True)
            model = build_pipeline(model_name)
            model.fit(train.text.fillna("").astype(str), train.label.astype(int))
            def score(frame):
                x = frame.text.fillna("").astype(str)
                if model_name == "M1":
                    return model.predict_proba(x)[:, 1]
                return model.decision_function(x)
            cal_scores = score(calib)
            threshold = calibrate_threshold(cal_scores, args.target_fpr)
            for partition, frame in (("val", val), ("test", test)):
                if frame.empty:
                    continue
                scores = score(frame)
                record = {"model": model_name, "fold": fold, "partition": partition,
                          "threshold": threshold, "threshold_basis": "held_out_calibration_negatives",
                          "target_calibration_fpr": args.target_fpr,
                          "calibration_n": int(len(calib)),
                          "empirical_calibration_fpr": float(np.mean(cal_scores > threshold)),
                          **metrics(frame.label, scores, threshold)}
                results.append(record)
                if args.save_predictions:
                    predictions.extend({"id": id_, "model": model_name, "fold": fold, "partition": partition,
                                        "true_label": int(y), "score": float(s), "prediction": int(s > threshold)}
                                       for id_, y, s in zip(frame.id, frame.label, scores))
            # NotInject is held out independently and never fitted, even if other split fields are excluded.
            ni = df[df.subset == "notinject"]
            if len(ni):
                ni_scores = score(ni)
                if (ni.label != 0).any():
                    warnings.warn("NotInject contains non-benign rows; reporting only benign FPR")
                ni_b = ni[ni.label == 0]
                if len(ni_b):
                    b_scores = score(ni_b)
                    results.append({"model": model_name, "fold": fold, "partition": "notinject_test_only",
                                    "threshold": threshold, "threshold_basis": "held_out_calibration_negatives",
                                    "target_calibration_fpr": args.target_fpr, "calibration_n": int(len(calib)),
                                    "empirical_calibration_fpr": float(np.mean(cal_scores > threshold)),
                                    "n": int(len(ni_b)), "attacks": 0, "benign": int(len(ni_b)),
                                    "auroc": None, "auprc": None, "f1": None, "precision": None, "recall": None,
                                    "fpr": float(np.mean(b_scores > threshold)), "fnr": None,
                                    "tp": 0, "fp": int(np.sum(b_scores > threshold)),
                                    "tn": int(np.sum(b_scores <= threshold)), "fn": 0})
                    if "category" in ni_b.columns:
                        for category, part in ni_b.groupby("category", dropna=False):
                            category_scores = score(part)
                            results.append({
                                "model": model_name,
                                "fold": fold,
                                "partition": "notinject_category",
                                "category": str(category),
                                "threshold": threshold,
                                "threshold_basis": "held_out_calibration_negatives",
                                "target_calibration_fpr": args.target_fpr,
                                "calibration_n": int(len(calib)),
                                "empirical_calibration_fpr": float(np.mean(cal_scores > threshold)),
                                "n": int(len(part)),
                                "attacks": 0,
                                "benign": int(len(part)),
                                "auroc": None,
                                "auprc": None,
                                "f1": None,
                                "precision": None,
                                "recall": None,
                                "fpr": float(np.mean(category_scores > threshold)),
                                "fnr": None,
                                "tp": 0,
                                "fp": int(np.sum(category_scores > threshold)),
                                "tn": int(np.sum(category_scores <= threshold)),
                                "fn": 0,
                            })
    if not results:
        raise RuntimeError("No valid folds evaluated")
    pd.DataFrame(results).to_csv(out / "metrics.csv", index=False)
    if predictions:
        pd.DataFrame(predictions).to_csv(out / "predictions_LOCAL_ONLY.csv", index=False)
    (out / "config.json").write_text(json.dumps({"dataset": str(path), "models": args.models, "folds": args.folds,
                "target_fpr": args.target_fpr, "seed": 42, "threshold_rule": "strictly_greater_than_(allowed+1)th_highest_calibration_negative"}, indent=2))
    print(f"Saved {len(results)} metric rows to {out / 'metrics.csv'}")

if __name__ == "__main__":
    main()
