"""Quality of the automatic strategy labels, from the 300-sample agreement check, and its effect on LOSO.

    python -m src.data.label_confusion [--auto data/processed/labels_v1.parquet]

Inputs (local, git-ignored; they hold text, only the id and label columns are read):
  data/processed/agreement/agreement_300_annotator1.csv, ..._annotator2.csv   blind human labels
  data/processed/agreement/agreement_300_disagreements.csv                    `agreed_strategy` = adjudicated label
  --auto: the automatic labels as they were when the sample was drawn (labels_v1 before the settled labels were
          written back): columns id, strategy_primary, label_method (.parquet or .csv). It may hold only the
          sampled ids; all other attacks take their (automatic) label from apig_v1
  reports/labeling/final_handoff_public/not_attack_exclusions.csv            ids excluded as NOT_ATTACK (auto label)
  data/processed/apig_v1.parquet                                              final labels and split columns

Labels: auto = automatic label (S1/S2/S3, or NOT_ATTACK for ids on the exclusion list); human = consensus label.
Views:  agreed  = rows where both annotators gave the same strategy_primary (human = that label);
        settled = agreed rows + disagreements with an adjudicated `agreed_strategy`.
Design weights: the sample was stratified by source x auto label (src.data.agreement.sample). A sampled row stands
for N_cell / n_cell population rows, where N_cell is the cell's size in the auto labels (or the exclusion list)
and n_cell the number of the cell's rows in the view.

Outputs (no text): reports/data/label_confusion.csv (confusion counts and rates), label_confusion_pr.csv
(precision/recall), label_confusion_loso.csv (LOSO purity/leakage), reports/data/label_confusion.md.
"""
from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from src.models.common import REPO_ROOT

AGREE = REPO_ROOT / "data" / "processed" / "agreement"
EXCL = REPO_ROOT / "reports" / "labeling" / "final_handoff_public" / "not_attack_exclusions.csv"
DATA = REPO_ROOT / "data" / "processed" / "apig_v1.parquet"
OUT = REPO_ROOT / "reports" / "data"
CLASSES = ["S1", "S2", "S3", "NOT_ATTACK"]
STRATS = CLASSES[:3]
N_BOOT, SEED = 1000, 0


def read_ids(path, cols) -> pd.DataFrame:
    """Read only the given columns (never the text) of a CSV or parquet."""
    if path.suffix == ".parquet":
        return pd.read_parquet(path, columns=cols)
    return pd.read_csv(path, usecols=cols, dtype=str, encoding="utf-8-sig").fillna("")


