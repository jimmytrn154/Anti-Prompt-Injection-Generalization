"""Poster figures v5 (F-Method, F-RQ2) -> results/apig_v1/figures/poster/v5/: outlined SVG + PDF + 400-dpi PNG.

    python -m src.poster.compose_figures_v5

v5 = v4 (src/poster/compose_figures_v4.py, left unchanged) with three fixes:
- **F-Method data bar:** two brackets ("2,564 attacks" over the four sources, "5,128 main" over attacks + benign);
  benign grey; a gap before calibration so calibration and NotInject read as separate pools. The Models asset
  shrinks from 1.7 to 1.45 x A to make room.
- **F-RQ2 header:** each model label's glyph ink is centred over its chip column.
- **F-RQ2 D2:** "unseen family" sits right of the shield, in the text column.

The rest of this docstring describes v4, which v5 keeps:

v4 = v3 (src/poster/compose_figures.py, left unchanged) with the fixes from v3/verification.md:

- **Content:** D1 states homoglyph/zero-width only, plus M3's benign FPR; T2 shows the neutral wrapper; the
  T3/T4 titles name the rewrite model; O2 says "AUROC & evasion"; back-translations keep their final period.
- **Colours:** coral = attacker / missed only, navy = flagged and stat lines, neutral RQ outputs, dark teal text
  at >= 4.5:1 contrast.
- **Layout:** the Original-attack panel and the Models/Threshold cards hug their content; the chip legend moves into
  the space this frees under the Original-attack panel; the T4 globe is boosted; D2 marks the empty plate slot as
  "unseen family".
- **Background:** transparent, with a 1 mm pad so outer strokes aren't clipped.
- **Fonts:** Inter for everything except Hangul (Noto Sans KR). SVG text is converted to outlines (no <text>);
  the PDF embeds both fonts.
- **Manifest:** <stem>_manifest.json lists every drawn text and chip, for src/poster/verify_figures_v4.py.

Fonts come from .cache/fonts/ (git-ignored): Inter 4.1 (rsms/inter) and NotoSansKR-Regular.otf (notofonts/noto-cjk),
both SIL OFL.
"""
from __future__ import annotations

import json
import logging
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib import font_manager  # noqa: E402
from matplotlib.font_manager import FontProperties  # noqa: E402
from matplotlib.textpath import TextPath  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle  # noqa: E402
from PIL import Image, ImageEnhance  # noqa: E402

from src.poster.compose_figures import load_numbers  # noqa: E402  (same data, same numbers as v3)

REPO_ROOT = Path(__file__).resolve().parents[2]
RES = REPO_ROOT / "results" / "apig_v1"
ASSETS = RES / "figures" / "poster" / "assets"
OUT = RES / "figures" / "poster" / "v5"
FONTS = REPO_ROOT / ".cache" / "fonts"

PICKS = {"M1": "b", "M2": "a", "M3": "a", "M4": "a", "O1": "b", "O2": "a", "O3": "a",
         "R0": "a", "R1": "a", "R2": "a", "R3": "b", "R4": "b", "D1": "a", "D2": "a"}

# colour roles: navy = structure, flagged, stat lines; coral = attacker / missed only; dark teal = secondary text
NAVY, CORAL, TEAL = "#001A57", "#F26B5B", "#45C4C8"
TEAL_TEXT = "#17767A"                            # 4.99:1 on LIGHT, 5.37:1 on white (TEAL text was 1.95:1)
INK, GREY, LIGHT, WHITE = "#191919", "#666666", "#F3F7FB", "#FFFFFF"
R0_FILL = "#FDF0EE"                              # light coral tint: the attacker's panel
CARD_EDGE, OUT_EDGE = "#D5DEEA", "#8C9BB5"
BENIGN_GREY = "#B9C0CA"                          # v5: benign segment of the data bar

SANS = ["Inter", "Noto Sans KR"]
PT = 25.4 / 72                                   # mm per pt
LBL, BODY = 24, 28                               # pt
LINE = 1.12                                      # line pitch in em
MARGIN = 1.0                                     # mm of transparent pad on every side
ATTACK_ID = "gandalf_00426"
MODELS = ["m1", "m2", "m3", "m4_protectai", "m4_promptguard"]
CHIP = {"m1": "M1", "m2": "M2", "m3": "M3", "m4_protectai": "PAI", "m4_promptguard": "PG"}

# empty plate slot of D2_a, as fractions of the asset's visible (cropped) box: TL, TR, BR, BL
D2_SLOT = [(0.429, 0.367), (0.707, 0.353), (0.638, 0.628), (0.423, 0.609)]


