"""Poster figures v7 (F-Method, F-RQ2) -> results/apig_v1/figures/poster/v7/: outlined SVG + PDF + 400-dpi PNG.

    python -m src.poster.compose_figures_v7

v7 = v6 with three changes (same canvases, so the placement is unchanged):

- **Icons:** each figure uses the largest icon that fits in every card's top-right corner without touching text or
  chips (one size per figure, computed below and written to the manifest). In F-RQ2 the chip row under the title
  caps it; in F-Method the three output cards' titles and metrics cap it. "Cyrillic look-alikes" moves from the T1
  body line to the T1 title row, which frees the width the original-attack panel needs (agreed with the user).
- **Original-attack panel:** "Original attack" on one line (28 pt bold if it fits, else 24 pt bold), the quote over
  2-3 lines chosen to have the fewest one-word lines and then the shortest longest line, then "caught by all 5" and
  its chips.
- **D2:** the dashed empty-slot outline is thicker with a white underlay, and the "unseen family" leader ends exactly
  at the midpoint of the slot's left edge.

The rest of this docstring is v6's.

v6 restyles v5 (src/poster/compose_figures_v5.py, left unchanged) for a cleaner look on the same canvases
(370 x 137.1 mm and 370 x 212.1 mm):

- **Type:** exactly two sizes, 28 pt titles and 24 pt everything else; bold only for titles and at most one key token
  per line; baselines 1.35 x the font size apart.
- **Cards:** 5 mm padding, 4 mm gutters; every text in a card starts at the same inner edge; every card that has an
  icon shows it at the same size in the same place (top right, beside the title); one arrow style.
- **Content:** F-RQ2 drops the stat lines and shows one example per rewrite family (two for T4: Korean with its
  back-translation, and Vietnamese). D1/D2 describe the defenses without numbers. F-Method shows the data as four
  pools, the splits as strategies/sources, and the outputs without counts. The trims were agreed with the user
  because the full v5 content does not fit these canvases at this spacing.

Measured layout values (card heights, the vertical padding F-RQ2 can afford) are printed by the run and written to
<stem>_manifest.json together with every text, its block id and card, for src/poster/verify_figures_v6.py.
"""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

import matplotlib
import numpy as np
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
from matplotlib.textpath import TextPath

from src.poster import compose_figures_v5 as v5
from src.poster.compose_figures_v5 import (CARD_EDGE, CORAL, GREY, INK, LIGHT, NAVY, PT, TEAL_TEXT, WHITE, Run,
                                           extra_numbers, load_numbers, setup_fonts)

REPO_ROOT = Path(__file__).resolve().parents[2]
OUT = REPO_ROOT / "results" / "apig_v1" / "figures" / "poster" / "v7"

TITLE, BODY = 28, 24                     # pt; the only two sizes
LH = 1.35                                # baseline pitch / font size
P24 = BODY * PT * LH                     # 11.43 mm
PAD, GUT = 5.0, 4.0                      # card padding, gutter (mm)
ICON = 12.0                              # v6 icon box; v7 sets the size per figure (see f_rq2 / f_method)
IG = 2.5                                 # min gap between an icon and text or chips (mm)
CHIP = 8.0
W_RQ2, H_RQ2 = 370.0, 212.1
W_M, H_M = 370.0, 137.1
BENIGN_GREY = "#B9C0CA"
MODELS = ["m1", "m2", "m3", "m4_protectai", "m4_promptguard"]
LAB = {"m1": "M1", "m2": "M2", "m3": "M3", "m4_protectai": "PAI", "m4_promptguard": "PG"}


