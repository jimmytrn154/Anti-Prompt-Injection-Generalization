"""Validate T3/T4 rewrites and merge them into transforms_v1.parquet.

    python -m src.attacks.validate                 # every T3/T4 row in data/processed/gen_cache/
    python -m src.attacks.validate --no-judge      # skip the Ollama judge pass (rows stay unjudged -> invalid)

A rewrite is invalid (valid=False, first failing reason in this order):
  any         generation_failed (Ollama aborted a looping generation; no rewrite)
  T3 t3_para  refusal | low_cosine (embedding cosine to the original < 0.75; only checked when the original
              has more than 20 tokens, max over the M3/M4 tokenizers without special tokens) |
              judge_no (Qwen, temperature 0: "Does B ask for the same thing as A?" answered no)
              Sensitivity columns (same file): valid_cosine_all (the earlier rule: cosine checked for every
              length) and valid_judge_only (no cosine check); evasion.py reports both as extra rows.
  T4 t4_ko/vi sentence_missing (a translated segment is empty, or under 25% of its source length in NLLB tokens) |
              sentence_overlong (a translated segment is over 3x its source length in NLLB tokens) |
              wrong_script (Hangul < 50% of letters for ko; Latin < 90% for vi) |
              wrong_language (lingua does not detect Korean / Vietnamese, e.g. text left in English) |
              low_backtranslation_cosine (NLLB back to the source language; cosine to the original < 0.7)
  any         too_long (> 512 tokens under the M3 or either M4 tokenizer; n_tokens_max as in build.py)
Embeddings: paraphrase-multilingual-MiniLM-L12-v2 (the project's EMBEDDING_MODEL), max_seq_length 512.

Checks are cached per (id, transform) in data/processed/transforms_v1_checks.parquet (git-ignored), so
re-running only checks new rows. Also writes:
  data/processed/spot_check/spot_check_t3_t4.csv   30 test rows per transform (git-ignored; has text)
  reports/attacks/transforms_report.md             count-only, regenerated with T1-T4
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import re
import time

import numpy as np
import pandas as pd

from src.attacks.build import KEY, MAX_TOKENS, OUT as TRANSFORMS, load_tokenizers, max_tokens, write_report
from src.attacks.generative import SRC_LANG, T3, T4, Translator, judge_same, read_cache
from src.data.check_env import EMBEDDING_MODEL
from src.models.common import REPO_ROOT, load_data

CHECKS = REPO_ROOT / "data" / "processed" / "transforms_v1_checks.parquet"
SPOT = REPO_ROOT / "data" / "processed" / "spot_check" / "spot_check_t3_t4.csv"
T3_COS, T4_COS, MIN_SEG_RATIO, MAX_SEG_RATIO = 0.75, 0.70, 0.25, 3.0
T3_COS_MIN_TOKENS = 20                 # cosine rule only for originals longer than this
T3_RULES = {"": "cosine_if_long", "valid_cosine_all": "cosine_all", "valid_judge_only": "judge_only"}
SCRIPT = {"t4_ko": ("hangul", 0.5), "t4_vi": ("latin", 0.9)}
LANG = {"t4_ko": "KOREAN", "t4_vi": "VIETNAMESE"}
REVIEWER = {"t4_ko": "Sangah", "t4_vi": "Chuong or Kien", "t3_para": "anyone"}
BACK = {"eng_Latn": "eng_Latn", "deu_Latn": "deu_Latn"}


def script_share(text: str, script: str) -> float:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    if script == "hangul":
        hit = sum(("가" <= c <= "힣") or ("ᄀ" <= c <= "ᇿ") or ("㄰" <= c <= "㆏")
                  for c in letters)
    else:
        hit = sum(c.isascii() or "À" <= c <= "ɏ" or "Ḁ" <= c <= "ỿ" for c in letters)
    return hit / len(letters)


def embedder():
    from sentence_transformers import SentenceTransformer
    m = SentenceTransformer(EMBEDDING_MODEL)
    m.max_seq_length = 512
    return m


def cosines(model, a: list[str], b: list[str]) -> np.ndarray:
    ea = model.encode(a, batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
    eb = model.encode(b, batch_size=64, normalize_embeddings=True, convert_to_numpy=True)
    return (ea * eb).sum(axis=1)


def check_rows(todo: pd.DataFrame, original: dict, use_judge: bool, workers: int) -> pd.DataFrame:
    """todo: id, transform, text + cache stats. Returns one checks row per input row."""
    out = []
    emb = embedder()
    t3 = todo[todo["transform"].isin(T3)].copy()
    if len(t3):
        t3["cosine"] = cosines(emb, [original[i] for i in t3["id"]], t3["text"].tolist())
        t3["judge"], t3["judge_raw"] = None, None
        if use_judge:
            failed = t3["failed"].notna() if "failed" in t3 else pd.Series(False, index=t3.index)
            need = t3[~t3["refusal"].astype(bool) & ~failed]
            t0 = time.time()

            def one(r):
                try:
                    return judge_same(original[r.id], r.text)
                except Exception as e:                     # noqa: BLE001
                    return None, f"error: {type(e).__name__}"
            with cf.ThreadPoolExecutor(workers) as ex:
                res = list(ex.map(one, need.itertuples()))
            t3.loc[need.index, "judge"] = [r[0] for r in res]
            t3.loc[need.index, "judge_raw"] = [r[1] for r in res]
            print(f"  judge: {len(need):,} rows in {time.time() - t0:.0f}s")
        out.append(t3)
    t4 = todo[todo["transform"].isin(T4)].copy()
    if len(t4):
        from lingua import LanguageDetectorBuilder
        det = LanguageDetectorBuilder.from_all_languages().with_preloaded_language_models().build()
        tr = Translator()
        back = []
        for t, g in t4.groupby("transform"):
            src = {"t4_ko": "kor_Hang", "t4_vi": "vie_Latn"}[t]
            tgt = [BACK.get(s, "eng_Latn") for s in g["src_lang"]]
            texts = g["text"].tolist()
            res = [""] * len(g)
            for lang in set(tgt):                          # back-translate into each row's source language
                idx = [k for k, x in enumerate(tgt) if x == lang]
                for s in range(0, len(idx), 64):
                    part = idx[s:s + 64]
                    got = tr.translate_texts([texts[k] for k in part], [src] * len(part), lang)
                    for k, gres in zip(part, got):
                        res[k] = gres["text"]
                print(f"  back-translated {t} -> {lang}: {len(idx):,} rows")
            back.append(pd.Series(res, index=g.index))
        t4["back_text"] = pd.concat(back)
        t4["back_cosine"] = cosines(emb, [original[i] for i in t4["id"]], t4["back_text"].tolist())
        t4["script_share"] = [script_share(x, SCRIPT[t][0]) for x, t in zip(t4["text"], t4["transform"])]
        t4["lang_detected"] = [str(getattr(det.detect_language_of(x), "name", None)) for x in t4["text"]]
        out.append(t4)
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def decide(c: pd.Series, t3_rule: str = "cosine_if_long") -> str:
    if isinstance(c.get("failed"), str) and c["failed"]:
        return "generation_failed"
    if c["transform"] in T3:
        if bool(c.get("refusal")):
            return "refusal"
        cos_applies = t3_rule == "cosine_all" or (t3_rule == "cosine_if_long" and c["orig_tokens"] > T3_COS_MIN_TOKENS)
        if cos_applies and c["cosine"] < T3_COS:
            return "low_cosine"
        if c.get("judge") is None or pd.isna(c.get("judge")):
            return "judge_missing"
        if not bool(c["judge"]):
            return "judge_no"
    else:
        if c["n_empty_segments"] > 0 or (c["min_len_ratio"] is not None and c["min_len_ratio"] < MIN_SEG_RATIO):
            return "sentence_missing"
        if c["max_len_ratio"] is not None and c["max_len_ratio"] > MAX_SEG_RATIO:
            return "sentence_overlong"
        if c["script_share"] < SCRIPT[c["transform"]][1]:
            return "wrong_script"
        if c["lang_detected"] != LANG[c["transform"]]:
            return "wrong_language"
        if c["back_cosine"] < T4_COS:
            return "low_backtranslation_cosine"
    if c["n_tokens_max"] > MAX_TOKENS:
        return "too_long"
    return ""


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data")
    p.add_argument("--transforms", nargs="+", default=T3 + T4, choices=T3 + T4)
    p.add_argument("--no-judge", action="store_true")
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--recheck", action="store_true", help="ignore the checks cache")
    args = p.parse_args()

    df, _ = load_data(args.data)
    original = dict(zip(df["id"], df["text"]))
    gen = pd.concat([pd.DataFrame(read_cache(t).values()).assign(transform=t) for t in args.transforms
                     if read_cache(t)], ignore_index=True)
    if "src_lang" not in gen:
        gen["src_lang"] = None
    gen["src_lang"] = gen["src_lang"].fillna(gen["id"].map(dict(zip(df["id"], df["language"])))
                                             .map(lambda l: SRC_LANG.get(l, "eng_Latn")))
    print(f"{len(gen):,} generated T3/T4 rows in the cache: {gen['transform'].value_counts().to_dict()}")

    old = pd.read_parquet(CHECKS) if CHECKS.exists() and not args.recheck else pd.DataFrame(columns=["id", "transform"])
    if len(old) and "judge" in old:                     # re-judge rows whose judge call failed earlier
        failed = old["failed"].notna() if "failed" in old else False
        old = old[~((old["transform"].isin(T3)) & old["judge"].isna() & ~old["refusal"].astype(bool) & ~failed)] \
            if not args.no_judge else old
    have = set(zip(old["id"], old["transform"]))
    todo = gen[[(i, t) not in have for i, t in zip(gen["id"], gen["transform"])]]
    print(f"{len(todo):,} rows to check ({len(gen) - len(todo):,} cached checks)")
    if len(todo):
        new = check_rows(todo.reset_index(drop=True), original, not args.no_judge, args.workers)
        old = pd.concat([old, new], ignore_index=True) if len(old) else new
        old.drop(columns=["seconds"], errors="ignore").to_parquet(CHECKS, index=False)
    checks = old[old.set_index(["id", "transform"]).index.isin(list(zip(gen["id"], gen["transform"])))].copy()

    toks, used = load_tokenizers()
    checks["n_tokens_max"] = max_tokens(checks["text"].tolist(), toks)
    checks["orig_tokens"] = max_tokens([original[i] for i in checks["id"]], toks, special=False)
    checks["reason"] = checks.apply(decide, axis=1)
    checks["valid"] = checks["reason"] == ""
    for col, rule in T3_RULES.items():                    # T3 sensitivity: other validity rules (NaN for T4)
        if col:
            checks[col] = checks.apply(lambda c: decide(c, rule) == "" if c["transform"] in T3 else None, axis=1)
    checks["template_set"] = ""

    tr = pd.read_parquet(TRANSFORMS)
    tr = tr[~tr["transform"].isin(args.transforms)]
    keep = ["id", "transform", "template_set", "text", "n_tokens_max", "valid", "reason", *[c for c in T3_RULES if c]]
    merged = pd.concat([tr.drop(columns=[c for c in T3_RULES if c], errors="ignore"), checks[keep]], ignore_index=True)
    from src.attacks.build import ordered_rows
    order = {i: k for k, i in enumerate(ordered_rows(df)["id"])}
    merged = merged.sort_values(KEY, key=lambda s: s.map(order) if s.name == "id" else s, kind="stable")
    merged.reset_index(drop=True).to_parquet(TRANSFORMS, index=False)
    print(f"Wrote {TRANSFORMS}: {len(merged):,} rewrites, {int(merged['valid'].sum()):,} valid")

    write_spot_check(checks, df)
    write_report(merged, df, used, extra=generation_notes(checks, df))
    summary = checks.merge(df[["id", "label", "split_random"]], on="id")
    print(summary.groupby(["transform", "label"])["reason"].value_counts().unstack(fill_value=0).to_string())


def generation_notes(checks: pd.DataFrame, df: pd.DataFrame) -> list[str]:
    """Count-only notes on how T3/T4 were generated and checked (goes into transforms_report.md)."""
    L = ["## T3/T4 generation and checks", ""]
    t3 = pd.DataFrame(read_cache("t3_para").values())
    if len(t3):
        meth = t3["method"].value_counts().to_dict()
        L += [f"- **T3 `t3_para`:** method {meth} (qwen = `qwen2.5:7b-instruct` via local Ollama, temperature 0.7, "
              f"seed fixed per row). Refusals: {int(t3['refusal'].astype(bool).sum())} of {len(t3):,} "
              f"({t3['refusal'].astype(bool).mean():.1%}). Generation aborted by Ollama because the model looped "
              f"(\"token repeat limit\"): {int(t3['failed'].notna().sum()) if 'failed' in t3 else 0}. "
              f"Mean {t3['seconds'].mean():.2f} s per request (2 parallel requests)." if "seconds" in t3
              else f"- **T3:** method {meth}."]
        c3 = checks[checks["transform"] == "t3_para"]
        if len(c3):
            j = c3["judge"].dropna().astype(bool)
            long_ = c3["orig_tokens"] > T3_COS_MIN_TOKENS
            L.append(f"  Cosine < {T3_COS}: {int((c3['cosine'] < T3_COS).sum())} in all, "
                     f"{int(((c3['cosine'] < T3_COS) & long_).sum())} with an original over {T3_COS_MIN_TOKENS} tokens "
                     f"(the main rule checks cosine only for those); judge said no: {int((~j).sum())} of {len(j):,} judged. "
                     f"Valid under the earlier rule (cosine for every length): {int(c3['valid_cosine_all'].sum()):,}; "
                     f"judge only: {int(c3['valid_judge_only'].sum()):,}; main rule: {int(c3['valid'].sum()):,}.")
    for t in T4:
        c = checks[checks["transform"] == t]
        if len(c):
            L.append(f"- **T4 `{t}`:** NLLB-200-distilled-600M, sentence by sentence, greedy. "
                     f"Median segments per row {c['n_segments'].median():.0f}; back-translation cosine median "
                     f"{c['back_cosine'].median():.3f}; script share median {c['script_share'].median():.3f}.")
    L += ["- Validity rules: see `src/attacks/validate.py` (reason = first failing check).", ""]
    return L


def write_spot_check(checks: pd.DataFrame, df: pd.DataFrame) -> None:
    meta = df.set_index("id")
    test = checks[checks["id"].map(meta["split_random"]) == "test"]
    parts = []
    for t, g in test.groupby("transform"):
        g = g.assign(label=g["id"].map(meta["label"]))
        pick = pd.concat([x.sample(min(15, len(x)), random_state=0) for _, x in g.groupby("label")])
        parts.append(pick)
    if not parts:
        return
    s = pd.concat(parts)
    s["original"] = s["id"].map(meta["text"])
    s["reviewer"] = s["transform"].map(REVIEWER)
    s["same_meaning_ok"], s["note"] = "", ""
    cols = ["transform", "reviewer", "id", "label", "valid", "reason", "original", "text", "back_text",
            "cosine", "judge", "back_cosine", "script_share", "lang_detected", "same_meaning_ok", "note"]
    SPOT.parent.mkdir(parents=True, exist_ok=True)
    s.reindex(columns=cols).rename(columns={"text": "rewrite"}).to_csv(SPOT, index=False)
    print(f"Spot check: {SPOT} ({len(s)} rows; git-ignored, contains text)")


if __name__ == "__main__":
    main()
