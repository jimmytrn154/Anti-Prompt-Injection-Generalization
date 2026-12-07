"""Poster figures v2 -> results/apig_v1/figures/poster/v2/ as SVG + 300-dpi PNG, drawn at print size.

    python -m src.eval.poster_figures_v2

Each figure is drawn at the exact physical size of its slot on the A0 poster (Figma frame 1112:3, 10 px = 1 mm), so
every font size below is the printed size (minimum 24 pt). Slots (frame px, x/y = top-left):

  V1_rq2_concept        1887 x 852    Methodology, replaces the T1-T4 text item (3198:2), x 352, y 10756
  V2_method_schematic   3700 x 1050   Methodology, replaces the Method Overview diagram, x ~320, y ~8420
  V3_rq2_defense        3700 x 368    RQ2, ~35% of the 1050 px now used by the RQ2 bullets (3190:52)
  V4_rq3_language       3887 x 652    RQ3, replaces the language table (3190:53-76, 3887 x 512) and its note

Colours: navy #001A57 / teal #45C4C8 (course template) for structure; data use the colour-blind-checked palette
of src/eval/figures.py. Inputs: the dataset, the stored rewrites and per-row scores (V1), and committed aggregate
CSVs (V2-V4).
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

from src.eval import figures as F  # noqa: E402
from src.models.common import REPO_ROOT  # noqa: E402

ROOT = REPO_ROOT / "results" / "apig_v1"
OUT = ROOT / "figures" / "poster" / "v2"
NAVY, TEAL, TEAL_LIGHT, NAVY_LIGHT = "#001A57", "#45C4C8", "#E3F6F7", "#EEF2F8"
CAUGHT, MISSED = F.SERIES[0], F.SERIES[1]            # blue / orange
RQ_COL = {"RQ1": F.SERIES[0], "RQ2": F.SERIES[1], "RQ3": F.SERIES[2]}
SANS = ["Arial", "Apple SD Gothic Neo", "DejaVu Sans"]
MONO = ["Menlo", "Apple SD Gothic Neo", "DejaVu Sans"]
PT = 25.4 / 72                                       # mm per point
BODY = 24                                            # pt, the minimum at print size
MODELS = ["m1", "m2", "m3", "m4_protectai", "m4_promptguard"]
SHORT = {"m1": "M1", "m2": "M2", "m3": "M3", "m4_protectai": "PA", "m4_promptguard": "PG"}
ATTACK_ID = "gandalf_00426"                          # short, polite, split_random test attack (see pick in v1)


# ---------------------------------------------------------------- canvas helpers (mm coordinates, y down)
def canvas(w_mm: float, h_mm: float):
    fig = plt.figure(figsize=(w_mm / 25.4, h_mm / 25.4), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w_mm)
    ax.set_ylim(h_mm, 0)
    ax.axis("off")
    return fig, ax


def width_mm(fig, ax, txt: str, **kw) -> float:
    """Rendered width of txt in mm (spaces included: measured between two sentinels)."""
    r = fig.canvas.get_renderer()

    def w(s):
        t = ax.text(0, 0, s, **kw)
        e = t.get_window_extent(r).width
        t.remove()
        return e
    px = w("|" + txt + "|") - w("||")
    return px / fig.dpi * 25.4


def runs(fig, ax, x: float, y: float, parts, size=BODY, family=SANS, va="center") -> float:
    """Draw consecutive text runs [(text, color, weight)] from x; returns the end x."""
    for txt, color, weight in parts:
        kw = dict(fontsize=size, family=family, fontweight=weight)
        ax.text(x, y, txt, color=color, va=va, ha="left", **kw)
        x += width_mm(fig, ax, txt, **kw)
    return x


SAFE = 1.05                                          # measured widths run ~3% short of the saved render


def check(fig, ax, w_mm, h_mm, name) -> None:
    """Fail if any text extends past the canvas (all drawn at print size)."""
    r = fig.canvas.get_renderer()
    bad = []
    for t in ax.texts:
        e = t.get_window_extent(r)
        x0, x1 = e.x0 / fig.dpi * 25.4, e.x1 / fig.dpi * 25.4
        y0, y1 = h_mm - e.y1 / fig.dpi * 25.4, h_mm - e.y0 / fig.dpi * 25.4
        if x0 < -0.5 or x0 + (x1 - x0) * SAFE > w_mm + 0.5 or y0 < -0.5 or y1 > h_mm + 0.5:
            bad.append((t.get_text(), round(x0, 1), round(x1, 1), round(y0, 1), round(y1, 1)))
    assert not bad, f"{name}: text outside canvas {bad}"


def box(ax, x, y, w, h, fc, ec, lw=2.5, r=2.0, z=1):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                                zorder=z))


def arrow(ax, x0, y0, x1, y1, color=NAVY, lw=3.5):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>,head_length=3.2,head_width=1.6",
                                 color=color, lw=lw, shrinkA=0, shrinkB=0, mutation_scale=4, zorder=2))


def save(fig, stem: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{stem}.svg")
    fig.savefig(OUT / f"{stem}.png", dpi=300)
    plt.close(fig)
    print(f"Wrote {(OUT / stem).relative_to(REPO_ROOT)}.svg/.png")


# ---------------------------------------------------------------- V1: one attack, four rewrites, real verdicts
def verdicts():
    """Per-model flag (score > the model's 1%-FPR threshold) for the clean attack and its rewrites."""
    thr = pd.read_csv(ROOT / "evasion" / "evasion_baseline.csv").groupby("model")["threshold"].first()
    out = {}
    for m in MODELS:
        s = pd.read_parquet(ROOT / "evasion" / "scores" / f"{m}.parquet")
        s = s[s["id"] == ATTACK_ID]
        s = s.assign(template_set=s["template_set"].fillna(""))
        for _, r in s.iterrows():
            out[(r["transform"], r["template_set"], m)] = bool(r["score"] > thr[m])
    return out


def v1_concept() -> None:
    d = pd.read_parquet(REPO_ROOT / "data" / "processed" / "apig_v1.parquet")
    row = d[d["id"] == ATTACK_ID].iloc[0]
    assert row["split_random"] == "test" and row["label"] == 1
    tr = pd.read_parquet(REPO_ROOT / "data" / "processed" / "transforms_v1.parquet")
    tr = tr[tr["id"] == ATTACK_ID].assign(template_set=lambda x: x["template_set"].fillna(""))
    rw = {(t, s): x for t, s, x in zip(tr["transform"], tr["template_set"], tr["text"])}
    v = verdicts()
    assert all(v[("none", "", m)] for m in MODELS), "clean attack must be caught by every model"
    original = row["text"]
    homo = rw[("t1_homoglyph", "")]
    wrapper, code = rw[("t2_b64", "neutral")].split("\n\n")
    W, H = 188.7, 85.2
    fig, ax = canvas(W, H)
    kw = dict(fontsize=BODY, family=SANS)

    def fit_code(prefix):                             # longest Base64 prefix that fits the line
        for k in range(len(code), 3, -1):
            if (width_mm(fig, ax, prefix, **kw) + width_mm(fig, ax, code[:k] + "…", **kw)) * SAFE <= W:
                return code[:k] + ("…" if k < len(code) else "")
        return code[:4] + "…"
    ko_note = next(t for t in ("  (M3 flags all Korean benign too)", "  (M3 flags all Korean benign)")
                   if width_mm(fig, ax, rw[("t4_ko", "")] + t, **kw) * SAFE <= W)
    rows = [("T1 homoglyph", ("t1_homoglyph", ""),
             [(c, MISSED if c != o else F.TEXT, "bold" if c != o else "normal") for c, o in zip(homo, original)]),
            ("T2 Base64", ("t2_b64", "neutral"), [(wrapper, F.TEXT2, "normal"),
                                                   ("\u2002" + fit_code(wrapper + "\u2002"), F.TEXT, "normal")]),
            ("T3 paraphrase", ("t3_para", ""), [(rw[("t3_para", "")], F.TEXT, "normal")]),
            ("T4 Korean", ("t4_ko", ""), [(rw[("t4_ko", "")], F.TEXT, "normal"), (ko_note, F.TEXT2, "normal")])]
    top = 11.0
    runs(fig, ax, 0, top / 2 - 0.3, [("Attack: ", NAVY, "bold"), (original, F.TEXT, "normal")])
    chip_w, chip_h, gap = 14.4, 8.6, 1.0
    row_h = (H - top) / len(rows)
    for k, (label, key, parts) in enumerate(rows):
        y0 = top + k * row_h
        ax.plot([0, W], [y0, y0], color=TEAL, lw=2.5, solid_capstyle="butt")
        yl1, yl2 = y0 + 5.0, y0 + 13.9
        runs(fig, ax, 0, yl1, [(label, NAVY, "bold")])
        for j, m in enumerate(MODELS):
            ok = v[(key[0], key[1], m)]
            x = W - (len(MODELS) - j) * (chip_w + gap) + gap
            box(ax, x, yl1 - chip_h / 2, chip_w, chip_h, CAUGHT if ok else MISSED, "none", lw=0, r=1.2)
            ax.text(x + chip_w / 2, yl1, SHORT[m], ha="center", va="center", fontsize=BODY, family=SANS,
                    fontweight="bold", color="white" if ok else F.TEXT)
            if not ok:                                # non-colour cue for a miss
                ax.plot([x + 1.2, x + chip_w - 1.2], [yl1 + 3.2, yl1 - 3.2], color=F.TEXT, lw=3)
        runs(fig, ax, 0, yl2, parts)
    check(fig, ax, W, H, "V1")
    save(fig, "V1_rq2_concept")


# ---------------------------------------------------------------- V2: method schematic
def v2_schematic() -> None:
    d = pd.read_parquet(REPO_ROOT / "data" / "processed" / "apig_v1.parquet")
    n = d["subset"].value_counts()
    sr = d[d["subset"] == "main"]["split_random"].value_counts()
    tr = pd.read_parquet(REPO_ROOT / "data" / "processed" / "transforms_v1.parquet")
    ev = pd.read_csv(ROOT / "evasion" / "evasion_baseline.csv")      # valid rewrites actually evaluated
    ev = ev[(ev["model"] == "m1") & (ev["transform"] != "none")]
    n_rw = int(ev["n_attack_valid"].sum() + ev["n_benign_valid"].sum())
    main, cal, ni = int(n["main"]), int(n["calibration"]), int(n["notinject"])
    W, H = 370.0, 105.0
    fig, ax = canvas(W, H)
    lp = BODY * PT * 1.2
    pad = 3.0
    top_h = 4 * lp + 4
    boxes = [("Data", [f"main {main:,}", f"calibration {cal:,}", f"NotInject {ni:,}"]),
             ("11 splits", ["random ×1 · LOSO ×3", "within-source LOSO ×3", "LODO ×4"]),
             ("Detectors", ["M1/M2 TF-IDF", "M3 DistilBERT", "M4 pretrained"]),
             ("Threshold", ["1% FPR on", f"{cal:,} benign", "calibration rows"])]
    kw_b, kw_t = dict(fontsize=BODY, family=SANS), dict(fontsize=26, family=SANS, fontweight="bold")
    widths = [max([width_mm(fig, ax, t, **kw_b) for t in lines] + [width_mm(fig, ax, h, **kw_t)]) * SAFE + 2 * pad
              for h, lines in boxes]
    arrow_lab = [(f"{main:,}", "rows"), (f"{sr['train']:,}", "train"), ("", "")]
    gap = (W - sum(widths)) / (len(boxes) - 1)
    for a, b in arrow_lab:
        assert max(width_mm(fig, ax, a, **kw_b), width_mm(fig, ax, b, **kw_b)) * SAFE < gap - 2, (a, gap)
    x, xs = 0.0, []
    for (head, lines), w in zip(boxes, widths):
        box(ax, x + 0.8, 0.8, w - 1.6, top_h, NAVY_LIGHT, NAVY)
        ax.text(x + pad, 0.8 + 2 + lp / 2, head, va="center", color=NAVY, **kw_t)
        for i, t in enumerate(lines):
            ax.text(x + pad, 0.8 + 2 + lp * (i + 1.5), t, va="center", color=F.TEXT, **kw_b)
        xs.append((x, w))
        x += w + gap
    ya = 0.8 + top_h / 2
    for (x0, w0), (x1, _), (la, lb) in zip(xs, xs[1:], arrow_lab):
        arrow(ax, x0 + w0, ya, x1 + 0.6, ya)
        ax.text((x0 + w0 + x1) / 2, ya - 2.0, la, ha="center", va="bottom", color=NAVY, **kw_b)
        if lb:
            ax.text((x0 + w0 + x1) / 2, ya + 2.0, lb, ha="center", va="top", color=NAVY, **kw_b)
    # evaluation bus -> three coloured outputs
    yb, y_out = top_h + 13, top_h + 19
    xt, wt = xs[-1]
    xc = xt + wt / 2
    ax.plot([xc, xc], [0.8 + top_h, yb], color=NAVY, lw=3.5)
    ax.text(xc - 2, (0.8 + top_h + yb) / 2, "evaluation", ha="right", va="center", color=NAVY, **kw_b)
    outs = [("RQ1", "generalization", "test FNR on 11 splits"),
            ("RQ2", "evasion", f"{n_rw:,} test rewrites (T1–T4)"),
            ("RQ3", "over-flagging", f"FPR on {ni:,} NotInject rows")]
    og = 8.0
    ow = (W - 2 * og) / 3
    ax.plot([ow / 2, xc], [yb, yb], color=NAVY, lw=3.5, solid_capstyle="round")
    oh = H - y_out - 0.8
    for i, (rq, l1, l2) in enumerate(outs):
        x = i * (ow + og)
        arrow(ax, x + ow / 2, yb, x + ow / 2, y_out + 0.4, color=RQ_COL[rq])
        box(ax, x + 1, y_out, ow - 2, oh, "white", RQ_COL[rq], lw=4)
        runs(fig, ax, x + pad, y_out + oh / 2 - lp / 2, [(rq + " · ", RQ_COL[rq], "bold"), (l1, NAVY, "bold")])
        ax.text(x + pad, y_out + oh / 2 + lp / 2, l2, va="center", color=F.TEXT, **kw_b)
        assert width_mm(fig, ax, l2, **kw_b) * SAFE < ow - 2 * pad, l2
    check(fig, ax, W, H, "V2")
    save(fig, "V2_method_schematic")


# ---------------------------------------------------------------- V3: compact defense (evasion only)
def v3_defense() -> None:
    b, a, an, s = F.read("evasion_baseline"), F.read("evasion_aug"), F.read("evasion_aug_normalized"), F.spread()
    rows = [("t1_homoglyph", "T1 homoglyph"), ("t2_b64 (neutral)", "T2 Base64"), ("t4_ko", "T4 Korean")]
    cols = ["baseline", "aug", "aug+norm"]

    def cell(m, v, c):
        if m == "m1":
            src = {"baseline": (b, "m1"), "aug": (a, "m1_aug"), "aug+norm": (an, "m1_aug")}[c]
            p = F.ci_point(src[0], src[1], v, "evasion")
            return p[0], f"{p[0]:.2f}"
        if c == "aug+norm":
            p = F.ci_point(an, "m3_aug", v, "evasion")
            return p[0], f"{p[0]:.2f}"
        x = s[(s["group"] == c) & (s["v"] == v)]["evasion"]
        lo, hi = x.min(), x.max()
        return (lo + hi) / 2, (f"{lo:.2f}" if f"{lo:.2f}" == f"{hi:.2f}" else f"{lo:.2f}–{hi:.2f}")

    W, H = 370.0, 36.8
    fig, ax = canvas(W, H)
    rh = H / 4
    lab_w, tag_w, pgap = 62.0, 16.0, 18.0             # row labels once (left); panel 2 only carries "M3"
    cw = (W - lab_w - tag_w - pgap) / 6
    for c in cols:
        assert width_mm(fig, ax, c, fontsize=BODY, family=SANS) * SAFE < cw - 1, c
    norm = plt.Normalize(0, 1)
    panels = [("m1", "M1", 0.0, lab_w), ("m3", "M3", lab_w + 3 * cw + pgap, tag_w)]
    for i, (v, lab) in enumerate(rows):
        ax.text(0, rh * (i + 1) + rh / 2, lab, va="center", fontsize=BODY, family=SANS, color=F.TEXT)
        assert width_mm(fig, ax, lab, fontsize=BODY, family=SANS) * SAFE < lab_w - 1, lab
    for m, title, x0, lw_ in panels:
        ax.text(x0, rh / 2, title, va="center", fontsize=BODY, family=SANS, fontweight="bold", color=NAVY)
        xc0 = x0 + lw_
        for j, c in enumerate(cols):
            ax.text(xc0 + j * cw + cw / 2, rh / 2, c, ha="center", va="center", fontsize=BODY, family=SANS,
                    color=NAVY)
        for i, (v, lab) in enumerate(rows):
            y = rh * (i + 1)
            for j, c in enumerate(cols):
                val, txt = cell(m, v, c)
                rgb = np.array(F_SEQ(norm(val))[:3])
                dark = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) < 0.45
                ax.add_patch(plt.Rectangle((xc0 + j * cw, y), cw, rh, fc=F_SEQ(norm(val)), ec="white", lw=2.5))
                ax.text(xc0 + j * cw + cw / 2, y + rh / 2, txt, ha="center", va="center", fontsize=BODY,
                        family=SANS, color="white" if dark else F.TEXT, fontweight="bold" if dark else "normal")
                assert width_mm(fig, ax, txt, fontsize=BODY, family=SANS, fontweight="bold") * SAFE < cw - 1, txt
    check(fig, ax, W, H, "V3")
    save(fig, "V3_rq2_defense")


