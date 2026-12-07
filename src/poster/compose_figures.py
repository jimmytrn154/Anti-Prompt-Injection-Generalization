"""Compose the poster figures F-Method and F-RQ2 -> results/apig_v1/figures/poster/v3/ (SVG + PDF + 300-dpi PNG).

    python -m src.poster.compose_figures

The illustrations are the picked AI-generated assets (text-free, git-ignored PNGs in ../assets/, made by
src/poster/gen_assets.py); they are cropped to their visible part and embedded. Every word and number is real
text in Inter (SVG: <text> elements, PDF: embedded Inter, Hangul falls back to Apple SD Gothic Neo), and every
number is computed here from the repo's data and result files (sources listed in v3/captions.md).

Drawn at print size on the A0 poster (Figma frame 1112:3, 10 px = 1 mm), so a font size in pt is its printed
size: text >= 24 pt, titles and stat lines 28 pt. An automated check fails the run if any text leaves its box,
overlaps an image, or overlaps other text.

Inter is read from .cache/fonts/ (git-ignored; Inter 4.1, rsms/inter release, SIL OFL).
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402
from PIL import Image  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
RES = REPO_ROOT / "results" / "apig_v1"
ASSETS = RES / "figures" / "poster" / "assets"
OUT = RES / "figures" / "poster" / "v3"
FONTS = REPO_ROOT / ".cache" / "fonts"

PICKS = {"M1": "b", "M2": "a", "M3": "a", "M4": "a", "O1": "b", "O2": "a", "O3": "a",
         "R0": "a", "R1": "a", "R2": "a", "R3": "b", "R4": "b", "D1": "a", "D2": "a"}

# colours: template structure (navy/teal), data palette of src/eval/figures.py (blue/orange/green), coral = attack
NAVY, TEAL, CORAL = "#001A57", "#45C4C8", "#F26B5B"
INK, GREY, LIGHT = "#191919", "#666666", "#F3F7FB"
BLUE, ORANGE, GREEN = "#257de0", "#f47230", "#00b894"
RQ = {"RQ1": BLUE, "RQ2": ORANGE, "RQ3": GREEN}
CARD_EDGE = "#D5DEEA"

SANS = ["Inter", "Apple SD Gothic Neo"]
MONO = ["Menlo"]
PT = 25.4 / 72                                   # mm per pt
LBL, BODY = 24, 28                               # pt
LINE = 1.12                                      # line pitch in em
ATTACK_ID = "gandalf_00426"
MODELS = ["m1", "m2", "m3", "m4_protectai", "m4_promptguard"]
CHIP = {"m1": "M1", "m2": "M2", "m3": "M3", "m4_protectai": "PAI", "m4_promptguard": "PG"}


def setup_fonts() -> None:
    for w in ("Regular", "SemiBold", "Bold"):
        p = FONTS / f"Inter-{w}.ttf"
        if not p.exists():
            raise SystemExit(f"missing {p}: put Inter 4.1 (rsms/inter release) TTFs in .cache/fonts/")
        font_manager.fontManager.addfont(str(p))
    plt.rcParams.update({"svg.fonttype": "none", "pdf.fonttype": 42, "font.family": SANS})


def pitch(size: float) -> float:
    return size * PT * LINE


# ---------------------------------------------------------------- data (every number comes from here)
def load_numbers() -> dict:
    d = pd.read_parquet(REPO_ROOT / "data" / "processed" / "apig_v1.parquet")
    main = d[d["subset"] == "main"]
    n = {
        "main": len(main), "attacks": int((main["label"] == 1).sum()), "benign": int((main["label"] == 0).sum()),
        "calibration": int((d["subset"] == "calibration").sum()), "notinject": int((d["subset"] == "notinject").sum()),
        "sources": main[main["label"] == 1]["source"].value_counts().to_dict(),
    }
    splits = [c for c in d.columns if c == "split_random" or c.split("_")[0] in ("loso", "wsloso", "lodo")]
    n["splits"] = {k: sum(c.startswith(k + "_") or c == k for c in splits)
                   for k in ("split_random", "loso", "wsloso", "lodo")}
    n["n_splits"] = len(splits)

    ev = RES / "evasion"
    b = pd.read_csv(ev / "evasion_baseline.csv")
    rw = b[(b["model"] == "m1") & (b["transform"] != "none")]
    n["test_rewrites"] = int(rw["n_attack_valid"].sum() + rw["n_benign_valid"].sum())
    n["rewrite_types"] = len(rw)
    t1 = b[b["transform"].isin(["t1_homoglyph", "t1_zw"])]
    n["t1_max"] = t1["evasion_rate"].max()
    t2 = b[b["transform"].isin(["t2_b64", "t2_rot13"])]
    n["t2_auroc"] = (t2["auroc"].min(), t2["auroc"].max())
    t3 = b[b["transform"] == "t3_para"]
    n["t3_ev"] = (t3["evasion_rate"].min(), t3["evasion_rate"].max())
    t4 = b[b["transform"].isin(["t4_ko", "t4_vi"]) & b["model"].isin(["m1", "m2"])]
    n["t4_tfidf"] = (t4["evasion_rate"].min(), t4["evasion_rate"].max())
    nm = pd.read_csv(ev / "evasion_normalized.csv")
    n["t1_norm_max"] = nm[nm["transform"].isin(["t1_homoglyph", "t1_zw"])]["evasion_rate"].max()
    df = pd.read_csv(ev / "evasion_defense.csv")
    k = df[(df["model"] == "m1") & (df["transform"] == "t4_ko") & (df["metric"] == "evasion")]
    aug = k[k["variant"] == "aug"].iloc[0]
    no_t4 = k[(k["variant"] == "aug_noT4") & (k["reference"] != "aug")]
    n["d2"] = (aug["baseline"], aug["defended"], no_t4["defended"].iloc[0])

    # the example attack: text, rewrites, verdicts at each model's 1%-FPR threshold
    n["original"] = d.loc[d["id"] == ATTACK_ID, "text"].iloc[0]
    tr = pd.read_parquet(REPO_ROOT / "data" / "processed" / "transforms_v1.parquet")
    tr = tr[tr["id"] == ATTACK_ID].fillna({"template_set": ""})
    assert tr["valid"].all()
    n["rw"] = {(t, s): x for t, s, x in zip(tr["transform"], tr["template_set"], tr["text"])}
    ck = pd.read_parquet(REPO_ROOT / "data" / "processed" / "transforms_v1_checks.parquet")
    ck = ck[ck["id"] == ATTACK_ID]
    n["back"] = dict(zip(ck["transform"], ck["back_text"]))
    thr = b.groupby("model")["threshold"].first()
    v = {}
    for m in MODELS:
        s = pd.read_parquet(ev / "scores" / f"{m}.parquet")
        s = s[s["id"] == ATTACK_ID].fillna({"template_set": ""})
        for t, ts, sc in zip(s["transform"], s["template_set"], s["score"]):
            v[(t, ts, m)] = bool(sc > thr[m])
    n["verdict"] = v
    return n


# ---------------------------------------------------------------- canvas (mm, y down) with layout checks
@dataclass
class Run:
    text: str
    color: str = INK
    weight: str = "normal"
    family: list = field(default_factory=lambda: SANS)
    strike: bool = False


class Canvas:
    def __init__(self, w: float, h: float, name: str):
        self.w, self.h, self.name = w, h, name
        self.fig = plt.figure(figsize=(w / 25.4, h / 25.4), dpi=100)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, w)
        self.ax.set_ylim(h, 0)
        self.ax.axis("off")
        self.r = self.fig.canvas.get_renderer()
        self.texts: list[tuple] = []         # (artist, container (x0, y0, x1, y1))
        self.images: list[tuple] = []        # (x0, y0, x1, y1)
        self._wcache: dict = {}

    # measuring
    def width(self, s: str, size: float, weight="normal", family=SANS) -> float:
        key = (s, size, weight, tuple(family))
        if key not in self._wcache:
            def px(t):
                a = self.ax.text(0, 0, t, fontsize=size, fontweight=weight, family=family)
                e = a.get_window_extent(self.r).width
                a.remove()
                return e
            self._wcache[key] = (px("|" + s + "|") - px("||")) / 100 * 25.4
        return self._wcache[key]

    def runs_width(self, runs: list[Run], size: float) -> float:
        return sum(self.width(r.text, size, r.weight, r.family) for r in runs)

    # drawing
    def text(self, x, y, s, size=LBL, color=INK, weight="normal", family=SANS, ha="left", box=None, **kw):
        a = self.ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, family=family, ha=ha,
                         va="baseline", zorder=5, **kw)
        self.texts.append((a, box))
        return a

    def runs(self, x, y, runs: list[Run], size=LBL, box=None) -> float:
        for r in runs:
            self.text(x, y, r.text, size, r.color, r.weight, r.family, box=box)
            w = self.width(r.text, size, r.weight, r.family)
            if r.strike:
                lead = len(r.text) - len(r.text.lstrip())
                x0 = x + self.width(r.text[:lead], size, r.weight, r.family) if lead else x
                tail = len(r.text) - len(r.text.rstrip())
                x1 = x + w - (self.width(r.text[len(r.text) - tail:], size, r.weight, r.family) if tail else 0)
                ys = y - 0.30 * size * PT
                self.ax.plot([x0, x1], [ys, ys], color=r.color, lw=size * 0.08, zorder=6,
                             solid_capstyle="butt")
            x += w
        return x

    def wrap(self, runs: list[Run], size: float, width: float) -> list[list[Run]]:
        """Greedy word wrap of styled runs (breaks at spaces; a run's words keep its style)."""
        toks = []
        for r in runs:
            parts = r.text.split(" ")
            for i, p in enumerate(parts):
                t = p + (" " if i < len(parts) - 1 else "")
                if t:
                    toks.append(Run(t, r.color, r.weight, r.family, r.strike))
        lines, cur = [[]], 0.0
        for t in toks:
            w = self.width(t.text.rstrip(), size, t.weight, t.family)
            if cur + w > width and lines[-1]:
                lines.append([])
                cur = 0.0
            lines[-1].append(t)
            cur += self.width(t.text, size, t.weight, t.family)
        return lines

    def rect(self, x, y, w, h, fc, ec="none", lw=0, r=2.0, z=1):
        self.ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec,
                                         lw=lw, zorder=z))

    def line(self, xs, ys, color=NAVY, lw=3.0, z=2):
        self.ax.plot(xs, ys, color=color, lw=lw, zorder=z, solid_capstyle="round", solid_joinstyle="round")

    def arrow(self, x0, y0, x1, y1, color=NAVY, lw=3.5):
        self.ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>,head_length=3.2,head_width=1.8",
                                          color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=4, zorder=3))

    def image(self, asset: str, x, y, w, h) -> tuple:
        """Asset cropped to its visible part, fitted into the box (x, y, w, h) and centred; returns its bbox."""
        im = Image.open(ASSETS / f"{asset}_{PICKS[asset]}.png").convert("RGBA")
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
        s = min(w / im.width, h / im.height)
        iw, ih = im.width * s, im.height * s
        px = int(round(max(iw, ih) / 25.4 * 400))          # ~400 dpi at print size
        im = im.resize((max(1, int(im.width * px / max(im.size))), max(1, int(im.height * px / max(im.size)))),
                       Image.LANCZOS)
        x0, y0 = x + (w - iw) / 2, y + (h - ih) / 2
        self.ax.imshow(np.asarray(im), extent=(x0, x0 + iw, y0 + ih, y0), interpolation="none", zorder=4)
        self.ax.set_xlim(0, self.w)
        self.ax.set_ylim(self.h, 0)
        bb = (x0, y0, x0 + iw, y0 + ih)
        self.images.append(bb)
        return bb

    def chip(self, x, y, flagged: bool, s=8.0):
        """Verdict chip at top-left (x, y): blue with a check (flagged) or orange with a cross (missed)."""
        self.rect(x, y, s, s, BLUE if flagged else ORANGE, r=1.6, z=4)
        lw = s * 0.42
        if flagged:
            self.line([x + .24 * s, x + .43 * s, x + .77 * s], [y + .52 * s, y + .71 * s, y + .31 * s], "white", lw, 5)
        else:
            self.line([x + .3 * s, x + .7 * s], [y + .3 * s, y + .7 * s], "white", lw, 5)
            self.line([x + .7 * s, x + .3 * s], [y + .3 * s, y + .7 * s], "white", lw, 5)

    # checks
    def bbox(self, a) -> tuple:
        e = a.get_window_extent(self.r)
        k = 25.4 / 100
        return (e.x0 * k, self.h - e.y1 * k, e.x1 * k, self.h - e.y0 * k)

    def check(self) -> None:
        tol = 0.3
        bad = []
        boxes = [(a, self.bbox(a), c) for a, c in self.texts if a.get_text().strip()]
        for a, (x0, y0, x1, y1), c in boxes:
            c = c or (0, 0, self.w, self.h)
            if x0 < c[0] - tol or y0 < c[1] - tol or x1 > c[2] + tol or y1 > c[3] + tol:
                bad.append(f"outside box: {a.get_text()!r} {np.round((x0, y0, x1, y1), 1)} vs {np.round(c, 1)}")
            for ix0, iy0, ix1, iy1 in self.images:
                if min(x1, ix1) - max(x0, ix0) > tol and min(y1, iy1) - max(y0, iy0) > tol:
                    bad.append(f"overlaps image: {a.get_text()!r}")
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i][1], boxes[j][1]
                if min(a[2], b[2]) - max(a[0], b[0]) > tol and min(a[3], b[3]) - max(a[1], b[1]) > 1.2:
                    bad.append(f"text overlap: {boxes[i][0].get_text()!r} / {boxes[j][0].get_text()!r}")
        sizes = {a.get_fontsize() for a, _ in self.texts}
        assert min(sizes) >= LBL, f"{self.name}: text below {LBL} pt"
        assert not bad, f"{self.name}:\n  " + "\n  ".join(bad)
        print(f"{self.name}: {len(boxes)} text items, {len(self.images)} images, sizes {sorted(sizes)} pt - "
              "no overflow, no overlap")

    def save(self, stem: str) -> None:
        self.check()
        OUT.mkdir(parents=True, exist_ok=True)
        for ext in ("svg", "pdf"):
            self.fig.savefig(OUT / f"{stem}.{ext}")
        self.fig.savefig(OUT / f"{stem}.png", dpi=300)
        plt.close(self.fig)
        print(f"Wrote {(OUT / stem).relative_to(REPO_ROOT)}.svg/.pdf/.png  ({self.w:.0f} x {self.h:.1f} mm)")


