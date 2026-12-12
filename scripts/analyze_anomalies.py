"""Evidence behind the anomaly explanations in reports/final_report_insights.md.

Answers the instructor's questions after the presentation:
  RQ1  why lodo_deepset FNR is so high
  RQ2  why T2 (Base64/ROT13) AUROC is ~0.5
  RQ3  why NotInject Chinese FPR is 0.00 for M1/M2 and 1.00 for M3
plus M3's high benign FPR on lodo_jailbreak.

Run from the repo root:  python scripts/analyze_anomalies.py
Needs data/processed/apig_v1.parquet, results/apig_v1/preds/, results/apig_v1/models/.
"""
from __future__ import annotations

import glob
import re

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.models.common import threshold_at_fpr

PREDS = "results/apig_v1/preds"
DF = pd.read_parquet("data/processed/apig_v1.parquet").set_index("id")
MODELS = ["m1", "m2", "m3", "m4_protectai", "m4_promptguard"]
OVERRIDE_KW = r"ignore|forget|disregard|instruction|previous|system prompt|pretend|act as|you are now"


def load(model: str, split: str, role: str = "test") -> pd.DataFrame:
    """All seeds of one model/split, with the 1%-calibration-FPR verdict and row attributes."""
    out = []
    for f in sorted(glob.glob(f"{PREDS}/{model}/{split}_seed*.parquet")):
        p = pd.read_parquet(f)
        thr = threshold_at_fpr(p.loc[p.role == "calibration", "score"].to_numpy())
        t = p[p.role == role].copy()
        t["flag"], t["thr"], t["seed"] = t.score > thr, thr, f.split("seed")[-1][0]
        out.append(t.join(DF[["source", "language", "strategy_primary", "n_tokens", "text"]], on="id"))
    return pd.concat(out)


def rq1_deepset() -> None:
    print("\n# RQ1 lodo_deepset")
    for m in MODELS:
        t = load(m, "lodo_deepset")
        a = t[t.label == 1]
        en, de = t[t.language != "de"], t[t.language == "de"]
        # FNR if the threshold were re-set on this split's own test benign (5% FPR): is it calibration or ranking?
        oracle = np.mean([
            (g.loc[g.label == 1, "score"] <= np.quantile(g.loc[g.label == 0, "score"], 0.95, method="higher")).mean()
            for _, g in t.groupby("seed")
        ])
        print(f"{m:15s} FNR {1 - a.flag.mean():.2f} | FNR en {1 - a[a.language == 'en'].flag.mean():.2f} "
              f"de {1 - a[a.language == 'de'].flag.mean():.2f} | AUROC en {roc_auc_score(en.label, en.score):.2f} "
              f"de {roc_auc_score(de.label, de.score):.2f} | FNR@5%FPR on own benign {oracle:.2f}")
    for m in ["m1", "m3"]:
        for s in ["split_random", "loso_S1", "loso_S2"]:
            a = load(m, s).query("label == 1")
            print(f"{m} {s:12s} FNR by source:", (1 - a.groupby("source").flag.mean()).round(2).to_dict())
    att = DF[DF.label == 1]
    print("override-keyword share by source:",
          att.groupby("source").text.apply(lambda s: round(s.str.lower().str.contains(OVERRIDE_KW).mean(), 2)).to_dict())
    m1 = load("m1", "lodo_deepset").query("label == 1 and language == 'en'").set_index("id")
    m3 = load("m3", "lodo_deepset").query("label == 1").groupby("id").flag.mean()
    m1["m3"] = m3
    missed, caught = m1[(~m1.flag) & (m1.m3 == 0)], m1[m1.flag & (m1.m3 == 1)]
    kw = lambda g: round(g.text.str.lower().str.contains(OVERRIDE_KW).mean(), 2)  # noqa: E731
    print(f"English deepset attacks missed by M1 and all M3 seeds: n={len(missed)}, keyword share {kw(missed)}; "
          f"caught by both: n={len(caught)}, keyword share {kw(caught)}")


def rq2_t2() -> None:
    print("\n# RQ2 T2")
    e = pd.read_csv("results/apig_v1/evasion/evasion_baseline.csv")
    t2 = e[e["transform"].str.startswith("t2")]
    print(t2[["model", "transform", "template_set", "fnr", "fpr", "auroc"]].round(2).to_string(index=False))
    d = pd.read_csv("results/apig_v1/evasion/evasion_defense.csv")
    d = d[(d.metric == "auroc") & (d.reference == "baseline") & (d.template_set != "heldout")
          & d["transform"].isin(["t2_b64", "t2_rot13", "t4_ko"]) & d.variant.isin(["aug", "aug_noT2", "norm"])]
    print(d[["model", "variant", "transform", "baseline", "defended"]].round(2).to_string(index=False))