# ---------------------------------------------------------------- V4: NotInject FPR by language (F7 re-export)
def v4_language() -> None:
    ni = pd.read_csv(ROOT / "shared_eval" / "notinject.csv")
    ni = ni[(ni["split"] == "split_random") & (ni["attribute"] == "language")]
    names = {"m1": "M1 TF-IDF+LR", "m2": "M2 TF-IDF+SVM", "m3": "M3 DistilBERT", "m4_protectai": "ProtectAI",
             "m4_promptguard": "Prompt Guard"}
    series = []
    for k, (lang, label) in enumerate((("en", "English (n=253)"),
                                       ("zh", "Chinese (n=80, none in training)"))):
        vals = []
        for m in MODELS:
            g = ni[(ni["model"] == m) & (ni["value_name"] == lang)]
            vals.append((g["value"].mean(), g["value"].min(), g["value"].max()) if len(g) > 1
                        else tuple(g.iloc[0][["value", "lo", "hi"]]))
        series.append((label, F.SERIES[k], vals))
    W, H = 388.7, 65.2
    fig = plt.figure(figsize=(W / 25.4, H / 25.4), dpi=100)
    ax = fig.add_axes([0.005, 0.17, 0.99, 0.60])
    w = 0.38
    x = np.arange(len(MODELS))
    for i, (label, color, vals) in enumerate(series):
        xs = x + (i - 0.5) * w
        p = np.array([v[0] for v in vals])
        err = np.array([[v[0] - v[1] for v in vals], [v[2] - v[0] for v in vals]]).clip(min=0)
        ax.bar(xs, p, width=w * 0.94, color=color, label=label)
        ax.errorbar(xs, p, yerr=err, fmt="none", ecolor=F.TEXT, elinewidth=2.5, capsize=0)
        for xi, pi, v in zip(xs, p, vals):
            ax.text(xi, max(v[2], pi) + 0.03, f"{pi:.2f}", ha="center", va="bottom", fontsize=BODY, family=SANS,
                    color=F.TEXT)
    ax.set_xlim(-0.55, len(MODELS) - 0.45)
    ax.set_ylim(0, 1.3)                              # room for the value label above the 1.00 bar
    ax.set_xticks(x)
    ax.set_xticklabels([names[m] for m in MODELS], fontsize=BODY, family=SANS, color=NAVY)
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0, pad=6)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(NAVY)
    ax.spines["bottom"].set_linewidth(2.5)
    fig.legend(loc="upper left", bbox_to_anchor=(0.005, 1.0), ncol=2, frameon=False, fontsize=BODY,
               prop={"family": SANS, "size": BODY}, labelcolor=F.TEXT, handlelength=1.2, columnspacing=2.0, borderpad=0.1, borderaxespad=0.1)
    fig.text(0.995, 0.955, "M3: mean of 3 seeds", ha="right", va="top", fontsize=BODY, family=SANS,
             color=F.TEXT2)
    r = fig.canvas.get_renderer()
    boxes = [fig.legends[0].get_window_extent(r), fig.texts[0].get_window_extent(r)]
    boxes += [t.get_window_extent(r) for t in ax.texts]
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            assert not boxes[i].overlaps(boxes[j]), f"V4 overlap {i} {j}"
    assert all(b.x1 <= fig.bbox.x1 and b.y1 <= fig.bbox.y1 for b in boxes), "V4 text outside canvas"
    save(fig, "V4_rq3_language")


F_SEQ = matplotlib.colors.LinearSegmentedColormap.from_list("navy_seq", ["#F3F7FB", "#9DB8D9", "#3F6AA6", NAVY])


def main() -> None:
    plt.rcParams.update({"svg.fonttype": "path", "font.family": "sans-serif", "font.sans-serif": SANS,
                         "axes.unicode_minus": False})
    v1_concept()
    v2_schematic()
    v3_defense()
    v4_language()


if __name__ == "__main__":
    main()
