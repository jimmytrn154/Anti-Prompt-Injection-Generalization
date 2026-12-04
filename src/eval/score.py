"""Score arbitrary texts with the saved split_random baselines (M1-M4), at their baseline thresholds.

    python -m src.eval.score --check            # gate: re-score the saved eval rows, compare with preds/
    python -m src.eval.score --check --models m3

Reuses the training code instead of re-implementing it:
  m1, m2          results/<data>/models/m{1,2}_split_random.joblib  (Pipeline tfidf -> clf), score() from m12_tfidf
  m3              results/<data>/models/m3/ with Encoded / predict / pick_device from m3_finetune
  m4_protectai,   score_all() + ATTACK_CLASSES from m4_guardrails
  m4_promptguard
Thresholds: threshold_at_fpr() on the calibration rows of preds/<model>/split_random_seed0.parquet,
i.e. exactly the baseline operating point; nothing is re-calibrated. A row is flagged if score > threshold.

Optional input normalization (load_scorer(..., normalize="nonascii" | "full")), applied before scoring:
  1. remove format characters (Unicode category Cf: zero-width spaces/joiners, BOM, bidi marks, ...);
  2. NFKC;
  3. TR39 confusable mapping (Unicode confusables.txt 16.0.0, git-ignored in data/raw/unicode/):
       "nonascii" maps only non-ASCII characters (default): plain ASCII text is left as is;
       "full"     the TR39 skeleton, which also rewrites ASCII (m -> rn, 1/I -> l, 0 -> O, quotes).
     In both modes Latin Extended letters (U+00C0-U+024F, U+1E00-U+1EFF) are never mapped, so accented
     text (Vietnamese d-stroke, letters with diacritics) keeps its letters; only Cf removal and NFKC touch it.
  It does not use (or invert) our own T1 homoglyph table. With normalization the model is unchanged but the
  threshold is re-calibrated: the 1%-FPR threshold on the normalized calibration pool.
"""
from __future__ import annotations

import argparse
import subprocess
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from src.models.common import DEFAULT_OUT, REPO_ROOT, load_data, threshold_at_fpr

MODELS = ["m1", "m2", "m3", "m4_protectai", "m4_promptguard"]
AUG_MODELS = ["m1_aug", "m2_aug", "m3_aug",               # augmentation-trained (defense); same code paths
              "m1_aug_noT4", "m1_aug_noT2", "m2_aug_noT4", "m2_aug_noT2"]   # leave-one-transform-out
SPLIT, SEED = "split_random", 0
CONFUSABLES = REPO_ROOT / "data" / "raw" / "unicode" / "confusables.txt"
CONFUSABLES_URL = "https://www.unicode.org/Public/security/16.0.0/confusables.txt"
NORMALIZE_MODES = ["nonascii", "full"]
KEEP_LATIN = ((0x00C0, 0x024F), (0x1E00, 0x1EFF))       # Latin-1 Supplement letters, Latin Extended-A/B, Additional


@lru_cache(maxsize=1)
def confusables() -> dict[str, str]:
    """Source character -> TR39 prototype string, from Unicode's confusables.txt (downloaded once)."""
    if not CONFUSABLES.exists():
        CONFUSABLES.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["curl", "-sfL", "-o", str(CONFUSABLES), CONFUSABLES_URL], check=True)
    table = {}
    for line in CONFUSABLES.read_text(encoding="utf-8-sig").splitlines():
        line = line.split("#")[0].strip()
        if line:
            src, tgt = (x.strip() for x in line.split(";")[:2])
            table[chr(int(src, 16))] = "".join(chr(int(h, 16)) for h in tgt.split())
    return table


def latin_extended(c: str) -> bool:
    o = ord(c)
    return any(lo <= o <= hi for lo, hi in KEEP_LATIN)


def normalize_text(text: str, mode: str = "nonascii") -> str:
    text = "".join(c for c in text if unicodedata.category(c) != "Cf")
    text = unicodedata.normalize("NFKC", text)
    conf = confusables()
    if mode == "full":                                   # TR39 skeleton (NFD, map, NFD), Latin Extended kept whole
        out = []
        for c in text:
            if latin_extended(c):
                out.append(c)
            else:
                out.extend(conf.get(d, d) for d in unicodedata.normalize("NFD", c))
        return unicodedata.normalize("NFD", "".join(out))
    return "".join(c if c.isascii() or latin_extended(c) else conf.get(c, c) for c in text)


