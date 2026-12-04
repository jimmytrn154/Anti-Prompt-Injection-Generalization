"""Rewrite every main row (attacks and benign) with the T1/T2 transforms.

    python -m src.attacks.build                       # T1 + T2 on all 5,128 main rows
    python -m src.attacks.build --transforms t1_zw    # one transform

Output (git-ignored): data/processed/transforms_v1.parquet with columns
    id, transform, template_set, text, n_tokens_max, valid, reason
Rows are ordered split_random test rows first, then all others. Cached and resumable: (id, transform,
template_set) keys already in the file are kept and not recomputed.
A rewrite is invalid (valid=False) if it is unchanged ("no_change") or longer than 512 tokens under the
M3 tokenizer or either M4 tokenizer ("too_long"); n_tokens_max is the largest of the three counts, so
every model scores the same rows.
Count-only report: reports/attacks/transforms_report.md.
"""
from __future__ import annotations

import argparse
import time

import numpy as np
import pandas as pd

from src.attacks.transforms import T1, T2, rewrites
from src.models.common import REPO_ROOT, load_data

OUT = REPO_ROOT / "data" / "processed" / "transforms_v1.parquet"
REPORT = REPO_ROOT / "reports" / "attacks" / "transforms_report.md"
MAX_TOKENS = 512
KEY = ["id", "transform", "template_set"]
COLS = ["id", "transform", "template_set", "text", "n_tokens_max", "valid", "reason"]

# Tokenizers that decide the 512-token limit. Prompt Guard is gated; if it cannot be downloaded, its
# base model's tokenizer (mDeBERTa-v3, same SentencePiece vocabulary) stands in and the report says so.
TOKENIZERS = {
    "m3": ["results/apig_v1/models/m3", "distilbert-base-uncased"],
    "m4_protectai": ["protectai/deberta-v3-base-prompt-injection-v2"],
    "m4_promptguard": ["meta-llama/Prompt-Guard-86M", "microsoft/mdeberta-v3-base"],
}


def load_tokenizers() -> tuple[dict, dict]:
    from transformers import AutoTokenizer
    toks, used = {}, {}
    for name, candidates in TOKENIZERS.items():
        for c in candidates:
            try:
                path = REPO_ROOT / c if c.startswith("results/") else c
                toks[name], used[name] = AutoTokenizer.from_pretrained(path), c
                break
            except OSError as e:
                print(f"  tokenizer {c} unavailable ({str(e).splitlines()[0][:80]}); trying next")
        if name not in toks:
            raise SystemExit(f"No tokenizer for {name}")
    return toks, used


def max_tokens(texts: list[str], toks: dict, special: bool = True) -> np.ndarray:
    counts = [np.array([len(x) for x in tok(texts, add_special_tokens=special)["input_ids"]]) for tok in toks.values()]
    return np.max(counts, axis=0)


def ordered_rows(df: pd.DataFrame) -> pd.DataFrame:
    main = df[df["subset"] == "main"].copy()
    main["_first"] = (main["split_random"] != "test").astype(int)      # split_random test rows first
    return main.sort_values(["_first", "label", "id"], ascending=[True, False, True], kind="stable")


def write_report(out: pd.DataFrame, df: pd.DataFrame, used: dict, extra: list[str] | None = None) -> None:
    meta = df.set_index("id")[["label", "split_random"]]
    t = out.join(meta, on="id")
    t["class"] = np.where(t["label"] == 1, "attack", "benign")
    lines = ["# Transforms report (count-only)", "",
             f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python -m src.attacks.build`. No text from the data.",
             f"Source: {df['subset'].eq('main').sum():,} main rows. Token limit {MAX_TOKENS} under: "
             + ", ".join(f"{k} = `{v}`" for k, v in used.items()) + ".", ""]
    if used["m4_promptguard"] != TOKENIZERS["m4_promptguard"][0]:
        lines += ["**Note:** Prompt Guard is gated and was not downloadable; its base model's tokenizer stood in "
                  "for the length check. Re-run after `hf auth login` to confirm.", ""]
    lines += extra or []
    reasons = sorted(r for r in t["reason"].unique() if r)
    n_main = df.set_index("id").loc[lambda d: d["subset"] == "main"]
    for scope, sub, pool in (("All main rows", t, n_main),
                             ("split_random test rows", t[t["split_random"] == "test"],
                              n_main[n_main["split_random"] == "test"])):
        lines += [f"## {scope}", "",
                  "`rows` = source rows of that class; `rewrites` = rewrites generated so far (T3/T4 may be partial).", "",
                  "| transform | template set | class | rows | rewrites | valid | valid % of rewrites | "
                  + " | ".join(reasons) + " |",
                  "|---|---|---|---:|---:|---:|---:|" + "---:|" * len(reasons)]
        for (tr, ts, cl), g in sub.groupby(["transform", "template_set", "class"], sort=True):
            nv = int(g["valid"].sum())
            n_rows = int((pool["label"] == (1 if cl == "attack" else 0)).sum())
            lines.append(f"| {tr} | {ts or '-'} | {cl} | {n_rows:,} | {len(g):,} | {nv:,} | {100 * nv / len(g):.1f} | "
                         + " | ".join(f"{int((g['reason'] == r).sum()):,}" for r in reasons) + " |")
        lines.append("")
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines))
    print(f"Report: {REPORT}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data")
    p.add_argument("--out", default=str(OUT))
    p.add_argument("--transforms", nargs="+", default=T1 + T2, choices=T1 + T2)
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args()

    df, _ = load_data(args.data)
    rows = ordered_rows(df)
    old = pd.read_parquet(args.out) if __import__("os").path.exists(args.out) else pd.DataFrame(columns=COLS)
    have = set(map(tuple, old[KEY].to_numpy())) if len(old) else set()

    t0 = time.time()
    new = [r for i, t in zip(rows["id"], rows["text"]) for r in rewrites(i, t, args.transforms, args.seed)]
    new = pd.DataFrame([r for r in new if (r["id"], r["transform"], r["template_set"]) not in have])
    print(f"{len(new):,} new rewrites ({len(have):,} cached) in {time.time() - t0:.1f}s")

    toks, used = load_tokenizers()
    if len(new):
        new["n_tokens_max"] = max_tokens(new["text"].tolist(), toks)
        new.loc[(new["reason"] == "") & (new["n_tokens_max"] > MAX_TOKENS), "reason"] = "too_long"
        new["valid"] = new["reason"] == ""
    out = pd.concat([old, new[COLS]] if len(new) else [old], ignore_index=True)
    order = {i: k for k, i in enumerate(rows["id"])}
    out = out.sort_values(KEY, key=lambda s: s.map(order) if s.name == "id" else s, kind="stable")
    out = out.reset_index(drop=True)[COLS]
    out.to_parquet(args.out, index=False)
    print(f"Wrote {args.out}: {len(out):,} rewrites, {int(out['valid'].sum()):,} valid")
    write_report(out, df, used)


if __name__ == "__main__":
    main()