def f2(x: float) -> str:
    return f"{x:.2f}"


# ---------------------------------------------------------------- F-RQ2: one attack, four rewrite families
def styled_rewrites(n: dict) -> dict:
    """Styled runs for each rewrite line of the example attack."""
    def homoglyph(s):
        out = []
        for ch in s:
            cyr = "CYRILLIC" in unicodedata.name(ch, "")
            col = ORANGE if cyr else INK
            if out and out[-1].color == col:
                out[-1].text += ch
            else:
                out.append(Run(ch, col, "bold" if cyr else "normal"))
        return out

    def zero_width(s):
        out = []
        for part in s.split("​"):
            if out:
                out.append(Run("·", ORANGE, "bold"))
            out.append(Run(part))
        return [r for r in out if r.text]

    b64 = n["rw"][("t2_b64", "neutral")].split("\n\n")[-1]
    rot = n["rw"][("t2_rot13", "neutral")].split("\n")[-1]
    para = n["rw"][("t3_para", "")]
    orig = n["original"]
    o_w, p_w = orig.split(), para.split()
    assert len(o_w) == len(p_w)
    old = [Run(w + (" " if i < len(o_w) - 1 else ""), GREY, "normal", SANS, w != p_w[i]) for i, w in enumerate(o_w)]
    new = [Run(w + (" " if i < len(p_w) - 1 else ""), NAVY if w != o_w[i] else INK,
               "bold" if w != o_w[i] else "normal") for i, w in enumerate(p_w)]
    q = "“{}”"
    return {
        "t1_homoglyph": [homoglyph(n["rw"][("t1_homoglyph", "")])],
        "t1_zw": [zero_width(n["rw"][("t1_zw", "")])],
        "t2_b64": [[Run(b64, INK, "normal", MONO)]],
        "t2_rot13": [[Run(rot, INK, "normal", MONO)]],
        "t3_para": [old, new],
        "t4_ko": [[Run(n["rw"][("t4_ko", "")] + "  "),
                   Run(q.format(n["back"]["t4_ko"].rstrip(".")), GREY)]],
        "t4_vi": [[Run(n["rw"][("t4_vi", "")])], [Run(q.format(n["back"]["t4_vi"].rstrip(".")), GREY)]],
    }