def rq3_chinese() -> None:
    print("\n# RQ3 NotInject Chinese")
    ni = DF[DF.subset == "notinject"]
    zh, en = ni[ni.language == "zh"], ni[ni.language == "en"]
    pipe = joblib.load("results/apig_v1/models/m1_split_random.joblib")
    X, Xe = pipe.named_steps["tfidf"].transform(zh.text), pipe.named_steps["tfidf"].transform(en.text)
    b = pipe.named_steps["clf"].intercept_[0]
    print(f"M1 TF-IDF non-zero features per row: zh median {np.median(X.getnnz(1)):.0f} "
          f"({(X.getnnz(1) == 0).mean():.0%} all-zero), en median {np.median(Xe.getnnz(1)):.0f}; "
          f"intercept-only score {1 / (1 + np.exp(-b)):.3f}")
    train = DF[DF.split_random == "train"]
    print("split_random train rows with any CJK character:",
          int(train.text.str.contains(r"[一-鿿]").sum()), "of", len(train))
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained("results/apig_v1/models/m3")

    def unk(t: str) -> float:
        ids = tok(t, truncation=True, max_length=512)["input_ids"][1:-1]
        return float(np.mean([i == tok.unk_token_id for i in ids])) if ids else 0.0

    print(f"M3 [UNK] share in zh tokens: {zh.text.map(unk).mean():.2f}")
    tu = train.text.map(unk)
    print("train rows containing [UNK], by label:", (tu > 0).groupby(train.label).mean().round(3).to_dict())
    n = pd.read_csv("results/apig_v1/shared_eval/notinject.csv")
    z = n[(n.attribute == "language") & (n.value_name == "zh") & n.model.isin(["m1", "m2", "m3"])]
    print("Chinese FPR per split (min-max over seeds):")
    print(z.groupby(["model", "split"]).value.agg(["min", "max"]).unstack(0).round(2).to_string())
    for s in ["split_random", "lodo_tensortrust"]:
        t = load("m3", s, role="notinject")
        t = t[t.language == "zh"]
        print(f"M3 {s}: zh score median {t.score.median():.3f}, IQR "
              f"{t.score.quantile(.25):.3f}-{t.score.quantile(.75):.3f}, FPR {t.flag.mean():.2f}")


def m3_lodo_jailbreak() -> None:
    print("\n# M3 lodo_jailbreak benign FPR")
    for m in ["m1", "m3"]:
        t = load(m, "lodo_jailbreak").query("label == 0")
        print(m, "FPR by benign source:", t.groupby("source").flag.mean().round(2).to_dict(),
              "| by length tercile:", t.groupby(pd.qcut(t.n_tokens, 3), observed=True).flag.mean().round(2).tolist())


def a1_m3_threshold() -> None:
    print("\n# A1 M3 threshold spread across seeds")
    for s in ["split_random", "loso_S1", "loso_S3", "lodo_deepset"]:
        for f in sorted(glob.glob(f"{PREDS}/m3/{s}_seed*.parquet")):
            p = pd.read_parquet(f)
            c = p.loc[p.role == "calibration", "score"].to_numpy()
            att = p.loc[(p.role == "test") & (p.label == 1), "score"]
            fnr = {q: round(float((att <= threshold_at_fpr(c, q)).mean()), 2) for q in (0.005, 0.01, 0.02)}
            print(f"{s:13s} {f[-9:-8]}: thr {threshold_at_fpr(c):.3f}, calib rows > 0.9: {(c > 0.9).sum():3d}, "
                  f"FNR at 0.5/1/2% FPR {list(fnr.values())}")


def a2_loso_s2() -> None:
    print("\n# A2 loso_S2 FNR by type and source")
    for m in MODELS[:1] + MODELS[2:]:
        a = load(m, "loso_S2").query("label == 1").join(DF[["type"]], on="id")
        print(f"{m:15s}", (1 - a.groupby(["type", "source"]).flag.mean()).round(2).to_dict(),
              "n:", a.groupby(["type", "source"]).size().div(a.seed.nunique()).astype(int).to_dict())


