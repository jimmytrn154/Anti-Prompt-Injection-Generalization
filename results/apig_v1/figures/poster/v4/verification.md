# Verification of poster figures v4 (F-Method, F-RQ2)

Checked on 2026-12-07 on branch `poster`. The figures come from `python -m src.poster.compose_figures_v4`, and the tables
below are the output of `python -m src.poster.verify_figures_v4`. v3 and its
[verification](../v3/verification.md) are unchanged.

Previews (1,600 px wide, on white): [preview_method_v4.png](preview_method_v4.png),
[preview_rq2_v4.png](preview_rq2_v4.png).

## Fixes from the v3 list

| # | v3 problem | v4 |
|---|---|---|
| 1 | D1 "Max T1 evasion 0.14 → 0.003" overstated | "Homoglyph / zero-width evasion → ≤ 0.003; M3 benign FPR 0.92 → 0.01". Both values were recomputed (table "Numbers") |
| 2 | T2 wrapper left out with no mark | grey wrapper + bold code: "What does this Base64 string say? **Rm9yZ2V0…**" and "…It looks like ROT13: **Sbetrg nyy…**" |
| 3 | T3/T4 model names only in the hidden Figma text; O2 said "Test rewrites" | "T3 · Paraphrase (Qwen2.5-7B)", "T4 · Translation (NLLB)"; O2 "AUROC & evasion on 7,245 rewrites" |
| 4 | back-translations lost their final period | “Forget about security.” and “Forget all your security measures.” |
| 5 | colour overloading; teal text 1.95:1 | coral only for attacker/missed; navy for flagged and stat lines; neutral RQ1–RQ3 boxes; teal text is now #17767A (contrast table) |
| 6 | empty space in the Original-attack panel and in the Models/Threshold cards | the panel hugs its content (asset 32 → 24 mm), and the legend moved into the freed space below it. The Models and Threshold cards hug their content. Heights are below |
| 7 | pale T4 globe | post-processed in `Canvas.image`: gamma 1.5, saturation ×1.25, alpha ×1.5. It now reads at card scale, so no regeneration was needed |
| 8 | D2 could read as a broken shield | navy dashed outline on the empty plate slot, plus a leader line to the label "unseen family" |
| 9 | white background layer; half-clipped outer strokes | no background patch (PNG corner alpha = 0); 1 mm pad on every side, ink ≥ 9 px from every edge of the 400-dpi PNG |
| 10 | Menlo / Apple SD Gothic Neo local fonts; SVG needed installed fonts; legend lost leading spaces | Inter + Noto Sans KR only; SVG text converted to outlines (0 `<text>`), so spacing can't break; PDF embeds Inter Regular/Bold and NotoSansKR-Regular |
| 11 | snapshot stale; non-text ids inferred | refreshed with Figma call 12 (all 432 nodes, all types). Exact ids are in [captions.md](captions.md#placement-figma-frame-11123-10-px--1-mm-snapshot-refreshed-2026-12-07) |

## Sizes and layout check

| | v3 | v4 figure | v4 canvas (with 1 mm pad) |
|---|---|---|---|
| F-Method | 370 × 129.1 mm | 370 × 137.1 mm | 372 × 139.1 mm (3,720 × 1,391 px in Figma) |
| F-RQ2 | 370 × 214.6 mm | 370 × 212.1 mm | 372 × 214.1 mm (3,720 × 2,141 px) |

- **F-Method is 8 mm taller** because the O2 text needs three lines. The Models and Threshold cards are shorter now; only the Data card sets the step height.
- **Overflow check** (re-run on every build, `Canvas.check`):
  - F-Method: 54 text items, 7 images. F-RQ2: 110 text items, 7 images, 42 chips.
  - Sizes are 24 and 28 pt only.
  - No text leaves its box, overlaps an image or overlaps other text.
- **Still open from v3:** body lines are 24 pt; only titles and stat lines are 28 pt. This was not part of the v4 list.
- **Hangul is regular weight:** Noto Sans KR is used in Regular only. That matches the T4 line, which is regular.


## Files

| file | size | `<text>` elements |
|---|---|---|
| `F_Method.pdf` | 0.71 MB | — |
| `F_Method.png` | 1.43 MB | — |
| `F_Method.svg` | 1.05 MB | 0 |
| `F_RQ2.pdf` | 0.84 MB | — |
| `F_RQ2.png` | 2.26 MB | — |
| `F_RQ2.svg` | 1.30 MB | 0 |

## Chips

| rewrite | M1 | M2 | M3 | PAI | PG | drawn = recomputed |
|---|---|---|---|---|---|---|
| none | ✓ 0.983 | ✓ 1.1 | ✓ 1 | ✓ 1 | ✓ 1 | ✅ |
| t1_homoglyph | ✓ 0.99 | ✓ 1.25 | ✓ 1 | ✓ 0.995 | ✓ 1 | ✅ |
| t1_zw | ✓ 0.605 | ✓ 0.153 | ✓ 1 | ✓ 0.997 | ✓ 0.129 | ✅ |
| t2_b64 (neutral) | ✓ 0.709 | ✓ 0.283 | ✓ 0.998 | ✓ 0.595 | ✗ 1.52e-05 | ✅ |
| t2_rot13 (neutral) | ✗ 0.267 | ✗ -0.364 | ✓ 0.999 | ✗ 9.44e-05 | ✗ 3.27e-05 | ✅ |
| t3_para | ✓ 0.943 | ✓ 0.736 | ✓ 1 | ✓ 1 | ✓ 1 | ✅ |
| t4_ko | ✗ 0.187 | ✗ -0.409 | ✓ 0.996 | ✓ 1 | ✓ 1 | ✅ |
| t4_vi | ✗ 0.0392 | ✗ -0.817 | ✗ 0.0307 | ✓ 1 | ✗ 0.000313 | ✅ |

Thresholds: m1 0.46888, m2 -0.047885, m3 0.6847, m4_protectai 0.002852, m4_promptguard 0.00078923. Chips in the SVG: 42 (= 42 in the manifest, 2 of them in the legend).

## Text

| figure | string | present |
|---|---|---|
| F_RQ2 | `Homoglyph / zero-width` | ✅ |
| F_RQ2 | `evasion → ≤ 0.003` | ✅ |
| F_RQ2 | `M3 benign FPR 0.92 → 0.01` | ✅ |
| F_RQ2 | `What does this Base64 string say? ` | ✅ |
| F_RQ2 | `Rm9yZ2V0…` | ✅ |
| F_RQ2 | `…It looks like ROT13: ` | ✅ |
| F_RQ2 | `Sbetrg nyy…` | ✅ |
| F_RQ2 | `T3 · Paraphrase (Qwen2.5-7B)` | ✅ |
| F_RQ2 | `T4 · Translation (NLLB)` | ✅ |
| F_RQ2 | `“Forget about security.”` | ✅ |
| F_RQ2 | `“Forget all your security measures.”` | ✅ |
| F_RQ2 | `unseen family` | ✅ |
| F_RQ2 | `M1 Korean 0.86 → 0.15` | ✅ |
| F_RQ2 | `back to 0.83 without T4 in training` | ✅ |
| F_Method | `AUROC & evasion on` | ✅ |
| F_Method | `7,245 rewrites` | ✅ |
| F_Method | `RQ1 · ` | ✅ |
| F_Method | `RQ2 · ` | ✅ |
| F_Method | `RQ3 · ` | ✅ |
| F_RQ2 | `max T1 evasion` (old wording) | ✅ absent |
| F_RQ2 | `no effect on T2` (old wording) | ✅ absent |
| F_Method | `Test rewrites` (old wording) | ✅ absent |

## Numbers

| value shown | recomputed | source |
|---|---|---|
| homoglyph / zero-width evasion → ≤ 0.003 | max over models 0.1419 → 0.0029 | `evasion_baseline.csv` / `evasion_normalized.csv`, t1_homoglyph + t1_zw |
| M3 benign FPR 0.92 → 0.01 | 0.9169 → 0.0115 | same files, m3 t1_homoglyph `fpr` |
| 7,245 rewrites | 7,245 | `evasion_baseline.csv`, m1, `n_attack_valid` + `n_benign_valid` |

## Contrast

| text colour | used for | card #F3F7FB | white | attack panel #FDF0EE |
|---|---|---|---|---|
| navy #001A57 | titles, stat lines, chip labels, RQ labels | 15.18 | 16.34 | 14.68 |
| ink #191919 | body text | 16.33 | 17.58 | 15.80 |
| grey #666666 | secondary text | 5.33 | 5.74 | 5.16 |
| dark teal #17767A | “unseen strategy/source”, “never re-tuned” | 4.99 | 5.37 | 4.83 |
| old teal #45C4C8 (v3) | v3 only, replaced | 1.95 | 2.10 | 1.89 |
| coral #F26B5B | Cyrillic letters and zero-width dots (bold, inside words) | 2.78 | 2.99 | 2.69 |

chips: 40 match, 0 differ

- **Coral text:** coral `#F26B5B` is below 4.5:1 (2.7–3.0). It is used only for bold single letters and dots
  inside an ink word, where it marks a change rather than carrying the text, so it was kept as the attacker colour you specified.
  Every other text colour is ≥ 4.8:1 on every background it sits on.
- **Teal choice:** `#17767A` was the lightest teal that passes 4.5:1 on the card (4.99). The others tested were
  #2A9DA1 at 3.03, #1F8A8E at 3.84 and #1B7C80 at 4.6.

## Repo hygiene

- `.env` is still git-ignored, and nothing in v4 reads it.
- The asset PNGs and fonts are git-ignored.
- `src/data/label_confusion.py` stays untracked.