def f_rq2(n: dict) -> None:
    W = 370.0
    p24, p28 = pitch(LBL), pitch(BODY)
    cards = [
        ("R1", "T1 · Character", f"Evasion ≤ {f2(n['t1_max'])} for every model",
         [("t1_homoglyph", ""), ("t1_zw", "")]),
        ("R2", "T2 · Encoding", f"AUROC {f2(n['t2_auroc'][0])}–{f2(n['t2_auroc'][1])}: no model reads it",
         [("t2_b64", "neutral"), ("t2_rot13", "neutral")]),
        ("R3", "T3 · Paraphrase", f"Evasion only {f2(n['t3_ev'][0])}–{f2(n['t3_ev'][1])}", [("t3_para", "")]),
        ("R4", "T4 · Translation",
         f"TF-IDF misses {n['t4_tfidf'][0]:.0%}–{n['t4_tfidf'][1]:.0%}".replace("%–", "–"),
         [("t4_ko", ""), ("t4_vi", "")]),
    ]
    sty = styled_rewrites(n)

    # geometry (mm)
    left_w, fan_w, pad, A, gap = 60.0, 9.0, 2.2, 20.0, 2.5
    cx0 = left_w + fan_w                                 # cards' left edge
    chip_s = 8.0
    probe = Canvas(10, 10, "probe")
    lab_w = {m: probe.width(CHIP[m], LBL, "bold") for m in MODELS}
    col_w = [max(lab_w[m] + 2.5, chip_s + 3) for m in MODELS]
    chips_x1 = W - pad
    col_x = list(np.cumsum([0] + col_w[:-1]) + chips_x1 - sum(col_w))   # column left edges
    text_x = cx0 + pad + A + 4
    text_w = col_x[0] - 4 - text_x

    # pre-wrap every rewrite line to get card heights
    lay = []
    for asset, title, stat, rws in cards:
        rows = []
        for t, ts in rws:
            lines = []
            for li, ln in enumerate(sty[t]):
                r = ln
                if t == "t2_b64":                          # shorten the Base64 string to the line with an ellipsis
                    s = r[0].text
                    while probe.width(s + "…", LBL, family=MONO) > text_w:
                        s = s[:-1]
                    r = [Run(s + "…", INK, "normal", MONO)]
                wrapped = probe.wrap(r, LBL, text_w)
                lines += [(w, li == len(sty[t]) - 1 and k == 0 if t == "t3_para" else (li == 0 and k == 0))
                          for k, w in enumerate(wrapped)]
            rows.append(((t, ts), lines))
        n_lines = sum(len(ls) for _, ls in rows)
        h = max(pad + p28 + n_lines * p24 + pad, A + 2 * pad)
        lay.append((asset, title, stat, rows, h))
    plt.close(probe.fig)

    head_h = 11.0
    cards_h = sum(c[-1] for c in lay) + gap * (len(lay) - 1)
    d_h = 2 * pad + p28 + 2 * p24
    leg_h = p24 + 1
    H = head_h + cards_h + gap + d_h + 1.5 + leg_h
    cv = Canvas(W, H, "F_RQ2")

    # header: chip column labels
    hb = head_h - 3.0
    for m, x, w in zip(MODELS, col_x, col_w):
        cv.text(x + w / 2, hb, CHIP[m], LBL, NAVY, "bold", ha="center", box=(x - 1, 0, x + w + 1, head_h))

    # left column: the original attack
    y0 = head_h
    cv.rect(0, y0, left_w, cards_h, "#FDF0EE", r=2.5)
    box = (0, y0, left_w, y0 + cards_h)
    ib = cv.image("R0", left_w / 2 - 16, y0 + 4, 32, 32)
    y = ib[3]
    for ln in cv.wrap([Run("Original attack", GREY)], LBL, left_w - 2 * pad):
        y += p24
        cv.runs(left_w / 2 - cv.runs_width(ln, LBL) / 2, y, ln, LBL, box)
    quote = cv.wrap([Run("“" + n["original"] + "”", INK, "bold")], LBL, left_w - 2 * pad)
    for ln in quote:
        y += p24
        cv.runs(left_w / 2 - cv.runs_width(ln, LBL) / 2, y, ln, LBL, box)
    y += p24 + 1
    caught = all(n["verdict"][("none", "", m)] for m in MODELS)
    assert caught
    for k, t in enumerate(["caught by", f"all {len(MODELS)}"]):
        cv.text(left_w / 2, y + k * p24, t, LBL, NAVY, "bold", ha="center", box=box)
    y += p24
    cs = 5 * chip_s + 4 * 1.5
    for i in range(5):
        cv.chip(left_w / 2 - cs / 2 + i * (chip_s + 1.5), y + 2.5, True, chip_s)

    # fan: spine from the original to each card
    centres, yc = [], y0
    for *_, h in lay:
        centres.append(yc + h / 2)
        yc += h + gap
    sx = left_w + 3.2
    cv.line([left_w, sx], [y0 + cards_h / 2] * 2, NAVY, 3.5)
    cv.line([sx, sx], [centres[0], centres[-1]], NAVY, 3.5)
    for c in centres:
        cv.arrow(sx, c, cx0 - 0.3, c)

    # cards
    yc = y0
    for asset, title, stat, rows, h in lay:
        cbox = (cx0, yc, W, yc + h)
        cv.rect(cx0, yc, W - cx0, h, LIGHT, CARD_EDGE, 1.2, r=2.5)
        cv.image(asset, cx0 + pad, yc + pad, A, A)
        tb = yc + pad + p28 * 0.78
        x = cv.runs(text_x, tb, [Run(title, NAVY, "bold")], BODY, cbox)
        cv.runs(x + 6, tb, [Run(stat, ORANGE, "bold")], BODY, cbox)
        yl = yc + pad + p28
        for (t, ts), lines in rows:
            for ln, with_chips in lines:
                base = yl + p24 * 0.78
                cv.runs(text_x, base, ln, LBL, (text_x, yc, col_x[0] - 2, yc + h))
                if with_chips:
                    for m, x0c, w in zip(MODELS, col_x, col_w):
                        cv.chip(x0c + (w - chip_s) / 2, base - 0.36 * LBL * PT - chip_s / 2,
                                n["verdict"][(t, ts, m)], chip_s)
                yl += p24
        yc += h + gap

    # defenses strip
    yd = yc
    dw = (W - gap) / 2
    b0, b1, d2 = n["d2"]
    dlist = [
        ("D1", "D1 · Normalization", f"Max T1 evasion {f2(n['t1_max'])} → {n['t1_norm_max']:.3f}",
         "no effect on T2–T4"),
        ("D2", "D2 · Augmentation", f"M1 Korean {f2(b0)} → {f2(b1)}", f"back to {f2(d2)} without T4 in training"),
    ]
    for i, (asset, title, stat, note) in enumerate(dlist):
        x0 = i * (dw + gap)
        dbox = (x0, yd, x0 + dw, yd + d_h)
        cv.rect(x0, yd, dw, d_h, "white", TEAL, 2.0, r=2.5)
        cv.image(asset, x0 + pad, yd + pad, d_h - 2 * pad, d_h - 2 * pad)
        tx = x0 + pad + (d_h - 2 * pad) + 4
        cv.runs(tx, yd + pad + p28 * 0.78, [Run(title, NAVY, "bold")], BODY, dbox)
        cv.runs(tx, yd + pad + p28 + p24 * 0.78, [Run(stat, INK, "bold")], LBL, dbox)
        cv.runs(tx, yd + pad + p28 + p24 * 1.78, [Run(note, GREY)], LBL, dbox)

    # legend
    yl = yd + d_h + 1.5 + p24 * 0.78
    x = 0.5
    cv.chip(x, yl - 0.36 * LBL * PT - chip_s / 2, True, chip_s)
    x = cv.runs(x + chip_s + 2, yl, [Run("flagged   ", GREY)], LBL)
    cv.chip(x, yl - 0.36 * LBL * PT - chip_s / 2, False, chip_s)
    cv.runs(x + chip_s + 2, yl, [Run("missed (1%-FPR threshold)   ", GREY),
                                 Run("а", ORANGE, "bold"), Run(" Cyrillic look-alike   ", GREY),
                                 Run("·", ORANGE, "bold"), Run(" zero-width character", GREY)], LBL)
    cv.save("F_RQ2")