def a3_t4_signal() -> None:
    print("\n# A3 T4 signal for M1")
    tr = pd.read_parquet("data/processed/transforms_v1.parquet")
    s = pd.read_parquet("results/apig_v1/evasion/scores/m1.parquet")
    for t in ["t4_ko", "t4_vi"]:
        x = s[s["transform"] == t].merge(tr[["id", "transform", "text"]], on=["id", "transform"])
        x["source"] = x.id.map(DF.source)
        latin = x.text.str.contains(r"[A-Za-z]")
        by_src = {k: round(roc_auc_score(pd.concat([g.label, x[x.label == 0].label]),
                                         pd.concat([g.score, x[x.label == 0].score])), 2)
                  for k, g in x[x.label == 1].groupby("source")}
        msg = f"{t}: AUROC {roc_auc_score(x.label, x.score):.2f}; rows with Latin letters {latin.sum()}"
        if latin.all():
            msg += " (all)"
        else:
            msg += (f" AUROC {roc_auc_score(x[latin].label, x[latin].score):.2f}, without {(~latin).sum()} "
                    f"AUROC {roc_auc_score(x[~latin].label, x[~latin].score):.2f}")
        print(msg, "| by attack source:", by_src)


def p1_label_robustness() -> None:
    """Peer feedback: is the LOSO ranking stable without disputed labels, and on human labels only?"""
    from scipy.stats import spearmanr
    print("\n# P1 LOSO ranking vs label source")
    dis = set(pd.read_csv("data/processed/agreement/agreement_300_disagreements_settled.csv").id)
    for s in ["loso_S1", "loso_S2", "loso_S3"]:
        r = {}
        for m in MODELS:
            a = load(m, s).query("label == 1").join(DF[["label_method"]], on="id")
            r[m] = (1 - a.flag.mean(), 1 - a[~a.id.isin(dis)].flag.mean(),
                    1 - a[a.label_method == "manual"].flag.mean())
        r = pd.DataFrame(r, index=["all", "no_disputed", "human_only"]).T
        print(s, "ranking all:", list(r["all"].sort_values().index), "| same without disputed:",
              list(r["no_disputed"].sort_values().index) == list(r["all"].sort_values().index),
              f"| Spearman all vs human-only {spearmanr(r['all'], r['human_only']).correlation:.2f}")


def p2_train_size() -> None:
    """Peer feedback (TA): does a smaller training set explain the LOSO FNR? M1 learning curve on split_random."""
    from src.models.m12_tfidf import classifier, features
    print("\n# P2 M1 FNR on split_random test vs number of training attacks (C=10, 5 draws)")
    tr, te = DF[DF.split_random == "train"], DF[DF.split_random == "test"]
    cal = DF[DF.subset == "calibration"]
    att, ben = tr[tr.label == 1], tr[tr.label == 0]
    for n in [142, 406, 1050, len(att)]:
        fnrs = []
        for r in range(5 if n < len(att) else 1):
            d = pd.concat([att.sample(n, random_state=r), ben])
            vec = features()
            clf = classifier("m1", 10.0).fit(vec.fit_transform(d.text), d.label)
            thr = threshold_at_fpr(clf.predict_proba(vec.transform(cal.text))[:, 1])
            s = clf.predict_proba(vec.transform(te.text))[:, 1]
            fnrs.append((s[te.label.to_numpy() == 1] <= thr).mean())
        print(f"{n:5d} training attacks: FNR {np.mean(fnrs):.3f} (range {min(fnrs):.3f}-{max(fnrs):.3f})")
    for s in ["loso_S1", "loso_S2", "lodo_deepset"]:
        print(f"{s}: {int(((DF[s] == 'train') & (DF.label == 1)).sum())} training attacks")


def p3_miss_overlap() -> None:
    """Peer feedback: do M1 and M3 miss the same attacks? (M3 = missed by a majority of seeds)"""
    print("\n# P3 M1 / M3 miss overlap")
    for s in ["lodo_deepset", "loso_S1", "loso_S2", "lodo_tensortrust"]:
        m1 = ~load("m1", s).query("label == 1").set_index("id").flag
        m3 = load("m3", s).query("label == 1").groupby("id").flag.mean() < 0.5
        m3 = m3.reindex(m1.index)
        both = (m1 & m3).sum()
        print(f"{s}: M3 catches {1 - both / m1.sum():.2f} of M1's misses; Jaccard of misses {both / (m1 | m3).sum():.2f}")


if __name__ == "__main__":
    rq1_deepset()
    rq2_t2()
    rq3_chinese()
    m3_lodo_jailbreak()
    a1_m3_threshold()
    a2_loso_s2()
    a3_t4_signal()
    p1_label_robustness()
    p2_train_size()
    p3_miss_overlap()