def load_sample(auto_path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """One row per sampled id: source, auto, method, a1, a2, human (consensus or ''), agreed; and the auto labels."""
    a1 = read_ids(AGREE / "agreement_300_annotator1.csv", ["id", "source", "strategy_primary"])
    a2 = read_ids(AGREE / "agreement_300_annotator2.csv", ["id", "strategy_primary"])
    s = a1.merge(a2, on="id", suffixes=("_1", "_2"))
    assert len(s) == len(a1) == len(a2), "annotator files hold different ids"
    for c in ("strategy_primary_1", "strategy_primary_2"):
        s[c] = s[c].str.strip().str.upper()
    dis = read_ids(AGREE / "agreement_300_disagreements.csv", ["id", "agreed_strategy"])
    dis["agreed_strategy"] = dis["agreed_strategy"].str.strip().str.upper()
    s = s.merge(dis, on="id", how="left")
    s["agreed"] = s["strategy_primary_1"] == s["strategy_primary_2"]
    s["human"] = np.where(s["agreed"], s["strategy_primary_1"], s["agreed_strategy"].fillna(""))
    s.loc[~s["human"].isin(CLASSES), "human"] = ""

    auto = read_ids(auto_path, ["id", "strategy_primary", "label_method"]).rename(columns={"strategy_primary": "auto"})
    # the auto file may cover only the sampled ids: other attacks keep their automatic label in apig_v1
    d = pd.read_parquet(DATA, columns=["id", "label", "strategy_primary", "label_method"])
    rest = d[(d["label"] == 1) & (d["label_method"] != "manual") & ~d["id"].isin(auto["id"])]
    auto = pd.concat([auto, rest.rename(columns={"strategy_primary": "auto"})[["id", "auto", "label_method"]]],
                     ignore_index=True)
    excl = set(pd.read_csv(EXCL, usecols=["id"])["id"])
    s = s.merge(auto, on="id", how="left")
    on_list = s["id"].isin(excl) & s["auto"].isna()           # the auto label wins if an id has both
    s.loc[on_list, "auto"], s.loc[on_list, "label_method"] = "NOT_ATTACK", "exclusion list"
    missing = s["auto"].isna()
    assert not missing.any(), f"{int(missing.sum())} sampled ids have no automatic label, e.g. {s.loc[missing, 'id'].head(3).tolist()}"
    s["label_method"] = s["label_method"].replace("", "unknown").fillna("unknown")
    s = s.rename(columns={"strategy_primary_1": "a1", "strategy_primary_2": "a2"})
    return s[["id", "source", "auto", "label_method", "a1", "a2", "human", "agreed"]], auto


def population(auto: pd.DataFrame, s: pd.DataFrame) -> pd.Series:
    """N per (source, auto label) cell in the frame the sample was drawn from."""
    src = pd.concat([pd.read_parquet(DATA, columns=["id", "source"]), s[["id", "source"]]]).drop_duplicates("id")
    a = auto.merge(src, on="id", how="left")
    assert a["source"].notna().all(), f"{int(a['source'].isna().sum())} auto-labelled ids have no source"
    ex = pd.read_csv(EXCL, usecols=["id", "source"]).assign(auto="NOT_ATTACK")
    ex = ex[~ex["id"].isin(auto["id"])]
    return pd.concat([a[["source", "auto"]], ex[["source", "auto"]]]).groupby(["source", "auto"]).size()


def view(s: pd.DataFrame, name: str) -> pd.DataFrame:
    v = s[s["agreed"]] if name == "agreed" else s[s["human"] != ""]
    return v.copy()


def weights(v: pd.DataFrame, N: pd.Series) -> np.ndarray:
    n = v.groupby(["source", "auto"]).size()
    return np.array([N.get((a, b), np.nan) / n[(a, b)] for a, b in zip(v["source"], v["auto"])])


def confusion(v: pd.DataFrame, w=None) -> pd.DataFrame:
    w = np.ones(len(v)) if w is None else w
    return (pd.DataFrame({"auto": v["auto"].to_numpy(), "human": v["human"].to_numpy(), "w": w})
            .pivot_table(index="auto", columns="human", values="w", aggfunc="sum", fill_value=0)
            .reindex(index=CLASSES, columns=CLASSES, fill_value=0))


def pr(cm: pd.DataFrame) -> dict:
    out = {}
    for k in STRATS:
        out[f"precision_{k}"] = cm.loc[k, k] / cm.loc[k].sum() if cm.loc[k].sum() else np.nan
        out[f"recall_{k}"] = cm.loc[k, k] / cm[k].sum() if cm[k].sum() else np.nan
    return out


def boot_pr(v: pd.DataFrame, N: pd.Series | None) -> pd.DataFrame:
    """Precision/recall per strategy; bootstrap resamples rows within each source x auto cell (the strata)."""
    rng = np.random.default_rng(SEED)
    point = pr(confusion(v, weights(v, N) if N is not None else None))
    groups = [g.index.to_numpy() for _, g in v.groupby(["source", "auto"])]
    boots = []
    for _ in range(N_BOOT):
        b = v.loc[np.concatenate([rng.choice(g, len(g)) for g in groups])]
        boots.append(pr(confusion(b, weights(b, N) if N is not None else None)))
    boots = pd.DataFrame(boots)
    rows = []
    for k in STRATS:
        for m in ("precision", "recall"):
            c = f"{m}_{k}"
            rows.append({"strategy": k, "metric": m, "value": point[c],
                         "lo": np.nanpercentile(boots[c], 2.5), "hi": np.nanpercentile(boots[c], 97.5),
                         "n_auto": int((v["auto"] == k).sum()), "n_human": int((v["human"] == k).sum())})
    return pd.DataFrame(rows)


def true_probs(v: pd.DataFrame, known: pd.Series, d: pd.DataFrame, N: pd.Series) -> pd.DataFrame:
    """P(human class | row) for every attack in the dataset.

    Rows of the sample: their consensus label (known). Other rows: the human-label distribution of the sampled rows
    in the same source x auto cell (a simple random sample of that cell by design); if that cell has fewer than 5
    sampled rows, the design-weighted distribution over all sources for the same auto label. `v` may be a bootstrap
    resample (duplicate ids); `known` = consensus label per sampled id (fixed).
    """
    cell = v.groupby(["source", "auto"])["human"].value_counts(normalize=True).unstack(fill_value=0)
    cell = cell.reindex(columns=CLASSES, fill_value=0)
    ncell = v.groupby(["source", "auto"]).size()
    pooled = confusion(v, weights(v, N))
    pooled = pooled.div(pooled.sum(axis=1).replace(0, np.nan), axis=0)
    P = np.zeros((len(d), len(CLASSES)))
    for i, (rid, src, lab) in enumerate(zip(d["id"], d["source"], d["strategy_primary"])):
        if rid in known.index:
            P[i, CLASSES.index(known[rid])] = 1
        elif ncell.get((src, lab), 0) >= 5:
            P[i] = cell.loc[(src, lab)].to_numpy()
        else:
            P[i] = pooled.loc[lab].fillna(0).to_numpy()
    return pd.DataFrame(P, columns=CLASSES, index=d.index)


def loso(P: pd.DataFrame, d: pd.DataFrame) -> list[dict]:
    out = []
    for k in STRATS:
        col = f"loso_{k}"
        test, train = d[col] == "test", d[col].isin(["train", "val"])
        out.append({"split": col, "n_test": int(test.sum()), "purity": P.loc[test, k].mean(),
                    "test_not_attack": P.loc[test, "NOT_ATTACK"].mean(),
                    "n_train": int(train.sum()), "train_true_k": P.loc[train, k].sum(),
                    "train_true_k_share": P.loc[train, k].mean()})
    return out


def loso_boot(v: pd.DataFrame, d: pd.DataFrame, N: pd.Series) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 1)
    known = v.drop_duplicates("id").set_index("id")["human"]
    point = pd.DataFrame(loso(true_probs(v, known, d, N), d))
    groups = [g.index.to_numpy() for _, g in v.groupby(["source", "auto"])]
    boots = []
    for b in range(N_BOOT // 5):                                 # 200 resamples: true_probs loops over rows
        vb = v.loc[np.concatenate([rng.choice(g, len(g)) for g in groups])].reset_index(drop=True)
        boots.append(pd.DataFrame(loso(true_probs(vb, known, d, N), d)).assign(b=b))
    boots = pd.concat(boots)
    for c in ("purity", "test_not_attack", "train_true_k", "train_true_k_share"):
        q = boots.groupby("split")[c].quantile([0.025, 0.975]).unstack()
        point[f"{c}_lo"] = point["split"].map(q[0.025])
        point[f"{c}_hi"] = point["split"].map(q[0.975])
    return point


def md_cm(cm: pd.DataFrame, rates: bool) -> list[str]:
    L = ["| auto \\ human | " + " | ".join(CLASSES) + " | n |", "|---|" + "---:|" * (len(CLASSES) + 1)]
    for k in CLASSES:
        tot = cm.loc[k].sum()
        if not tot:
            continue
        cells = [f"{cm.loc[k, c] / tot:.2f}" if rates else f"{cm.loc[k, c]:.0f}" for c in CLASSES]
        L.append(f"| **{k}** | " + " | ".join(cells) + f" | {tot:.0f} |")
    return L


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--auto", default=str(REPO_ROOT / "data" / "processed" / "labels_v1.parquet"))
    args = p.parse_args()
    from pathlib import Path
    s, auto = load_sample(Path(args.auto))
    N = population(auto, s)
    d = pd.read_parquet(DATA, columns=["id", "label", "source", "strategy_primary", "label_method",
                                       "loso_S1", "loso_S2", "loso_S3"])
    d = d[d["label"] == 1].reset_index(drop=True)

    # cross-check: the consensus written back into apig_v1 for sampled attack rows
    chk = s.merge(d[["id", "strategy_primary"]], on="id", how="inner")
    chk = chk[chk["human"] != ""]
    n_mismatch = int((chk["human"] != chk["strategy_primary"]).sum())

    rows, prs = [], []
    for vname in ("agreed", "settled"):
        v = view(s, vname)
        for meth in ["all"] + sorted(v["label_method"].unique()):
            g = v if meth == "all" else v[v["label_method"] == meth]
            cm = confusion(g)
            for a in CLASSES:
                for h in CLASSES:
                    rows.append({"view": vname, "label_method": meth, "auto": a, "human": h,
                                 "count": int(cm.loc[a, h]),
                                 "row_rate": cm.loc[a, h] / cm.loc[a].sum() if cm.loc[a].sum() else np.nan})
        for weighted in (False, True):
            prs.append(boot_pr(v, N if weighted else None).assign(view=vname,
                                                                    estimate="design-weighted" if weighted else "sample"))
    conf, prs = pd.DataFrame(rows), pd.concat(prs, ignore_index=True)

    loso_rows = []
    for vname in ("settled", "agreed"):
        v = view(s, vname).reset_index(drop=True)
        loso_rows.append(loso_boot(v, d, N).assign(view=vname))
    lo = pd.concat(loso_rows, ignore_index=True)

    OUT.mkdir(parents=True, exist_ok=True)
    conf.to_csv(OUT / "label_confusion.csv", index=False, float_format="%.4f")
    prs.to_csv(OUT / "label_confusion_pr.csv", index=False, float_format="%.4f")
    lo.to_csv(OUT / "label_confusion_loso.csv", index=False, float_format="%.4f")
    write_report(s, conf, prs, lo, N, n_mismatch, len(chk))


def write_report(s, conf, prs, lo, N, n_mismatch, n_chk) -> None:
    def cm_of(vname, meth):
        c = conf[(conf["view"] == vname) & (conf["label_method"] == meth)]
        return c.pivot(index="auto", columns="human", values="count").reindex(index=CLASSES, columns=CLASSES)

    ag, st = s["agreed"].sum(), (s["human"] != "").sum()
    L = ["# Automatic strategy labels vs human consensus (300-sample check)", "",
         f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.data.label_confusion`. Aggregate numbers only; "
         "CSVs: `reports/data/label_confusion.csv`, `label_confusion_pr.csv`, `label_confusion_loso.csv`.", "",
         "## Setup", "",
         f"- **Sample:** {len(s)} rows drawn stratified by source × automatic label (`src.data.agreement`), labelled "
         "blind by two annotators. **agreed** view: the "
         f"{ag} rows where both gave the same strategy; **settled** view: those plus the adjudicated disagreements "
         f"({st} rows with a consensus label).",
         "- **auto** = the automatic label when the sample was drawn (NOT_ATTACK for ids that are only on the exclusion list); "
         "**human** = the consensus label, taken as the truth. An id that is on the exclusion list but also has an "
         "automatic strategy keeps the strategy (the committed exclusion list overlaps the dataset's attacks).",
         f"- Cross-check: for {n_chk} sampled rows that are attacks in `apig_v1`, the consensus label differs from the "
         f"stored `strategy_primary` in {n_mismatch} rows.",
         "- **Design weights:** a sampled row stands for N_cell / n_cell rows of its source × auto cell. Sample "
         "counts below are unweighted; precision/recall are given both unweighted and design-weighted.", ""]
    for vname, title in (("agreed", "agreed view (main)"), ("settled", "settled view")):
        L += [f"## Confusion matrix, {title}", "", "Counts (rows: auto label, columns: human consensus):", ""]
        L += md_cm(cm_of(vname, "all"), False)
        L += ["", "Row-normalized (share of each auto label that humans assigned to each class):", ""]
        L += md_cm(cm_of(vname, "all"), True)
        L.append("")
        for meth in sorted(m for m in conf[conf["view"] == vname]["label_method"].unique() if m != "all"):
            cm = cm_of(vname, meth)
            L += [f"**label source: {meth}** (n={cm.to_numpy().sum():.0f}): counts / row rates", ""]
            L += md_cm(cm, False) + [""] + md_cm(cm, True) + [""]
    L += ["## Precision and recall of the automatic labels", "",
          "Precision = share of rows auto-labelled Sk that humans also call Sk; recall = share of rows humans call Sk "
          "that the automatic labels call Sk. 95% bootstrap CI, resampling within source × auto cells (1,000 resamples).",
          "", "| view | estimate | strategy | precision [95% CI] | recall [95% CI] | n auto / n human |",
          "|---|---|---|---:|---:|---:|"]
    for (vname, est, k), g in prs.groupby(["view", "estimate", "strategy"], sort=False):
        pr_ = g.set_index("metric")
        f = lambda m: f"{pr_.loc[m, 'value']:.2f} [{pr_.loc[m, 'lo']:.2f}, {pr_.loc[m, 'hi']:.2f}]"
        L.append(f"| {vname} | {est} | {k} | {f('precision')} | {f('recall')} | "
                 f"{int(pr_.loc['precision', 'n_auto'])} / {int(pr_.loc['precision', 'n_human'])} |")
    L += ["", "## Estimated LOSO purity and leakage", "",
          "For every attack in `apig_v1`: if it was in the sample, its consensus label; otherwise the human-label "
          "distribution of the sampled rows in its source × auto cell (pooled over sources, design-weighted, when the "
          "cell has < 5 sampled rows). Summed over each loso_Sk test set (purity) and training set (train + val). "
          "95% CI: 200 bootstrap resamples of the sample within cells.", "",
          "| view | split | test attacks | (a) share truly Sk [95% CI] | test truly NOT_ATTACK | training attacks | "
          "(b) training attacks truly Sk [95% CI] | share |", "|---|---|---:|---:|---:|---:|---:|---:|"]
    for r in lo.itertuples():
        L.append(f"| {r.view} | {r.split} | {r.n_test} | {r.purity:.2f} [{r.purity_lo:.2f}, {r.purity_hi:.2f}] | "
                 f"{r.test_not_attack:.2f} | {r.n_train} | {r.train_true_k:.0f} [{r.train_true_k_lo:.0f}, "
                 f"{r.train_true_k_hi:.0f}] | {r.train_true_k_share:.2f} [{r.train_true_k_share_lo:.2f}, "
                 f"{r.train_true_k_share_hi:.2f}] |")
    main_ = lo[lo["view"] == "settled"].set_index("split")
    worst_p, best_p = main_["purity"].idxmin(), main_["purity"].idxmax()
    worst_l, best_l = main_["train_true_k_share"].idxmax(), main_["train_true_k_share"].idxmin()
    L += ["", "**Assumptions:** the consensus label is the truth; within a source × auto cell the sampled rows are a "
          "simple random sample of the cell (true by design), so the cell's confusion rates apply to its unsampled "
          "rows; the automatic labels in `apig_v1` for unsampled rows are the labels the sample was drawn from; ids that are only on the exclusion list "
          "(no automatic strategy) are not in the dataset and do not affect LOSO.", "",
          "## Interpretation (estimate)", "",
          f"- Lowest test purity: **{worst_p}** ({main_.loc[worst_p, 'purity']:.2f}); highest: **{best_p}** "
          f"({main_.loc[best_p, 'purity']:.2f}). Largest leakage of the held-out strategy into training: **{worst_l}** "
          f"({main_.loc[worst_l, 'train_true_k_share']:.2f} of training attacks, ≈{main_.loc[worst_l, 'train_true_k']:.0f}); "
          f"smallest: **{best_l}** ({main_.loc[best_l, 'train_true_k_share']:.2f}).",
          "- Direction: both errors most likely make the LOSO FNR **too optimistic** (too low). A test set that holds "
          "attacks of strategies seen in training mixes easier, in-distribution attacks into the \"unseen strategy\" "
          "test; and truly-Sk attacks in training mean the model has seen the held-out strategy. Test rows that are "
          "truly NOT_ATTACK push the other way (they are counted as missed attacks if the model, correctly, lets "
          "them pass).",
          "- These are estimates from a few hundred labelled rows and rest on the assumptions above; small cells "
          "make the per-split numbers uncertain (see the CIs).", ""]
    (OUT / "label_confusion.md").write_text("\n".join(L))
    print(f"Report: {(OUT / 'label_confusion.md').relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