class Canvas(v5.Canvas):
    """v5 canvas + block ids, card rectangles, one arrow style and a v6 manifest."""

    def __init__(self, w, h, name):
        super().__init__(w, h, name)
        self.blk = None
        self.blocks: list = []           # parallel to self.texts
        self.cards: list = []            # (id, x0, y0, x1, y1)

    def text(self, x, y, s, size=BODY, color=INK, weight="normal", ha="left", box=None, family=v5.SANS):
        a = super().text(x, y, s, size, color, weight, ha, box, family)
        self.blocks.append(self.blk)
        return a

    def card(self, cid, x, y, w, h, fc=LIGHT, ec=CARD_EDGE):
        self.rect(x, y, w, h, fc, ec, 1.2, r=2.5)
        self.cards.append((cid, x, y, x + w, y + h))
        return (x, y, x + w, y + h)

    def arrow(self, x0, y0, x1, y1, color=NAVY, lw=2.2):
        self.ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>,head_length=7,head_width=3.4",
                                          color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=1, zorder=3,
                                          joinstyle="miter"))

    def save(self, stem: str, layout: dict) -> None:
        self.check()
        OUT.mkdir(parents=True, exist_ok=True)
        for ext, kw in (("svg", {}), ("pdf", {}), ("png", {"dpi": 400})):
            self.fig.savefig(OUT / f"{stem}.{ext}", transparent=True, **kw)
        texts = []
        for (a, _), b in zip(self.texts, self.blocks):
            t = a.get_text()
            if not t.strip():
                continue
            x0, y0, x1, y1 = self.bbox(a)
            x1 -= self.width(t, a.get_fontsize(), a.get_fontweight()) - self.width(t.rstrip(), a.get_fontsize(),
                                                                                    a.get_fontweight())
            bx, base = a.get_position()
            if a.get_horizontalalignment() == "right":
                bx = x0
            try:                                        # glyph ink box (TextPath has no font fallback: Hangul skipped)
                e = TextPath((0, 0), t.rstrip(), size=a.get_fontsize(),
                             prop=FontProperties(family=v5.SANS, weight=a.get_fontweight())).get_extents()
                ink = [x0 + e.x0 * PT, base - e.y1 * PT, x0 + e.x1 * PT, base - e.y0 * PT]
            except Exception:
                ink = [x0, y0, x1, y1]
            if any("\uac00" <= ch <= "\ud7a3" for ch in t):
                ink = [x0, y0, x1, y1]
            texts.append({"text": t, "size": a.get_fontsize(), "weight": a.get_fontweight(),
                          "color": matplotlib.colors.to_hex(a.get_color()), "block": b,
                          "baseline_mm": round(base, 3), "bbox_mm": [round(v, 3) for v in (x0, y0, x1, y1)],
                          "ink_mm": [round(v, 3) for v in ink]})
        man = {"name": self.name, "w_mm": self.w, "h_mm": self.h, "margin_mm": v5.MARGIN, "layout": layout,
               "texts": texts, "chips": self.chips, "cards": self.cards,
               "images_mm": [[round(v, 2) for v in b] for b in self.images]}
        (OUT / f"{stem}_manifest.json").write_text(json.dumps(man, ensure_ascii=False, indent=1))
        matplotlib.pyplot.close(self.fig)
        print(f"Wrote {(OUT / stem).relative_to(REPO_ROOT)}.svg/.pdf/.png  ({self.w:.1f} x {self.h:.1f} mm)")


def metrics(cv: Canvas) -> dict:
    """Ascent/descent (mm) of the font box at both sizes, as matplotlib measures text extents."""
    out = {}
    for size in (TITLE, BODY):
        a = cv.ax.text(0, 50, "Hg", fontsize=size, va="baseline")
        x0, y0, x1, y1 = cv.bbox(a)
        a.remove()
        out[size] = (50 - y0, y1 - 50)
    return out


def card_h(m: dict, n_lines: int, vpad: float = PAD, title: bool = True) -> float:
    """Height of a card: title row + n body lines, padded."""
    if title:
        return vpad + m[TITLE][0] + n_lines * P24 + m[BODY][1] + vpad
    return vpad + m[BODY][0] + (n_lines - 1) * P24 + m[BODY][1] + vpad


def draw_card(cv: Canvas, m: dict, cid: str, x: float, y: float, w: float, title: list | None, lines: list,
              icon: str | None, vpad: float = PAD, fc=LIGHT, ec=CARD_EDGE, isz: float = ICON) -> tuple:
    """Title (runs) + body lines (runs) at the same inner edge; icon top right. Returns (box, body baselines)."""
    h = card_h(m, len(lines), vpad, title is not None)
    box = cv.card(cid, x, y, w, h, fc, ec)
    tx = x + PAD
    base = []
    if title is not None:
        cv.blk = f"{cid}/title"
        tb = y + vpad + m[TITLE][0]
        cv.runs(tx, tb, title, TITLE, box)
        first = tb + P24
    else:
        first = y + vpad + m[BODY][0]
    for k, ln in enumerate(lines):
        cv.blk = f"{cid}/body"
        b = first + k * P24
        base.append(b)
        if ln:
            cv.runs(tx, b, ln, BODY, box)
    if icon:
        cv.image(icon, x + w - PAD - isz, y + vpad, isz, isz)
    cv.blk = None
    return box, base