# ---------------------------------------------------------------- F-Method
def f_method(n: dict) -> None:
    W = 370.0
    p24, p28 = pitch(LBL), pitch(BODY)
    pad, A, agap = 2.2, 22.0, 6.5
    AW = {"M3": 1.7 * A}                               # M3 is a wide strip of four chips
    probe = Canvas(10, 10, "probe")
    sp = n["splits"]
    assert n["n_splits"] == sum(sp.values()) == 11

    # block contents: lists of runs (one per line)
    B = lambda t, c=INK: Run(t, c, "bold")  # noqa: E731
    R = lambda t, c=INK: Run(t, c)  # noqa: E731
    m2 = [[R("random "), B(f"×{sp['split_random']}")],
          [R("LOSO "), B(f"×{sp['loso']}")],
          [R("ws-LOSO "), B(f"×{sp['wsloso']}")],
          [R("unseen strategy", TEAL)],
          [R("LODO "), B(f"×{sp['lodo']}")],
          [R("unseen source", TEAL)]]
    m3 = [[B("M1 "), R("TF-IDF+LR")], [B("M2 "), R("TF-IDF+SVM")], [B("M3 "), R("DistilBERT")],
          [B("PAI "), R("ProtectAI")], [B("PG "), R("Prompt Guard")]]
    m4 = [[B("1% FPR")], [R(f"on {n['calibration']:,} benign")], [R("calibration rows")], [R("never re-tuned", TEAL)]]

    # M1 graphic: one stacked bar of all rows, labels with leader lines
    src = n["sources"]
    segs = [(f"{k}", src[k], c) for k, c in zip(["deepset", "gandalf", "jailbreak", "tensortrust"],
                                                  ["#F9B4AB", CORAL, "#C9473A", "#8E2A20"])]
    segs += [("benign", n["benign"], TEAL), ("calibration", n["calibration"], "#A9DDE0"),
             ("NotInject", n["notinject"], NAVY)]
    labels = [[R(k + " "), B(f"{v:,}")] for k, v, _ in segs]
    lab_w = max(probe.runs_width(l, LBL) for l in labels)
    brk = [[B(f"{n['main']:,}")], [R("main")]]
    brk_w = max(probe.runs_width(l, LBL) for l in brk)
    bar_w, lead = 9.0, 7.0
    m1_w = pad + brk_w + 3 + 2.5 + bar_w + lead + lab_w + pad

    def need(lines, title, asset):
        return max(max(probe.runs_width(l, LBL) for l in lines),
                   probe.width(title, BODY, "bold") + 3 + AW.get(asset, A)) + 2 * pad
    blocks = [("M1", "Data", None, m1_w), ("M2", "Splits", m2, need(m2, "Splits", "M2")),
              ("M3", "Models", m3, need(m3, "Models", "M3")), ("M4", "Threshold", m4, need(m4, "Threshold", "M4"))]
    total = sum(b[3] for b in blocks) + 3 * agap
    assert total <= W, f"F-Method blocks too wide: {total:.1f} mm"
    extra = (W - total) / 4
    blocks = [(a, t, c, w + extra) for a, t, c, w in blocks]

    head = pad + A + 2
    bar_h = len(segs) * p24
    step_h = max(head + bar_h + pad, max(head + len(c) * p24 + pad for _, _, c, _ in blocks if c))
    bus = 9.0
    out_h = 2 * pad + 2 * p24 + 2
    H = step_h + bus + out_h
    plt.close(probe.fig)
    cv = Canvas(W, H, "F_Method")

    x = 0.0
    xs = []
    for i, (asset, title, lines, w) in enumerate(blocks):
        xs.append((x, w))
        box = (x, 0, x + w, step_h)
        cv.rect(x, 0, w, step_h, LIGHT, CARD_EDGE, 1.2, r=2.5)
        aw = AW.get(asset, A)
        cv.image(asset, x + w - pad - aw, pad, aw, A)
        cv.text(x + pad, pad + p28 * 0.78, title, BODY, NAVY, "bold", box=box)
        if lines:
            for k, ln in enumerate(lines):
                cv.runs(x + pad, head + k * p24 + p24 * 0.78, ln, LBL, box)
        if i < 3:
            cv.arrow(x + w + 0.8, step_h / 2, x + w + agap - 0.8, step_h / 2)
        x += w + agap

    # M1 stacked bar
    x0, w = xs[0]
    box = (x0, 0, x0 + w, step_h)
    bx = x0 + pad + brk_w + 3 + 2.5
    tot = sum(v for _, v, _ in segs)
    yb = head + 0.25 * p24
    hb = bar_h - 0.5 * p24
    ycur, mids = yb, []
    for k, v, c in segs:
        hh = hb * v / tot
        cv.ax.add_patch(Rectangle((bx, ycur), bar_w, hh, fc=c, ec="white", lw=0.6, zorder=3))
        mids.append(ycur + hh / 2)
        ycur += hh
    for k, (lab, m) in enumerate(zip(labels, mids)):
        yl = head + k * p24 + p24 / 2
        cv.line([bx + bar_w, bx + bar_w + 2, bx + bar_w + lead - 1.5], [m, m, yl], GREY, 1.2)
        cv.runs(bx + bar_w + lead, yl + 0.36 * LBL * PT, lab, LBL, box)
    # bracket for the main set (attacks + benign)
    main_end = yb + hb * (n["main"]) / tot
    bxk = bx - 2.5
    cv.line([bxk + 1.5, bxk, bxk, bxk + 1.5], [yb, yb, main_end, main_end], NAVY, 2.0)
    ym = (yb + main_end) / 2
    for k, ln in enumerate(brk):
        cv.runs(bxk - 2 - cv.runs_width(ln, LBL), ym + (k - 0.5) * p24 + 0.36 * LBL * PT, ln, LBL, box)

    # outputs: bus from the threshold block, three colour-coded RQ boxes
    outs = [("O1", "RQ1", "RQ1 · Generalization", f"FNR on {n['n_splits']} splits"),
            ("O2", "RQ2", "RQ2 · Evasion", f"{n['test_rewrites']:,} test rewrites"),
            ("O3", "RQ3", "RQ3 · Over-flagging", f"FPR on {n['notinject']} NotInject")]
    ow = (W - 2 * 6) / 3
    yo = step_h + bus
    x4, w4 = xs[3]
    ybus = step_h + bus / 2
    cv.line([x4 + w4 / 2, x4 + w4 / 2], [step_h, ybus], NAVY, 3.5)
    cv.line([ow / 2, x4 + w4 / 2], [ybus, ybus], NAVY, 3.5)
    for i, (asset, rq, t1, t2) in enumerate(outs):
        ox = i * (ow + 6)
        cv.arrow(ox + ow / 2, ybus, ox + ow / 2, yo - 0.3, RQ[rq])
        box = (ox, yo, ox + ow, yo + out_h)
        cv.rect(ox, yo, ow, out_h, "white", RQ[rq], 3.0, r=2.5)
        cv.image(asset, ox + pad, yo + pad, out_h - 2 * pad, out_h - 2 * pad)
        tx = ox + pad + out_h - 2 * pad + 4
        cv.text(tx, yo + pad + 1 + p24 * 0.78, t1, LBL, RQ[rq], "bold", box=box)
        cv.text(tx, yo + pad + 1 + p24 * 1.78, t2, LBL, INK, box=box)
    cv.save("F_Method")


def main() -> None:
    setup_fonts()
    n = load_numbers()
    f_method(n)
    f_rq2(n)


if __name__ == "__main__":
    main()