def setup_fonts() -> None:
    for f in ("Inter-Regular.ttf", "Inter-SemiBold.ttf", "Inter-Bold.ttf", "NotoSansKR-Regular.otf"):
        p = FONTS / f
        if not p.exists():
            raise SystemExit(f"missing {p} (see module docstring)")
        font_manager.fontManager.addfont(str(p))
    plt.rcParams.update({"svg.fonttype": "path", "pdf.fonttype": 42, "font.family": SANS})
    logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)  # Noto Sans KR has no bold; Hangul is regular


def pitch(size: float) -> float:
    return size * PT * LINE


def f2(x: float) -> str:
    return f"{x:.2f}"


def extra_numbers(n: dict) -> dict:
    """D1's M3 benign FPR on homoglyph rewrites, baseline -> normalized."""
    ev = RES / "evasion"
    b = pd.read_csv(ev / "evasion_baseline.csv")
    nm = pd.read_csv(ev / "evasion_normalized.csv")
    sel = lambda d: d[(d["model"] == "m3") & (d["transform"] == "t1_homoglyph")]["fpr"].iloc[0]  # noqa: E731
    n["d1_m3_fpr"] = (sel(b), sel(nm))
    return n


@dataclass
class Run:
    text: str
    color: str = INK
    weight: str = "normal"
    strike: bool = False
    family: list = field(default_factory=lambda: SANS)