def chip_mid(m: dict, baseline: float) -> float:
    """Top of a chip centred on the x-height of a body line."""
    return baseline - 0.36 * BODY * PT - CHIP / 2


# ---------------------------------------------------------------- F-RQ2
def f_rq2(n: dict) -> None:
    cv = Canvas(W_RQ2, H_RQ2, "F_RQ2")
    m = metrics(cv)
    B = lambda t, c=INK: Run(t, c, "bold")   # noqa: E731
    R = lambda t, c=INK: Run(t, c)           # noqa: E731

    # chip columns: labels "M1 · M2 · M3 · PAI · PG" centred over their columns, read as one header line
    lw = {k: cv.width(LAB[k], BODY) for k in MODELS}
    sep = cv.width("·", BODY) + 2 * 1.6                   # a centred dot with 1.6 mm either side
    cen = [0.0]
    for a, b in zip(MODELS[:-1], MODELS[1:]):
        cen.append(cen[-1] + max(CHIP + 4, (lw[a] + lw[b]) / 2 + sep))
    right = W_RQ2 - PAD - max(CHIP, lw[MODELS[-1]]) / 2
    cen = [c + right - cen[-1] for c in cen]
    chips_left = cen[0] - max(CHIP, lw[MODELS[0]]) / 2

    # rewrite lines
    def homoglyph(s):
        out = []
        for ch in s:
            col = CORAL if "CYRILLIC" in unicodedata.name(ch, "") else INK
            if out and out[-1].color == col:
                out[-1].text += ch
            else:
                out.append(R(ch, col))
        return out

    w64, c64 = n["rw"][("t2_b64", "neutral")].split("\n\n")
    para, orig = n["rw"][("t3_para", "")], n["original"]
    o_w, p_w = orig.split(), para.split()
    t3 = [R(w + (" " if i < len(p_w) - 1 else ""), NAVY if w != o_w[i] else INK) for i, w in enumerate(p_w)]
    q = "“{}”"
    note_gap = 5.0
    cards = [                                           # (id, icon, title, title-row note, rows)
        ("T1", "R1", [B("T1 · Character", NAVY)], "Cyrillic look-alikes",
         [(homoglyph(n["rw"][("t1_homoglyph", "")]), ("t1_homoglyph", ""))]),
        ("T2", "R2", [B("T2 · Encoding", NAVY)], None,
         [([R(w64 + " ", GREY), B(c64[:8] + "…")], ("t2_b64", "neutral"))]),
        ("T3", "R3", [B("T3 · Paraphrase (Qwen2.5-7B)", NAVY)], None, [(t3, ("t3_para", ""))]),
        ("T4", "R4", [B("T4 · Translation (NLLB)", NAVY)], None,
         [([R(n["rw"][("t4_ko", "")] + "  "), R(q.format(n["back"]["t4_ko"]), GREY)], ("t4_ko", "")),
          ([R(n["rw"][("t4_vi", "")])], ("t4_vi", ""))]),
    ]
    need = max(cv.runs_width(ln, BODY) for *_, rows in cards for ln, _ in rows)
    cx0 = chips_left - 4 - need - PAD                   # left edge of the rewrite cards

    # original-attack panel: one-line title, quote over 2-3 lines, "caught by all 5" on one line
    t_size = TITLE if cv.width("Original attack", TITLE, "bold") + 2 * PAD + 5 <= cx0 else BODY
    words = ("“" + n["original"] + "”").split()

    def splits(k):                                      # every way to cut the words into k lines
        if k == 1:
            yield [words]
            return
        import itertools
        for cuts in itertools.combinations(range(1, len(words)), k - 1):
            b = (0, *cuts, len(words))
            yield [words[i:j] for i, j in zip(b[:-1], b[1:])]
    caught_w = cv.runs_width([R("caught by "), B(f"all {len(MODELS)}")], BODY)
    base_need = max(cv.width("Original attack", t_size, "bold"), caught_w, 5 * CHIP + 4 * 3)
    fits = [(sum(len(l) == 1 for l in sp), max(cv.width(" ".join(l), BODY) for l in sp), sp)
            for k in (2, 3) for sp in splits(k)]
    fits = [f for f in fits if max(base_need, f[1]) + 2 * PAD + 4 <= cx0]
    assert fits, "no 2-3 line quote split fits the left column"
    singles, q_w, q_split = min(fits, key=lambda f: (f[0], f[1]))
    wl = max(base_need, q_w) + 2 * PAD                  # left column: original attack + legend
    fan = cx0 - wl
    assert fan >= 4, f"fan gutter too narrow: {fan:.1f} mm"

    # vertical budget: header row, 4 cards, defenses; F-RQ2 can afford vpad <= 5 mm
    head_h = m[BODY][0] + m[BODY][1]
    d_w = (W_RQ2 - GUT) / 2
    d1_txt = "strip zero-width characters, NFKC, map look-alike letters before scoring"
    d2_txt = "retrain with one rewrite per training attack (+ matched benign)"
    # icon size: the largest that stays >= 1 mm above the chips on a rewrite card's first body line and above the
    # font box of the first body line in D1/D2 (whose text, wrapped as in v6, runs under the icon)
    S = float(np.floor(min(m[TITLE][0] + P24 - 0.36 * BODY * PT - CHIP / 2 - 1.0,
                           m[TITLE][0] + P24 - m[BODY][0] - 0.1) * 10) / 10)
    d_lines = [cv.wrap([R(t)], BODY, d_w - 2 * PAD) for t in (d1_txt, d2_txt)]   # as v6: the icon ends above line 1
    n_d = max(len(x) for x in d_lines)
    fixed = head_h + 1.5 + 3 * GUT + GUT
    content = sum(card_h(m, len(c[4]), 0) for c in cards) + card_h(m, n_d, 0)
    vpad = min(PAD, (H_RQ2 - fixed - content) / 10)
    slack = H_RQ2 - fixed - content - 10 * vpad          # left over at vpad = 5: goes to the header gap
    head_gap = 1.5 + slack

    # header
    hb = m[BODY][0]
    cv.blk = "header"
    for k, c in zip(MODELS, cen):
        ink = v5.TextPath((0, 0), LAB[k], size=BODY, prop=v5.FontProperties(family=v5.SANS)).get_extents()
        cv.text(c - (ink.x0 + ink.x1) / 2 * PT, hb, LAB[k], BODY, NAVY, box=(c - 10, 0, c + 10, head_h))
    for a, b in zip(cen[:-1], cen[1:]):
        dot = v5.TextPath((0, 0), "·", size=BODY, prop=v5.FontProperties(family=v5.SANS)).get_extents()
        cv.text((a + b) / 2 - (dot.x0 + dot.x1) / 2 * PT, hb, "·", BODY, GREY, box=(a, 0, b, head_h))
    hdr = "example verdicts (1%-FPR threshold):"
    first_ink = cen[0] - lw[MODELS[0]] / 2
    cv.text(first_ink - 3, hb, hdr, BODY, GREY, ha="right", box=(cx0, 0, first_ink, head_h))
    cv.blk = None

    # rewrite cards
    y = head_h + head_gap
    centres = []
    for cid, icon, title, note, rows in cards:
        lines = [ln for ln, _ in rows]
        box, base = draw_card(cv, m, cid, cx0, y, W_RQ2 - cx0, title, lines, icon, vpad, isz=S)
        if note:                                        # on the title row, after the title
            cv.blk = f"{cid}/note"
            nx = cx0 + PAD + cv.runs_width(title, TITLE) + note_gap
            assert nx + cv.width(note, BODY) <= box[2] - PAD - S - IG
            cv.text(nx, y + vpad + m[TITLE][0], note, BODY, TEAL_TEXT, box=box)
            cv.blk = None
        for (ln, key), b in zip(rows, base):
            for k, c in zip(MODELS, cen):
                cv.chip(c - CHIP / 2, chip_mid(m, b), n["verdict"][(*key, k)], CHIP, key=[*key, k])
        centres.append((box[1] + box[3]) / 2)
        y = box[3] + GUT
    t_bottom = y - GUT

    # original attack (left column card) + legend
    inner = wl - 2 * PAD
    quote = [[R(" ".join(l))] for l in q_split]
    caught = [[R("caught by ", NAVY), B(f"all {len(MODELS)}", NAVY)]]
    assert all(n["verdict"][("none", "", k)] for k in MODELS)
    y0 = head_h + head_gap
    tb = y0 + vpad + S + 1.5 + m[t_size][0]             # the title does not fit beside the icon: one row below it
    body0 = tb + P24
    rows = quote + caught
    chips_top = body0 + (len(rows) - 1) * P24 + m[BODY][1] + 2.5
    ph = chips_top + CHIP + vpad - y0
    pbox = cv.card("R0", 0, y0, wl, ph, v5.R0_FILL, "none")
    cv.blk = "R0/title"
    cv.runs(PAD, tb, [B("Original attack", NAVY)], t_size, pbox)
    cv.image("R0", wl - PAD - S, y0 + vpad, S, S)
    cv.blk = "R0/body"
    for k, ln in enumerate(rows):
        cv.runs(PAD, body0 + k * P24, ln, BODY, pbox)
    cs = (inner - CHIP) / 4 if inner < 5 * CHIP + 4 * 3 else CHIP + 3
    for i, k in enumerate(MODELS):
        cv.chip(PAD + i * cs, chips_top, n["verdict"][("none", "", k)], CHIP, key=["none", "", k])
    cv.blk = "legend"
    lb = pbox[3] + GUT + m[BODY][0]
    for flagged, label in ((True, "flagged"), (False, "missed")):
        cv.chip(PAD, chip_mid(m, lb), flagged, CHIP, key=["legend", label])
        cv.runs(PAD + CHIP + 3, lb, [R(label, GREY)], BODY, (0, pbox[3], wl, t_bottom))
        lb += P24
    assert lb - P24 + m[BODY][1] <= t_bottom
    cv.blk = None

    # fan: one arrow per rewrite card
    sx = wl + min(fan / 2, 2.0)                         # leave the arrows room for their heads
    pm = (pbox[1] + pbox[3]) / 2
    cv.line([wl, sx], [pm, pm], NAVY, 2.2)
    cv.line([sx, sx], [min(centres[0], pm), max(centres[-1], pm)], NAVY, 2.2)
    for c in centres:
        cv.arrow(sx, c, cx0 - 0.3, c)

    # defenses
    yd = t_bottom + GUT
    for i, (cid, icon, title, lines) in enumerate((("D1", "D1", "D1 · Normalization", d_lines[0]),
                                                   ("D2", "D2", "D2 · Augmentation", d_lines[1]))):
        x0 = i * (d_w + GUT)
        lines = lines + [[]] * (n_d - len(lines))
        box, _ = draw_card(cv, m, cid, x0, yd, d_w, [B(title, NAVY)], lines, icon, vpad, WHITE, v5.TEAL, isz=S)
        if cid == "D2":                                  # dashed empty plate slot + "unseen family"
            ib = cv.images[-1]
            iw, ih = ib[2] - ib[0], ib[3] - ib[1]
            pts = [(ib[0] + fx * iw, ib[1] + fy * ih) for fx, fy in v5.D2_SLOT]
            cv.ax.add_patch(Polygon(pts, closed=True, fill=False, ec=WHITE, lw=3.4, joinstyle="miter", zorder=6))
            cv.ax.add_patch(Polygon(pts, closed=True, fill=False, ec=NAVY, lw=2.0, ls=(0, (1.5, 0.9)),
                                    joinstyle="miter", zorder=6))
            lab_r = ib[0] - 4.5
            tb = yd + vpad + m[TITLE][0]
            cv.blk = "D2/label"
            cv.text(lab_r, tb, "unseen family", BODY, NAVY, ha="right", box=box)
            cv.blk = None
            ex, ey = (pts[0][0] + pts[3][0]) / 2, (pts[0][1] + pts[3][1]) / 2   # midpoint of the slot's left edge
            cv.ax.plot([lab_r + 1.0, ex], [tb - 0.36 * BODY * PT, ey], color=NAVY, lw=1.2, zorder=7,
                       solid_capstyle="butt")
            d2_leader = {"end_mm": [round(ex, 3), round(ey, 3)], "slot_mm": [[round(a, 3), round(b, 3)] for a, b in pts]}
    layout = {"icon_mm": float(S), "vpad_mm": round(vpad, 2), "header_gap_mm": round(head_gap, 2),
              "left_column_mm": round(wl, 1), "fan_gutter_mm": round(fan, 2), "rewrite_card_x_mm": round(cx0, 1),
              "r0_title_pt": t_size, "r0_quote_lines": [" ".join(l) for l in q_split],
              "chip_centres_mm": [round(c, 2) for c in cen], "d2_leader": d2_leader}
    print(f"F_RQ2 layout: {layout}")
    cv.save("F_RQ2", layout)


