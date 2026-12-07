# Verification of poster figures v5 (F-Method, F-RQ2)

Checked on 2026-12-07 on branch `poster`. The figures come from `python -m src.poster.compose_figures_v5`, and the tables
below are the output of `python -m src.poster.verify_figures_v5`. v4 and its
[verification](../v4/verification.md) are unchanged. No Figma calls were made for v5.

Previews (1,600 px wide, on white): [preview_method_v5.png](preview_method_v5.png),
[preview_rq2_v5.png](preview_rq2_v5.png).

## Changes from v4

| # | request | v5 |
|---|---|---|
| 1 | Data-bar brackets | "2,564 attacks" bracket over deepset + gandalf + jailbreak + tensortrust (191 + 765 + 308 + 1,300 = 2,564, asserted in code). "5,128 main" bracket over attacks + benign (2,564 + 2,564 = 5,128, asserted); its label sits in the benign rows with a leader to the bracket |
| 1 | Data-bar colours | deepset `#F9B4AB`, gandalf `#F26B5B`, jailbreak `#C9473A`, tensortrust `#8E2A20` (the same reds as v4), benign grey `#B9C0CA` (was teal), calibration light teal `#A9DDE0`, NotInject navy `#001A57` |
| 1 | Separate pools | a 2.5 mm gap in the bar before calibration; the segments stay proportional to the counts |
| 2 | Header centring | each label is placed by its glyph-ink centre; the measured offsets are in the table below (worst 0.35 Figma px; v4's worst was 1.02 px) |
| 3 | D2 label | "unseen family" sits in the free third row of D2's text column, right of the shield, with an elbow leader from the dashed slot. The shield keeps its v4 size and is centred vertically |

- **v4's data bar was already correct.** Its single bracket ("5,128 main") ran from the top of the bar to the end
  of the benign segment, and tensortrust was the dark red `#8E2A20`. The teal block under the four reds was
  benign, which made it look like a fifth source. v5's grey benign and second bracket remove that reading.
- **Side effect:** to fit the second bracket column, the Models illustration (four chips) shrinks from 1.7 × to
  1.45 × the 22 mm asset height in width. The Data card is about 9 mm wider; the other three cards take that
  from the spare width they shared in v4, and their contents are unchanged.

## Sizes and layout check

| | v4 | v5 |
|---|---|---|
| F-Method | 370 × 137.1 mm (canvas 372 × 139.1) | **unchanged** |
| F-RQ2 | 370 × 212.1 mm (canvas 372 × 214.1) | **unchanged** |

- **Overflow check** (re-run on every build):
  - F-Method: 56 text items, 7 images. F-RQ2: 110 text items, 7 images, 42 chips.
  - Sizes are 24 and 28 pt only.
  - No text leaves its box, overlaps an image or overlaps other text.
- **Background:** transparent (corner alpha 0), with no ink within 3 px of any PNG edge.

## Files

| file | size | `<text>` elements |
|---|---|---|
| `F_Method.pdf` | 0.68 MB | — |
| `F_Method.png` | 1.43 MB | — |
| `F_Method.svg` | 1.01 MB | 0 |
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

## Header centring

| label | ink centre (mm) | chip centre (mm) | difference (Figma px, 10 px = 1 mm) |
|---|---|---|---|
| M1 | 303.20 | 303.21 | -0.13 ✅ |
| M2 | 317.01 | 317.02 | -0.12 ✅ |
| M3 | 331.84 | 331.86 | -0.25 ✅ |
| PAI | 346.85 | 346.85 | +0.03 ✅ |
| PG | 361.05 | 361.08 | -0.35 ✅ |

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
| F_Method | `2,564` | ✅ |
| F_Method | `attacks` | ✅ |
| F_Method | `5,128` | ✅ |
| F_Method | `main` | ✅ |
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

chips: 40 match, 0 differ; header labels: worst offset 0.35 Figma px