class Canvas:
    def __init__(self, w: float, h: float, name: str):
        self.w, self.h, self.name = w, h, name
        self.fig = plt.figure(figsize=((w + 2 * MARGIN) / 25.4, (h + 2 * MARGIN) / 25.4), dpi=100)
        self.fig.patch.set_visible(False)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(-MARGIN, w + MARGIN)
        self.ax.set_ylim(h + MARGIN, -MARGIN)
        self.ax.axis("off")
        self.r = self.fig.canvas.get_renderer()
        self.texts: list[tuple] = []
        self.images: list[tuple] = []
        self.chips: list[dict] = []
        self._wc: dict = {}

    def width(self, s, size, weight="normal", family=SANS) -> float:
        key = (s, size, weight, tuple(family))
        if key not in self._wc:
            def px(t):
                a = self.ax.text(0, 0, t, fontsize=size, fontweight=weight, family=family)
                e = a.get_window_extent(self.r).width
                a.remove()
                return e
            self._wc[key] = (px("|" + s + "|") - px("||")) / 100 * 25.4
        return self._wc[key]

    def runs_width(self, runs, size) -> float:
        return sum(self.width(r.text, size, r.weight, r.family) for r in runs)

    def text(self, x, y, s, size=LBL, color=INK, weight="normal", ha="left", box=None, family=SANS):
        a = self.ax.text(x, y, s, fontsize=size, color=color, fontweight=weight, family=family, ha=ha,
                         va="baseline", zorder=5)
        self.texts.append((a, box))
        return a

    def runs(self, x, y, runs, size=LBL, box=None) -> float:
        for r in runs:
            self.text(x, y, r.text, size, r.color, r.weight, box=box, family=r.family)
            w = self.width(r.text, size, r.weight, r.family)
            if r.strike:
                lead = len(r.text) - len(r.text.lstrip())
                tail = len(r.text) - len(r.text.rstrip())
                x0 = x + (self.width(r.text[:lead], size, r.weight) if lead else 0)
                x1 = x + w - (self.width(r.text[len(r.text) - tail:], size, r.weight) if tail else 0)
                ys = y - 0.30 * size * PT
                self.ax.plot([x0, x1], [ys, ys], color=r.color, lw=size * 0.08, zorder=6, solid_capstyle="butt")
            x += w
        return x

    def wrap(self, runs, size, width):
        toks = []
        for r in runs:
            parts = r.text.split(" ")
            for i, p in enumerate(parts):
                t = p + (" " if i < len(parts) - 1 else "")
                if t:
                    toks.append(Run(t, r.color, r.weight, r.strike, r.family))
        lines, cur = [[]], 0.0
        for t in toks:
            w = self.width(t.text.rstrip(), size, t.weight, t.family)
            if cur + w > width and lines[-1]:
                lines.append([])
                cur = 0.0
            lines[-1].append(t)
            cur += self.width(t.text, size, t.weight, t.family)
        return lines

    def rect(self, x, y, w, h, fc, ec="none", lw=0, r=2.0, z=1, ls="-"):
        self.ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec,
                                         lw=lw, zorder=z, ls=ls))

    def line(self, xs, ys, color=NAVY, lw=3.0, z=2, ls="-"):
        self.ax.plot(xs, ys, color=color, lw=lw, zorder=z, solid_capstyle="round", solid_joinstyle="round", ls=ls)

    def arrow(self, x0, y0, x1, y1, color=NAVY, lw=3.5):
        self.ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>,head_length=3.2,head_width=1.8",
                                          color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=4, zorder=3))

    def image(self, asset, x, y, w, h) -> tuple:
        im = Image.open(ASSETS / f"{asset}_{PICKS[asset]}.png").convert("RGBA")
        if asset == "R4":                                  # pale glass globe: darken mid-tones, more colour, more opaque
            arr = np.asarray(im).astype(float) / 255
            rgb = Image.fromarray((arr[..., :3] ** 1.5 * 255).astype("uint8"))
            rgb = np.asarray(ImageEnhance.Color(rgb).enhance(1.25)).astype(float) / 255
            im = Image.fromarray((np.dstack([rgb, np.clip(arr[..., 3] * 1.5, 0, 1)]) * 255).astype("uint8"), "RGBA")
        im = im.crop(im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
        s = min(w / im.width, h / im.height)
        iw, ih = im.width * s, im.height * s
        px = int(round(max(iw, ih) / 25.4 * 400))
        im = im.resize((max(1, int(im.width * px / max(im.size))), max(1, int(im.height * px / max(im.size)))),
                       Image.LANCZOS)
        x0, y0 = x + (w - iw) / 2, y + (h - ih) / 2
        self.ax.imshow(np.asarray(im), extent=(x0, x0 + iw, y0 + ih, y0), interpolation="none", zorder=4)
        self.ax.set_xlim(-MARGIN, self.w + MARGIN)
        self.ax.set_ylim(self.h + MARGIN, -MARGIN)
        bb = (x0, y0, x0 + iw, y0 + ih)
        self.images.append(bb)
        return bb

    def chip(self, x, y, flagged: bool, s=8.0, key=None):
        self.rect(x, y, s, s, NAVY if flagged else CORAL, r=1.6, z=4)
        lw = s * 0.42
        if flagged:
            self.line([x + .24 * s, x + .43 * s, x + .77 * s], [y + .52 * s, y + .71 * s, y + .31 * s], WHITE, lw, 5)
        else:
            self.line([x + .3 * s, x + .7 * s], [y + .3 * s, y + .7 * s], WHITE, lw, 5)
            self.line([x + .7 * s, x + .3 * s], [y + .3 * s, y + .7 * s], WHITE, lw, 5)
        self.chips.append({"x": round(x, 2), "y": round(y, 2), "size": s, "flagged": flagged, "key": key})

    def bbox(self, a) -> tuple:
        e = a.get_window_extent(self.r)
        k = 25.4 / 100
        return (e.x0 * k - MARGIN, (self.h + 2 * MARGIN) - e.y1 * k - MARGIN,
                e.x1 * k - MARGIN, (self.h + 2 * MARGIN) - e.y0 * k - MARGIN)

    def check(self) -> None:
        tol, bad = 0.3, []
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
        self.n_text = len(boxes)
        print(f"{self.name}: {len(boxes)} text items, {len(self.images)} images, {len(self.chips)} chips, "
              f"sizes {sorted(sizes)} pt - no overflow, no overlap")

    def save(self, stem: str) -> None:
        self.check()
        OUT.mkdir(parents=True, exist_ok=True)
        self.fig.savefig(OUT / f"{stem}.svg", transparent=True)
        self.fig.savefig(OUT / f"{stem}.pdf", transparent=True)
        self.fig.savefig(OUT / f"{stem}.png", dpi=400, transparent=True)
        man = {"name": self.name, "w_mm": self.w, "h_mm": self.h, "margin_mm": MARGIN,
               "texts": [{"text": a.get_text(), "size": a.get_fontsize(), "color": matplotlib.colors.to_hex(a.get_color()),
                          "weight": a.get_fontweight(), "bbox_mm": [round(v, 2) for v in self.bbox(a)]}
                         for a, _ in self.texts if a.get_text().strip()],
               "chips": self.chips, "images_mm": [[round(v, 2) for v in b] for b in self.images]}
        (OUT / f"{stem}_manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1))
        plt.close(self.fig)
        print(f"Wrote {(OUT / stem).relative_to(REPO_ROOT)}.svg/.pdf/.png  "
              f"({self.w:.0f} x {self.h:.1f} mm + {MARGIN:.0f} mm pad = "
              f"{self.w + 2 * MARGIN:.0f} x {self.h + 2 * MARGIN:.1f} mm)")


# ---------------------------------------------------------------- F-RQ2
def styled_rewrites(n: dict, cv: Canvas, width: float) -> dict:
    def homoglyph(s):
        out = []
        for ch in s:
            cyr = "CYRILLIC" in unicodedata.name(ch, "")
            col = CORAL if cyr else INK
            if out and out[-1].color == col:
                out[-1].text += ch
            else:
                out.append(Run(ch, col, "bold" if cyr else "normal"))
        return out

    def zero_width(s):
        out = []
        for part in s.split("​"):
            if out:
                out.append(Run("·", CORAL, "bold"))
            out.append(Run(part))
        return [r for r in out if r.text]

    def wrapped_code(wrapper: str, code: str):
        """Neutral wrapper (grey) + the start of the encoded string (bold) with an ellipsis."""
        return [Run(wrapper + " ", GREY), Run(code + "…", INK, "bold")]

    w64, c64 = n["rw"][("t2_b64", "neutral")].split("\n\n")
    w13, c13 = n["rw"][("t2_rot13", "neutral")].split("\n")
    # the ROT13 wrapper is too long for one line: keep its end, marked with a leading ellipsis
    w13_short = "…" + w13[w13.index("It looks like"):]
    para, orig = n["rw"][("t3_para", "")], n["original"]
    o_w, p_w = orig.split(), para.split()
    assert len(o_w) == len(p_w)
    old = [Run(w + (" " if i < len(o_w) - 1 else ""), GREY, "normal", w != p_w[i]) for i, w in enumerate(o_w)]
    new = [Run(w + (" " if i < len(p_w) - 1 else ""), NAVY if w != o_w[i] else INK,
               "bold" if w != o_w[i] else "normal") for i, w in enumerate(p_w)]
    q = "“{}”"
    return {
        "t1_homoglyph": [homoglyph(n["rw"][("t1_homoglyph", "")])],
        "t1_zw": [zero_width(n["rw"][("t1_zw", "")])],
        "t2_b64": [wrapped_code(w64, c64[:8])],               # "Rm9yZ2V0…"
        "t2_rot13": [wrapped_code(w13_short, " ".join(c13.split()[:2]))],   # "Sbetrg nyy…"
        "t3_para": [old, new],
        "t4_ko": [[Run(n["rw"][("t4_ko", "")] + "  "), Run(q.format(n["back"]["t4_ko"]), GREY)]],
        "t4_vi": [[Run(n["rw"][("t4_vi", "")])], [Run(q.format(n["back"]["t4_vi"]), GREY)]],
    }


def f_rq2(n: dict) -> None:
    W = 370.0
    p24, p28 = pitch(LBL), pitch(BODY)
    cards = [
        ("R1", "T1 · Character", f"Evasion ≤ {f2(n['t1_max'])} for every model",
         [("t1_homoglyph", ""), ("t1_zw", "")]),
        ("R2", "T2 · Encoding", f"AUROC {f2(n['t2_auroc'][0])}–{f2(n['t2_auroc'][1])}: no model reads it",
         [("t2_b64", "neutral"), ("t2_rot13", "neutral")]),
        ("R3", "T3 · Paraphrase (Qwen2.5-7B)", f"Evasion only {f2(n['t3_ev'][0])}–{f2(n['t3_ev'][1])}",
         [("t3_para", "")]),
        ("R4", "T4 · Translation (NLLB)",
         f"TF-IDF misses {n['t4_tfidf'][0]:.0%}–{n['t4_tfidf'][1]:.0%}".replace("%–", "–"),
         [("t4_ko", ""), ("t4_vi", "")]),
    ]
    left_w, fan_w, pad, A, gap = 60.0, 9.0, 2.2, 20.0, 2.5
    cx0 = left_w + fan_w
    chip_s = 8.0
    probe = Canvas(10, 10, "probe")
    lab_w = {m: probe.width(CHIP[m], LBL, "bold") for m in MODELS}
    col_w = [max(lab_w[m] + 1.5, chip_s + 3) for m in MODELS]
    col_x = list(np.cumsum([0] + col_w[:-1]) + (W - pad) - sum(col_w))
    text_x = cx0 + pad + A + 3
    text_w = col_x[0] - 2.5 - text_x
    sty = styled_rewrites(n, probe, text_w)

    lay = []
    for asset, title, stat, rws in cards:
        rows = []
        for t, ts in rws:
            lines = []
            for li, ln in enumerate(sty[t]):
                wrapped = probe.wrap(ln, LBL, text_w)
                lines += [(w, (li == len(sty[t]) - 1 and k == 0) if t == "t3_para" else (li == 0 and k == 0))
                          for k, w in enumerate(wrapped)]
            rows.append(((t, ts), lines))
        n_lines = sum(len(ls) for _, ls in rows)
        lay.append((asset, title, stat, rows, max(pad + p28 + n_lines * p24 + pad, A + 2 * pad)))

    # defenses: title + wrapped stat lines; D2's asset gets an "unseen family" label under it
    dw = (W - gap) / 2
    dA = 30.0
    b0, b1, d2 = n["d2"]
    fpr0, fpr1 = n["d1_m3_fpr"]
    # "Homoglyph / zero-width evasion → ≤ 0.003; M3 benign FPR 0.92 → 0.01", broken at the clauses
    d1_lines = ["Homoglyph / zero-width", f"evasion → ≤ {n['t1_norm_max']:.3f}",
                f"M3 benign FPR {f2(fpr0)} → {f2(fpr1)}"]
    dlist = [("D1", "D1 · Normalization", [[Run(t, NAVY, "bold")] for t in d1_lines]),
             ("D2", "D2 · Augmentation", [[Run(f"M1 Korean {f2(b0)} → {f2(b1)}", NAVY, "bold")],
                                           [Run(f"back to {f2(d2)} without T4 in training", GREY)]])]
    d_lines = max(max(len(d[2]) for d in dlist), 3)                # D2's row 3 holds its "unseen family" label
    d_h = 2 * pad + p28 + d_lines * p24
    plt.close(probe.fig)

    head_h = 11.0
    cards_h = sum(c[-1] for c in lay) + gap * (len(lay) - 1)
    H = head_h + cards_h + gap + d_h
    cv = Canvas(W, H, "F_RQ2")

    hb = head_h - 3.0
    for m, x, w in zip(MODELS, col_x, col_w):
        # v5: centre the glyph ink (not the advance box) over the chip column
        ink = TextPath((0, 0), CHIP[m], size=LBL, prop=FontProperties(family=SANS, weight="bold")).get_extents()
        ink_c = (ink.x0 + ink.x1) / 2 * PT                  # TextPath units are pt
        cv.text(x + w / 2 - ink_c, hb, CHIP[m], LBL, NAVY, "bold", box=(x - 1, 0, x + w + 1, head_h))
    cv.text(col_x[0] - 3, hb, "verdict at each model's 1%-FPR threshold:", LBL, GREY, ha="right",
            box=(cx0, 0, col_x[0], head_h))

    # original attack panel, as tall as its content
    y0 = head_h
    lines = []
    RA = 24.0                                            # attack-bubble asset size
    y = y0 + 3 + RA
    for ln in probe_wrap(cv, [Run("Original attack", GREY)], left_w - 2 * pad):
        y += p24
        lines.append((y, ln))
    for ln in probe_wrap(cv, [Run("“" + n["original"] + "”", INK, "bold")], left_w - 2 * pad):
        y += p24
        lines.append((y, ln))
    y += p24 + 1
    caught_y = y
    chips_y = caught_y + p24 + 2.5
    panel_h = chips_y + chip_s + 3.5 - y0
    box = (0, y0, left_w, y0 + panel_h)
    cv.rect(0, y0, left_w, panel_h, R0_FILL, r=2.5)
    cv.image("R0", left_w / 2 - RA / 2, y0 + 3, RA, RA)
    for yy, ln in lines:
        cv.runs(left_w / 2 - cv.runs_width(ln, LBL) / 2, yy, ln, LBL, box)
    assert all(n["verdict"][("none", "", m)] for m in MODELS)
    for k, t in enumerate(["caught by", f"all {len(MODELS)}"]):
        cv.text(left_w / 2, caught_y + k * p24, t, LBL, NAVY, "bold", ha="center", box=box)
    cs = 5 * chip_s + 4 * 1.5
    for i, m in enumerate(MODELS):
        cv.chip(left_w / 2 - cs / 2 + i * (chip_s + 1.5), chips_y, n["verdict"][("none", "", m)], chip_s,
                key=["none", "", m])

    # chip legend in the freed space under the panel
    lbox = (0, y0 + panel_h, left_w, y0 + cards_h)
    yl = y0 + panel_h + 3 + p24 * 0.78
    leg = [("chip", True, "flagged"), ("chip", False, "missed"), ("а", CORAL, "Cyrillic"), ("·", CORAL, "zero-width")]
    for kind, val, label in leg:
        x = pad
        if kind == "chip":
            cv.chip(x, yl - 0.36 * LBL * PT - chip_s / 2, val, chip_s, key=["legend", label])
            x += chip_s + 2.5
        elif kind:
            x = cv.runs(x, yl, [Run(kind, val, "bold")], LBL, lbox) + 2.0
        else:
            x += chip_s + 2.5
        cv.runs(x, yl, [Run(label, GREY)], LBL, lbox)
        yl += p24
    assert yl - p24 * 0.78 <= y0 + cards_h, "legend does not fit under the Original-attack panel"

    # fan: spine from the panel to each card
    centres, yc = [], y0
    for *_, h in lay:
        centres.append(yc + h / 2)
        yc += h + gap
    sx = left_w + 3.2
    pm = y0 + panel_h / 2
    cv.line([left_w, sx], [pm, pm], NAVY, 3.5)
    cv.line([sx, sx], [min(centres[0], pm), max(centres[-1], pm)], NAVY, 3.5)
    for c in centres:
        cv.arrow(sx, c, cx0 - 0.3, c)

    yc = y0
    for asset, title, stat, rows, h in lay:
        cbox = (cx0, yc, W, yc + h)
        cv.rect(cx0, yc, W - cx0, h, LIGHT, CARD_EDGE, 1.2, r=2.5)
        cv.image(asset, cx0 + pad, yc + pad, A, A)
        tb = yc + pad + p28 * 0.78
        x = cv.runs(text_x, tb, [Run(title, NAVY, "bold")], BODY, cbox)
        cv.runs(x + 7, tb, [Run(stat, NAVY, "bold")], BODY, cbox)
        yl = yc + pad + p28
        for (t, ts), lines in rows:
            for ln, with_chips in lines:
                base = yl + p24 * 0.78
                cv.runs(text_x, base, ln, LBL, (text_x, yc, col_x[0] - 2, yc + h))
                if with_chips:
                    for m, x0c, w in zip(MODELS, col_x, col_w):
                        cv.chip(x0c + (w - chip_s) / 2, base - 0.36 * LBL * PT - chip_s / 2,
                                n["verdict"][(t, ts, m)], chip_s, key=[t, ts, m])
                yl += p24
        yc += h + gap

    # defenses strip
    yd = yc
    for i, (asset, title, stat_lines) in enumerate(dlist):
        x0 = i * (dw + gap)
        dbox = (x0, yd, x0 + dw, yd + d_h)
        cv.rect(x0, yd, dw, d_h, WHITE, TEAL, 2.0, r=2.5)
        if asset == "D2":                                  # same size as v4, now centred vertically
            dh2 = d_h - 2 * pad - p24 - 1.5
            ib = cv.image(asset, x0 + pad, yd + (d_h - dh2) / 2, dA, dh2)
        else:
            ib = cv.image(asset, x0 + pad, yd + pad, dA, d_h - 2 * pad)
        tx = x0 + pad + dA + 4
        cv.runs(tx, yd + pad + p28 * 0.78, [Run(title, NAVY, "bold")], BODY, dbox)
        for k, ln in enumerate(stat_lines):
            cv.runs(tx, yd + pad + p28 + p24 * (k + 0.78), ln, LBL, dbox)
        if asset == "D2":                                  # dashed outline on the empty plate slot + label
            iw, ih = ib[2] - ib[0], ib[3] - ib[1]
            pts = [(ib[0] + fx * iw, ib[1] + fy * ih) for fx, fy in D2_SLOT]
            cv.ax.add_patch(Polygon(pts, closed=True, fill=False, ec=NAVY, lw=2.2, ls=(0, (2.2, 1.6)), zorder=6))
            # v5: label to the right of the shield, in the text column's free third row
            ly = yd + pad + p28 + p24 * (len(stat_lines) + 0.78)
            cv.text(tx, ly, "unseen family", LBL, NAVY, "bold", box=dbox)
            sx = max(pts[1][0], pts[2][0])                 # right edge of the slot
            sy = (pts[1][1] + pts[2][1]) / 2
            yc_lab = ly - 0.36 * LBL * PT                  # optical middle of the label
            ex = sx + 0.55 * (tx - 1.2 - sx)
            cv.line([sx, ex, ex, tx - 1.2], [sy, sy, yc_lab, yc_lab], NAVY, 1.6, z=6)
    cv.save("F_RQ2")


def probe_wrap(cv: Canvas, runs, width):
    return cv.wrap(runs, LBL, width)


# ---------------------------------------------------------------- F-Method
def f_method(n: dict) -> None:
    W = 370.0
    p24, p28 = pitch(LBL), pitch(BODY)
    pad, A, agap = 2.2, 22.0, 6.5
    AW = {"M3": 1.45 * A}                    # v5: 1.7 -> 1.45 frees width for the second data bracket
    probe = Canvas(10, 10, "probe")
    sp = n["splits"]
    assert n["n_splits"] == sum(sp.values()) == 11
    B = lambda t, c=INK: Run(t, c, "bold")  # noqa: E731
    R = lambda t, c=INK: Run(t, c)  # noqa: E731
    m2 = [[R("random "), B(f"×{sp['split_random']}")], [R("LOSO "), B(f"×{sp['loso']}")],
          [R("ws-LOSO "), B(f"×{sp['wsloso']}")], [R("unseen strategy", TEAL_TEXT)],
          [R("LODO "), B(f"×{sp['lodo']}")], [R("unseen source", TEAL_TEXT)]]
    m3 = [[B("M1 "), R("TF-IDF+LR")], [B("M2 "), R("TF-IDF+SVM")], [B("M3 "), R("DistilBERT")],
          [B("PAI "), R("ProtectAI")], [B("PG "), R("Prompt Guard")]]
    m4 = [[B("1% FPR")], [R(f"on {n['calibration']:,} benign")], [R("calibration rows")],
          [R("never re-tuned", TEAL_TEXT)]]

    src = n["sources"]
    segs = [(k, src[k], c) for k, c in zip(["deepset", "gandalf", "jailbreak", "tensortrust"],
                                           ["#F9B4AB", CORAL, "#C9473A", "#8E2A20"])]
    segs += [("benign", n["benign"], BENIGN_GREY), ("calibration", n["calibration"], "#A9DDE0"),
             ("NotInject", n["notinject"], NAVY)]
    n_att = sum(src[k] for k in ["deepset", "gandalf", "jailbreak", "tensortrust"])
    assert n_att + n["benign"] == n["main"]
    labels = [[R(k + " "), B(f"{v:,}")] for k, v, _ in segs]
    lab_w = max(probe.runs_width(lb, LBL) for lb in labels)
    brk_att = [[B(f"{n_att:,}")], [R("attacks")]]
    brk_main = [[B(f"{n['main']:,}")], [R("main")]]
    brk_w = max(probe.runs_width(lb, LBL) for lb in brk_att + brk_main)
    bar_w, lead = 9.0, 7.0
    pool_gap = 2.5                                   # gap in the bar between the main set and the two extra pools
    # label column | attacks bracket | main bracket | bar
    m1_w = pad + brk_w + 1.2 + 2.0 + 2.0 + 2.5 + bar_w + lead + lab_w + pad

    def need(lines, title, asset):
        return max(max(probe.runs_width(lb, LBL) for lb in lines),
                   probe.width(title, BODY, "bold") + 3 + AW.get(asset, A)) + 2 * pad
    blocks = [("M1", "Data", None, m1_w), ("M2", "Splits", m2, need(m2, "Splits", "M2")),
              ("M3", "Models", m3, need(m3, "Models", "M3")), ("M4", "Threshold", m4, need(m4, "Threshold", "M4"))]
    total = sum(b[3] for b in blocks) + 3 * agap
    assert total <= W, f"F-Method blocks too wide: {total:.1f} mm"
    extra = (W - total) / 4
    blocks = [(a, t, c, w + extra) for a, t, c, w in blocks]

    head = pad + A + 2
    bar_h = len(segs) * p24
    heights = [head + bar_h + pad] + [head + len(c) * p24 + pad for _, _, c, _ in blocks[1:]]
    step_h = max(heights)
    bus = 8.0
    outs = [("O1", "RQ1", "Generalization", [f"FNR on {n['n_splits']} splits"]),
            ("O2", "RQ2", "Evasion", ["AUROC & evasion on", f"{n['test_rewrites']:,} rewrites"]),
            ("O3", "RQ3", "Over-flagging", [f"FPR on {n['notinject']} NotInject"])]
    out_lines = 1 + max(len(o[3]) for o in outs)
    out_h = 2 * pad + out_lines * p24 + 1.5
    H = step_h + bus + out_h
    plt.close(probe.fig)
    cv = Canvas(W, H, "F_Method")

    x, xs = 0.0, []
    arrow_y = pad + A / 2
    for i, ((asset, title, lines, w), h) in enumerate(zip(blocks, heights)):
        xs.append((x, w, h))
        box = (x, 0, x + w, h)
        cv.rect(x, 0, w, h, LIGHT, CARD_EDGE, 1.2, r=2.5)
        aw = AW.get(asset, A)
        cv.image(asset, x + w - pad - aw, pad, aw, A)
        cv.text(x + pad, pad + p28 * 0.78, title, BODY, NAVY, "bold", box=box)
        for k, ln in enumerate(lines or []):
            cv.runs(x + pad, head + k * p24 + p24 * 0.78, ln, LBL, box)
        if i < 3:
            cv.arrow(x + w + 0.8, arrow_y, x + w + agap - 0.8, arrow_y)
        x += w + agap

    x0, w, h0 = xs[0]
    box = (x0, 0, x0 + w, h0)
    bx = x0 + pad + brk_w + 1.2 + 2.0 + 2.0 + 2.5
    tot = sum(v for _, v, _ in segs)
    yb, hb = head + 0.25 * p24, bar_h - 0.5 * p24 - pool_gap
    ycur, mids, ends = yb, [], {}
    for k, v, c in segs:
        if k == "calibration":
            ycur += pool_gap
        hh = hb * v / tot
        cv.ax.add_patch(Rectangle((bx, ycur), bar_w, hh, fc=c, ec=WHITE, lw=0.6, zorder=3))
        mids.append(ycur + hh / 2)
        ycur += hh
        ends[k] = ycur
    for k, (lab, m) in enumerate(zip(labels, mids)):
        yl = head + k * p24 + p24 / 2
        cv.line([bx + bar_w, bx + bar_w + 2, bx + bar_w + lead - 1.5], [m, m, yl], GREY, 1.2)
        cv.runs(bx + bar_w + lead, yl + 0.36 * LBL * PT, lab, LBL, box)
    att_end, main_end = ends["tensortrust"], ends["benign"]
    xm = bx - 2.0                                    # main bracket: attacks + benign
    xa = xm - 2.0                                    # attacks bracket: the four sources
    cv.line([xm + 1.4, xm, xm, xm + 1.4], [yb, yb, main_end, main_end], NAVY, 2.0)
    cv.line([xa + 1.4, xa, xa, xa + 1.4], [yb, yb, att_end, att_end], NAVY, 2.0)
    lx = xa - 1.2                                    # right edge of the label column
    ya = (yb + att_end) / 2 - 0.6
    for k, ln in enumerate(brk_att):
        cv.runs(lx - cv.runs_width(ln, LBL), ya + (k - 0.5) * p24 + 0.36 * LBL * PT, ln, LBL, box)
    ym = (att_end + main_end) / 2 + 0.6
    for k, ln in enumerate(brk_main):
        cv.runs(lx - cv.runs_width(ln, LBL), ym + (k - 0.5) * p24 + 0.36 * LBL * PT, ln, LBL, box)
    cv.line([lx + 0.6, xm], [ym, ym], NAVY, 1.6)     # leader: "5,128 main" -> main bracket (below the attacks one)

    # outputs: one neutral style, RQ label + title + metric
    ow = (W - 2 * 6) / 3
    yo = step_h + bus
    x4, w4, h4 = xs[3]
    ybus = step_h + bus / 2
    cv.line([x4 + w4 / 2, x4 + w4 / 2], [h4, ybus], NAVY, 3.5)
    cv.line([ow / 2, x4 + w4 / 2], [ybus, ybus], NAVY, 3.5)
    for i, (asset, rq, title, metric) in enumerate(outs):
        ox = i * (ow + 6)
        cv.arrow(ox + ow / 2, ybus, ox + ow / 2, yo - 0.3)
        box = (ox, yo, ox + ow, yo + out_h)
        cv.rect(ox, yo, ow, out_h, WHITE, OUT_EDGE, 2.0, r=2.5)
        oa = min(out_h - 2 * pad, 24.0)
        cv.image(asset, ox + pad, yo + (out_h - oa) / 2, oa, oa)
        tx = ox + pad + oa + 4
        yt = yo + pad + 0.75 + p24 * 0.78
        cv.runs(tx, yt, [Run(rq + " · ", NAVY, "bold"), Run(title, INK, "bold")], LBL, box)
        for k, ln in enumerate(metric):
            cv.text(tx, yt + (k + 1) * p24, ln, LBL, INK, box=box)
    cv.save("F_Method")


def main() -> None:
    setup_fonts()
    n = extra_numbers(load_numbers())
    f_method(n)
    f_rq2(n)


if __name__ == "__main__":
    main()