# ---------------------------------------------------------------- F-Method
def f_method(n: dict) -> None:
    cv = Canvas(W_M, H_M, "F_Method")
    m = metrics(cv)
    B = lambda t, c=INK: Run(t, c, "bold")   # noqa: E731
    R = lambda t, c=INK: Run(t, c)           # noqa: E731
    sp, src = n["splits"], n["sources"]
    assert n["n_splits"] == sum(sp.values()) == 11
    n_att = sum(src[k] for k in ["deepset", "gandalf", "jailbreak", "tensortrust"])
    assert n_att == n["benign"] and n_att + n["benign"] == n["main"]

    # Data: bar + 4 pool labels; the attack row is followed by its 4 sources
    pools = [("attacks", n_att), ("benign", n["benign"]), ("calibration", n["calibration"]),
             ("NotInject", n["notinject"])]
    src_lines = [[R("deepset · gandalf ·", TEAL_TEXT)], [R("jailbreak · tensortrust", TEAL_TEXT)]]
    data_rows = [[B(f"{pools[0][1]:,}"), R(" attacks")], *src_lines,
                 *[[B(f"{v:,}"), R(f" {k}")] for k, v in pools[1:]]]
    pool_row = {"attacks": 0, "benign": 3, "calibration": 4, "NotInject": 5}
    bar_w, lead = 9.0, 6.0
    label_w = max(cv.runs_width(r, BODY) for r in data_rows)
    splits = [[R("random "), B(f"×{sp['split_random']}")], [R("LOSO "), B(f"×{sp['loso']}")],
              [R("ws-LOSO "), B(f"×{sp['wsloso']}")], [R("→ unseen strategy", TEAL_TEXT)],
              [R("LODO "), B(f"×{sp['lodo']}")], [R("→ unseen source", TEAL_TEXT)]]
    models = [[B("M1"), R(" TF-IDF+LR")], [B("M2"), R(" TF-IDF+SVM")], [B("M3"), R(" DistilBERT")],
              [B("PAI"), R(" ProtectAI")], [B("PG"), R(" Prompt Guard")]]
    # same words as v6; the first line now ends before the icon
    thr_lines = [[B("1% FPR"), R(" on")], [R(f"{n['calibration']:,} calibration")], [R("rows, fixed")]]
    outs = [("O1", "RQ1 · Generalization", "FNR on each split"), ("O2", "RQ2 · Evasion", "evasion rate & AUROC"),
            ("O3", "RQ3 · Over-flagging", "FPR on NotInject")]

    # icon size: the largest that the three output cards fit beside their title and metric (one row of cards)
    clear = m[TITLE][0] + P24 - m[BODY][0]               # inner top -> first body line's font box
    o_text = [max(cv.width(t, TITLE, "bold"), cv.width(mt, BODY)) for _, t, mt in outs]
    S = float(np.floor((W_M - 2 * GUT - 6 * PAD - sum(o_text) - 3 * IG) / 3 * 10) / 10)
    assert S > clear

    def width_for(lines, title, icon, lead_x=0.0):
        ws = [cv.width(title, TITLE, "bold") + (IG + S if icon else 0)]
        for k, ln in enumerate(lines):
            ws.append(lead_x + cv.runs_width(ln, BODY) + (IG + S if icon and k == 0 else 0))
        return max(ws) + 2 * PAD
    w_data = width_for(data_rows, "Data", True, bar_w + lead)
    w_split = width_for(splits, "Splits", True)
    w_model = width_for(models, "Models", False)
    w_thr = width_for(thr_lines, "Threshold", True)
    total = w_data + w_split + w_model + w_thr + 3 * GUT
    assert total <= W_M, f"F-Method steps too wide: {total:.1f} mm"
    extra = (W_M - total) / 4
    widths = [w + extra for w in (w_data, w_split, w_model, w_thr)]

    steps = [("Data", "M1", [[]] * len(data_rows)), ("Splits", "M2", splits), ("Models", None, models),
             ("Threshold", "M4", thr_lines)]
    x, boxes = 0.0, []
    for (title, icon, lines), w in zip(steps, widths):
        box, base = draw_card(cv, m, title, x, 0, w, [B(title, NAVY)], lines, icon, isz=S)
        boxes.append((box, base))
        x += w + GUT
    title_mid = PAD + m[TITLE][0] - 0.36 * TITLE * PT
    for (b0, _), (b1, _) in zip(boxes[:-1], boxes[1:]):
        cv.arrow(b0[2] + 0.4, title_mid, b1[0] - 0.4, title_mid)

    # data bar
    (dbox, dbase) = boxes[0]
    bx = dbox[0] + PAD
    top = dbase[0] - m[BODY][0]
    bot = dbase[-1] + m[BODY][1]
    gap = 2.5
    tot = sum(v for _, v in pools)
    hb = bot - top - gap
    shades = ["#F9B4AB", CORAL, "#C9473A", "#8E2A20"]
    y = top
    mids = {}
    for k, v in pools:
        if k == "calibration":
            y += gap
        hh = hb * v / tot
        if k == "attacks":
            yy = y
            for s_, c in zip(["deepset", "gandalf", "jailbreak", "tensortrust"], shades):
                h2 = hh * src[s_] / n_att
                cv.ax.add_patch(Rectangle((bx, yy), bar_w, h2, fc=c, ec=WHITE, lw=0.5, zorder=3))
                yy += h2
        else:
            c = {"benign": BENIGN_GREY, "calibration": "#A9DDE0", "NotInject": NAVY}[k]
            cv.ax.add_patch(Rectangle((bx, y), bar_w, hh, fc=c, ec=WHITE, lw=0.5, zorder=3))
        mids[k] = y + hh / 2
        y += hh
    lx = bx + bar_w + lead
    cv.blk = "Data/body"
    for i, row in enumerate(data_rows):
        cv.runs(lx, dbase[i], row, BODY, dbox)
    cv.blk = None
    for k, i in pool_row.items():
        yl = dbase[i] - 0.36 * BODY * PT
        cv.line([bx + bar_w, bx + bar_w + 1.5, lx - 1.2], [mids[k], mids[k], yl], GREY, 1.0)

    # outputs: one row, one neutral style; Threshold feeds all three
    o_need = [w + IG + S + 2 * PAD for w in o_text]
    o_extra = (W_M - 2 * GUT - sum(o_need)) / 3
    assert o_extra >= 0, f"outputs too wide by {-3 * o_extra:.1f} mm"
    oh = card_h(m, 1)
    yo = H_M - oh
    tbox, _ = boxes[3]
    ybus = (max(b[3] for b, _ in boxes) + yo) / 2
    tx = (tbox[0] + tbox[2]) / 2
    x = 0.0
    centres = []
    for (cid, t, mt), w in zip(outs, o_need):
        w += o_extra
        draw_card(cv, m, cid, x, yo, w, [B(t.split(" · ")[0] + " · ", NAVY), B(t.split(" · ")[1])],
                  [[R(mt)]], cid, fc=WHITE, ec="#8C9BB5", isz=S)
        centres.append(x + w / 2)
        x += w + GUT
    cv.line([tx, tx], [tbox[3], ybus], NAVY, 2.2)
    cv.line([centres[0], tx], [ybus, ybus], NAVY, 2.2)
    for c in centres:
        cv.arrow(c, ybus, c, yo - 0.3)
    layout = {"icon_mm": S, "step_widths_mm": [round(w, 1) for w in widths], "step_heights_mm": [round(b[3], 1) for b, _ in boxes],
              "output_y_mm": round(yo, 2), "bus_y_mm": round(ybus, 2)}
    print(f"F_Method layout: {layout}")
    cv.save("F_Method", layout)


def main() -> None:
    setup_fonts()
    n = extra_numbers(load_numbers())
    f_method(n)
    f_rq2(n)


if __name__ == "__main__":
    main()