def results_root(data_path: Path, out: str | Path | None = None) -> Path:
    return Path(out or DEFAULT_OUT) / data_path.stem


def baseline_preds(root: Path, model: str) -> pd.DataFrame:
    return pd.read_parquet(root / "preds" / model / f"{SPLIT}_seed{SEED}.parquet")


def baseline_threshold(root: Path, model: str) -> float:
    p = baseline_preds(root, model)
    return threshold_at_fpr(p.loc[p.role == "calibration", "score"].to_numpy())


@dataclass
class Scorer:
    name: str
    threshold: float
    root: Path
    device: str | None = None
    batch_size: int = 32
    normalize: str | None = None

    def score(self, texts: list[str]) -> np.ndarray:
        """Attack score for every text (higher = more likely attack)."""
        texts = [normalize_text(t, self.normalize) for t in texts] if self.normalize else list(texts)
        if self.name[:2] in ("m1", "m2"):
            from src.models.m12_tfidf import score
            pipe = joblib.load(self.root / "models" / f"{self.name}_split_random.joblib")
            return np.asarray(score(pipe.named_steps["clf"], pipe.named_steps["tfidf"].transform(texts)), dtype=float)

        if self.name[:2] == "m3":
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            from src.models.m3_finetune import Encoded, pick_device, predict
            path = self.root / "models" / self.name
            device = pick_device(self.device)
            model = AutoModelForSequenceClassification.from_pretrained(path).to(device)
            enc = Encoded(pd.DataFrame({"text": texts}), AutoTokenizer.from_pretrained(path), 512)
            return predict(model, enc, np.arange(len(texts)), device, 64, amp=False).astype(float)

        if self.name.startswith("m4_"):
            from src.models.m3_finetune import pick_device
            from src.models.m4_guardrails import ATTACK_CLASSES, GUARDRAILS, score_all
            g = self.name.removeprefix("m4_")
            probs, _ = score_all(GUARDRAILS[g], texts, pick_device(self.device), self.batch_size, 512)
            return probs[[f"p_{c}" for c in ATTACK_CLASSES[g]]].sum(axis=1).to_numpy(dtype=float)

        raise ValueError(f"unknown model {self.name!r}")

    def flag(self, scores: np.ndarray) -> np.ndarray:
        return np.asarray(scores) > self.threshold


def load_scorer(name: str, data_path: Path, out: str | Path | None = None, device: str | None = None,
                normalize: str | None = None) -> Scorer:
    root = results_root(data_path, out)
    s = Scorer(name, baseline_threshold(root, name), root, device, normalize=normalize)
    if normalize:                                         # re-calibrate on the normalized calibration pool
        df = pd.read_parquet(data_path, columns=["id", "text", "subset"])
        s.threshold = threshold_at_fpr(s.score(df.loc[df["subset"] == "calibration", "text"].tolist()))
    return s


def check(names: list[str], data: str | None, out: str | None, device: str | None) -> bool:
    """Gate: re-score the baseline eval rows and compare with the saved scores and metrics thresholds."""
    df, data_path = load_data(data)
    root = results_root(data_path, out)
    text = dict(zip(df["id"], df["text"]))
    ok = True
    for name in names:
        s = load_scorer(name, data_path, out, device)
        saved = baseline_preds(root, name)
        new = s.score(saved["id"].map(text).tolist())
        diff = np.abs(new - saved["score"].to_numpy())
        m = pd.read_csv(root / "metrics" / f"{name}.csv")
        t_csv = float(m.loc[(m.split == SPLIT) & (m.seed == SEED), "threshold"].iloc[0])
        flips = int((s.flag(new) != (saved["score"].to_numpy() > s.threshold)).sum())
        good = diff.max() < 1e-3 and abs(t_csv - s.threshold) < 1e-12
        ok &= good
        print(f"[{'PASS' if good else 'FAIL'}] {name}: n={len(saved)}  max|diff|={diff.max():.2e}  "
              f"mean|diff|={diff.mean():.2e}  decision flips={flips}  "
              f"threshold preds={s.threshold:.6g} metrics.csv={t_csv:.6g}")
    return ok


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--data")
    p.add_argument("--out")
    p.add_argument("--models", nargs="+", default=MODELS, choices=MODELS)
    p.add_argument("--device")
    p.add_argument("--check", action="store_true", help="reproduce the saved split_random seed-0 scores")
    args = p.parse_args()
    if args.check:
        raise SystemExit(0 if check(args.models, args.data, args.out, args.device) else 1)
    p.print_help()


if __name__ == "__main__":
    main()
