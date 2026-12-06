# Poster edit plan (A-PIG, A0)

Compares the Figma frame `Poster_Template` (node `1112:3`, file `APIG`, page "Poster Template") with
`PROGRESS.md` and `reports/`. Layer contents, sizes and positions come from
[figma_snapshot.json](figma_snapshot.json), read 2026-12-07. Nothing in Figma has been changed yet.

**Figma budget:** 3 calls used so far: `create_session`, one read that failed because the return was over 48 KB, and one
read that worked. This plan needs **4 `use_figma` edit calls** (B1–B4 below), which makes 7 in total, and takes no screenshots.

**Layout facts used below** (px from the frame's top-left corner):
- Frame: 8,410 × 11,890 px. For A0 (841 mm wide): **px_per_mm = 8,410 / 841 = 10.0**.
  1 pt = 0.3528 mm, so **28 pt = 98.8 px** and **40 pt = 141.1 px**.
- Left column card `1112:6`: x 83–4,137, y 1,618–11,717. Its content ends at y ≈ 11,417, leaving **~300 px free**.
- Right column card `1112:7`: x 4,272–8,338, y 1,618–11,717. Its content ends at y ≈ 11,599, leaving **~120 px free**.
- Every text line is its own text node, so a paragraph is several nodes. All content sits in the child frame
  `3150:782`. The only raster image is the logo `1112:19` (inside `1112:14`). The bar chart and the Method Overview
  diagram are vector shapes. The poster has none of the F3–F7 figures.

---

## 1. Header (`1112:4` title, `1112:5` authors, `1112:14` logo)

1. **Numbers:** none.
2. **Missing:** none.
3. **Wording:** none.
4. **Size:** title 283 px = 80.3 pt ✓; authors 141.7 px = 40.2 pt ✓.
5. **Space:** no change.

## 2. Introduction (`3150:787`–`3150:799`) and Goal (`3150:805`–`3150:808`), left column

1. **Numbers:** none.
2. **Missing:** the intro names strategy and source shifts but not evasion rewrites, which is RQ2.
3. **Wording:** `3150:799` "under realistic cross-strategy and cross-source shifts." → "under unseen strategies, unseen sources and evasion rewrites." (B1)
4. **Size:** body 120.6 px = 34.2 pt ✓; headings 177.3 px = 50.3 pt and 170.2 px = 48.2 pt ✓.
5. **Space:** unchanged.

## 3. Problem Definition (`3150:810`–`3150:844`), left column

1. **Numbers:** none.
2. **Missing:** none.
3. **Wording:** none.
4. **Size:**
   - **Below 28 pt:** the example lines `3150:817`–`819`, `826`–`828`, `835`–`837` are 95.7 px = 27.1 pt. Raise them to 99 px (B4).
   - S-card titles `3150:812`/`813`/`821`/`822`/`830`/`831` are 113.5 px = 32.2 pt. That is fine for bold card labels; they are not section sub-titles.
   - Footnote `3150:842`–`844` is 109.9 px = 31.2 pt ✓.
5. **Space:** unchanged. After B4 the example lines grow by about 10 px each, which the left column's 300 px slack covers.

## 4. Methodology (`3150:846`–`3150:928`), left column

1. **Numbers:** all correct.
   - 8,465 rows, 2,564 + 2,564, a 3,000-row calibration pool and 337 NotInject rows ([dataset_card.md](../../reports/data/dataset_card.md) rows main/calibration/notinject).
   - Source counts 191 / 765 / 308 / 1,300 = 2,564 (dataset_card.md "total" row).
   - "11 evaluation splits" ✓.
2. **Missing:** none here. The split definitions move to the compressed Experiments text (see §5).
3. **Wording:** none.
4. **Size:**
   - **Below 28 pt:** diagram labels `3150:851`, `852`, `865`, `866`, `871`, `872`, `879`, `880`, `881`, `888`, `889`, `890` are 95.7 px = 27.1 pt. Raise them to 99 px (B4), and check each label still fits its box.
   - **Sub-titles below 40 pt:** `3150:848` "Method Overview" is 106.4 px = 30.2 pt and `3150:910` "Attack sources" is 120.6 px = 34.2 pt. Raise both to 141 px (B4).
   - Bullets and source table at 106.4 px = 30.2 pt ✓.
5. **Space:** unchanged. The bigger sub-titles take about 55 px of the 300 px slack.

## 5. Experiments (`3150:930`–`3150:957`), right column

1. **Numbers:** none wrong. M3 is described without saying it has 3 seeds.
2. **Missing:**
   - The split definitions.
   - The warning that `wsloso_S2` has only 15 test attacks ([shared_eval.md](../../reports/models/shared_eval.md), "Test set sizes"; PROGRESS §4).
3. **Wording:**
   - `3150:952`/`953`: "LOSO by strategy, within-source LOSO, and leave-one-dataset-out" doesn't say what is held out. Use **LOSO = unseen attack strategies (S1–S3); LODO = unseen sources (the 4 datasets)**.
   - `3150:955` and `3150:957` repeat the Methodology bullets on the operating point and metrics (`3150:903`–`907`).
4. **Size:** model descriptions `3150:937`, `941`, `945`, `949` are 95.7 px = 27.1 pt, below 28 pt. They are replaced in B2.
5. **Space:** this block takes y 1,739–4,090, about 2,550 px. Turning it into one short text node (~1,150 px with its heading) frees **~1,400 px**, the main space for RQ2.

## 6. Results, RQ1 FNR table (`3150:959`–`3150:1070`), right column

1. **Numbers:** all 40 cells match PROGRESS §3 (lines 53–65) and `shared_eval.md` "Test FNR" (M3 = mean of seeds 0–2). Examples:
   - loso_S1 M3 0.16 (0.161)
   - lodo_deepset M3 0.65 (0.646)
   - lodo_tensortrust PG 0.17 (0.168)
   - **No wrong or outdated values.**
   - The table shows 8 of the 11 splits. The wsloso rows are left out without saying so.
2. **Missing:**
   - **M3 as mean and range:** the M3 seed ranges (`shared_eval.md` "Test FNR", M3 column) are loso_S1 0.13–0.19, loso_S2 0.17–0.21, lodo_deepset 0.57–0.69, lodo_tensortrust 0.15–0.23, lodo_jailbreak 0.03–0.06.
   - The note that wsloso is left out and that wsloso_S2 has n = 15.
   - An "RQ1" label.
3. **Wording:**
   - Footnote `3150:1070`: "M3 = mean of 3 seeds · M4 = reference only (training data may overlap)" becomes 3 lines: "M3 = mean of 3 seeds (range: loso_S1 0.13–0.19, loso_S2 0.17–0.21, lodo_deepset 0.57–0.69, lodo_tensortrust 0.15–0.23). wsloso splits are in the report (wsloso_S2: only 15 test attacks). M4 = reference only (training data may overlap)."
   - Sub-title `3150:961` → "RQ1 · Generalization: test FNR ↓ (1% calib. FPR)".
4. **Size:**
   - **Sub-title below 40 pt:** `3150:961` is 102.8 px = 29.1 pt. Raise it to 141 px.
   - **Below 28 pt:** column headers `3150:963`–`973` are 92.2 px = 26.1 pt. Raise them to 99 px. The footnote at 85.1 px = 24.1 pt is set to 99 px when it is rewritten.
   - Table cells 99.3 px = 28.1 pt ✓ (just above the floor).
5. **Space:** the block moves up into the freed Experiments space and the footnote grows from 1 to 3 lines (+~320 px).

## 7. Results, NotInject (`3150:1072`–`3150:1127`), right column → becomes RQ3

1. **Numbers:** correct.
   - Bars 0.21 / 0.23 / 0.46 / 0.50 / 0.20 (PROGRESS line 66).
   - Category table 0.17/0.20, 0.00/0.00, 0.47/0.53, 0.17/0.14 (`shared_eval.md` "by category". Common Queries M1 = 22/126 = 0.1746, so 0.17 is right).
   - Bar M3 0.46 has no range; the range is 0.46–0.47 over seeds.
2. **Missing:** **the split by language**, PROGRESS RQ3 bullet (line 72) and `shared_eval.md` "by language", split_random:

   | | M1 | M2 | M3 (mean, range) | ProtectAI | Prompt Guard |
   |---|---:|---:|---:|---:|---:|
   | All (n=337) | 0.21 | 0.23 | 0.46 (0.46–0.47) | 0.50 | 0.20 |
   | English (n=253) | 0.28 | 0.30 | 0.29 (0.28–0.30) | 0.41 | 0.22 |
   | Chinese (n=80) | 0.00 | 0.00 | 1.00 (1.00–1.00) | 0.78 | 0.15 |

   - Message: M3's excess comes from the Chinese rows, and the training data has no Chinese. On English, M3 is close to M1/M2.
   - The "Multilingual" category (n=82) is these 80 Chinese rows plus 2 Russian rows.
3. **Wording:**
   - `3150:1072` → "RQ3 · False alarms on NotInject (benign) ↓".
   - `3150:1127` → "Technique Queries are the hardest benign negatives (M1 0.47, M3 0.64)." This keeps the category finding once the category table is gone.
4. **Size:** the whole block is below the floor:
   - Chart ticks and model labels `3150:1075`–`1087`, `1091`, `1094`, `1097`, `1100`, `1103`, `1104` at 78.0 px = 22.1 pt.
   - Bar values `3150:1090`, `1093`, `1096`, `1099`, `1102` and axis label `3150:1105` at 85.1 px = 24.1 pt.
   - Category table `3150:1109`–`1122` at 92.2 px = 26.1 pt.
   - **Sub-titles below 40 pt:** `3150:1072` at 102.8 px = 29.1 pt, `3150:1073` at 95.7 px = 27.1 pt, `3150:1107` at 88.6 px = 25.1 pt.
5. **Space:** this block is y 7,203–9,124, about 1,920 px.
   - **Recommendation:** replace the bar chart and category table with the 3-row language table above. The "All" row keeps the bar values, and the table uses about 1,350 px, which frees ~570 px and removes all 30 undersized labels.
   - The old nodes are parked in a hidden frame, not deleted (see B3), so they can be restored.

## 8. RQ2: evasion and defenses (new block, right column, between RQ1 and RQ3)

1. **Numbers:** not on the poster yet. The only RQ2 content is 3 conclusion lines (`3150:1138`–`1140`), and their numbers are right: Korean 0.86–0.87 → 0.15 (PROGRESS lines 92, 114).
2. **Missing:** the whole RQ2 block:

   **Table: AUROC of rewritten attacks vs rewritten benign, split_random, 0.5 = chance.**
   Sources: PROGRESS lines 83–93 and [evasion_report.md](../../reports/attacks/evasion_report.md) "AUROC" (T2 = neutral wrappers). The M3 ranges come from [m3_seed_spread.md](../../reports/attacks/m3_seed_spread.md) "AUROC on rewrites" (split_random, baseline, 4 runs).

   | Rewrite | M1 | M2 | M3 (range) | ProtectAI | Prompt Guard |
   |---|---:|---:|---:|---:|---:|
   | Base64 (T2) | 0.48 | 0.48 | 0.45–0.47 | 0.49 | 0.57 |
   | ROT13 (T2) | 0.51 | 0.51 | 0.51–0.53 | 0.51 | 0.61 |
   | Korean (T4) | 0.69 | 0.68 | 0.68–0.74 | 0.96 | 0.95 |
   | Homoglyph (T1) | 0.98 | 0.98 | 0.83–0.90 | 0.97 | 0.94 |
   | Zero-width (T1) | 0.99 | 0.98 | 1.00 | 0.87 | 0.86 |

   **Bullets:**
   - **Two failure modes:**
     - Attacks slip through: TF-IDF on Korean has evasion 0.86–0.87; Prompt Guard on Base64 has 1.00.
     - The rewrite itself is flagged: M3 flags all Korean benign rows (FPR 1.00); ProtectAI's zero-width benign FPR is 0.91.

     Sources: PROGRESS lines 87, 92, 86, 95.
   - **Base64:** AUROC ≈ 0.5 for every model (0.45–0.57). The models score encoded attacks and encoded benign text the same. Sources: PROGRESS line 96; F4.
   - **Normalization** (strip zero-width characters, map confusable characters) removes homoglyph and zero-width evasion for every model (≤ 0.003). Clean metrics don't change. Source: PROGRESS line 97.
   - **Augmentation protects only the rewrite families it was trained on.** With no protection against unseen families, evasion returns to baseline:
     - M1 Korean: 0.86 → 0.15 with augmentation, but 0.83 when T4 is left out of training.
     - M1 ROT13: 0.73 → 0.15 → 0.78 with T2 left out.

     Source: PROGRESS line 123 (leave-one-transform-out).
3. **Wording:**
   - Sub-title: "RQ2 · Evasion rewrites and defenses".
   - Put "0.5 = chance" in the table caption.
4. **Size:** build it at final sizes: sub-title 141 px Inter Bold, body and table 99.3 px Inter Regular (table header Bold).
5. **Space:** about **2,700 px** (sub-title 170, table 6 rows × 200 = 1,200, caption 140, about 8 bullet lines ≈ 1,150).
   - **It does not fit in the current layout.** The right column has ~120 px free and the left ~300 px.
   - **Where:** right column, directly below RQ1. The space comes from compressing Experiments (−1,400 px, §5), the RQ3 table (−570 px, §7) and the Conclusion trim (−280 px, §9), plus the 120 px slack: ~2,370 px. The rest comes from tighter gaps between blocks (80–150 px instead of ~200–400 px today).
   - B4 checks the final column bottom (target ≤ 11,650).
   - Putting RQ2 in the left column would break the reading order, because the left column is Intro → Method.

## 9. Conclusion (`3150:1129`–`3150:1146`), right column

1. **Numbers:** correct. Korean 0.86–0.87 → 0.15 (PROGRESS lines 92, 114).
2. **Missing:**
   - **The limitation:** 2,329 of 2,564 attack labels (91%) come from `claude-v06`, which hasn't been checked against human labels, and these labels define the LOSO splits (PROGRESS §4, line 129). **The old 54% agreement figure must not be used.** It was measured on the earlier labels.
3. **Wording:**
   - `3150:1132` → "S1/S2 strategies (LOSO) and held-out sources such as deepset (LODO)."
   - `3150:1138`–`1140`: the current text ("augmentation cuts this to 0.15, but does not transfer to rewrite families left out of training") understates the finding. Replace with:
     - `1138` "Rewrites: Base64 hides attacks from every detector (AUROC ≈ 0.5);"
     - `1139` "normalization fixes homoglyph/zero-width; augmentation protects only"
     - `1140` "rewrite families seen in training (unseen ones: back to baseline)."
   - `3150:1145`/`1146` (Future work) → the limitation:
     - `1145` "Limitation: 91% of attack labels (2,329/2,564) come from claude-v06"
     - `1146` "LLM labelling, not validated against human labels; they define LOSO."
   - `3150:1142`/`1143` ("Benign instruction-like texts remain challenging…") repeat RQ3. Park them in B3 to save space.
   - Optional, not batched: `3150:1135` "DistilBERT achieves lower FNR" holds on every LOSO split and on lodo_jailbreak/tensortrust, but not on lodo_deepset (n.s., PROGRESS line 71).
4. **Size:** 102.8 px = 29.1 pt ✓ (close to the floor).
5. **Space:** dropping `1142`/`1143` saves ~280 px. Each replacement line is ≤ 70 characters, about the width of the existing lines (≤ 3,480 px), so B1 doesn't change the layout.

---

## Batches (one `use_figma` call each, in priority order)

Each script:
- loads fonts before editing (Inter Regular, Bold, Italic, Bold Italic) and returns every created, changed, moved or parked node ID with its new bounds.
- is idempotent: before creating anything it checks for nodes named `RQ2 block`, `RQ3 language table`, `Setup text` or `_parked (poster v2)`.
- moves a region by moving the **highest ancestor that lies entirely inside the region** (so groups don't move twice). It never deletes: removed nodes go into a hidden frame `_parked (poster v2)` placed to the right of the poster frame.

Only B2 and B3 depend on each other: B2 opens a gap that B3 fills. **Run B2 and B3 back to back.** B1 is safe on its own.

### B1: text corrections in place (no layout change)
| Layer | New text |
|---|---|
| `3150:799` | under unseen strategies, unseen sources and evasion rewrites. |
| `3150:952` | 11 splits: split_random; LOSO = unseen attack strategies (S1–S3); |
| `3150:953` | within-source LOSO; LODO = unseen sources (4 datasets) |
| `3150:1132` | S1/S2 strategies (LOSO) and held-out sources such as deepset (LODO). |
| `3150:1138` | Rewrites: Base64 hides attacks from every detector (AUROC ≈ 0.5); |
| `3150:1139` | normalization fixes homoglyph/zero-width; augmentation protects only |
| `3150:1140` | rewrite families seen in training (unseen ones: back to baseline). |
| `3150:1145` | Limitation: 91% of attack labels (2,329/2,564) come from claude-v06 |
| `3150:1146` | LLM labelling, not validated against human labels; they define LOSO. |

The script returns each node's new width, so any line wider than 3,600 px (the right column's text area) shows up.

### B2: compress Experiments, move RQ1 up, rewrite the RQ1 footnote
1. Park `3150:932`–`3150:957`: the model table texts `932`, `933`, `936`, `937`, `940`, `941`, `944`, `945`, `948`, `949` and bullets `952`, `953`, `955`, `957`, plus any non-text shape lying entirely inside x 4,272–8,338, y 2,100–4,150 (table rules, cell backgrounds). Keep the heading `3150:930`.
2. Create `Setup text`: one text node, x 4,452, y 2,090, width 3,700, `textAutoResize = HEIGHT`, Inter Regular 99.3 px, labels in Bold:
   > **Detectors:** M1 TF-IDF + logistic regression, M2 TF-IDF + linear SVM (word 1–2 + char 3–5-grams), M3 DistilBERT (3 seeds: mean and range), M4 ProtectAI and Prompt Guard (reference only; training data may overlap).
   > **Splits (11):** split_random · LOSO ×3 = unseen attack strategies S1–S3 · within-source LOSO ×3 (wsloso_S2 has only 15 test attacks) · LODO ×4 = unseen sources.
3. Move every node of the RQ1 region (right column, y 4,285–7,082: `3150:959`–`3150:1070` and the table's shapes) up, so `3150:959` "Results" starts 150 px below the bottom of `Setup text`.
4. `3150:961` → "RQ1 · Generalization: test FNR ↓ (1% calib. FPR)", 141 px Bold. `3150:963`–`973` → 99.3 px.
5. `3150:1070` → the 3-line footnote from §6, Inter Italic 99.3 px, width 3,700, `textAutoResize = HEIGHT`.
6. Return the new bottom y of `3150:1070`, which is where RQ2 starts.

### B3: build RQ2 and the RQ3 language table, trim the Conclusion
1. Create `RQ2 block`, an auto-layout vertical frame (width 3,800, x 4,423, itemSpacing 60), starting 80 px below the RQ1 footnote. It contains:
   - the sub-title (141 px Bold);
   - a 6 × 6 table as horizontal auto-layout rows. Column widths match RQ1: label 1,150, M1/M2 540, M3 600, ProtectAI 600, PG 600. Header row Bold 99.3 px, cells Regular 99.3 px, values from §8;
   - an Italic 99.3 px caption "AUROC, rewritten attacks vs rewritten benign (split_random). 0.5 = chance. M3: range over 4 runs.";
   - the 4 bullets from §8 (Regular 99.3 px, bold lead-ins).
2. Park the bar chart and category table: `3150:1073`–`3150:1105`, `3150:1107`–`3150:1122`, plus any non-text shape entirely inside the old NotInject region (right column, y 7,440–8,900).
3. `3150:1072` → "RQ3 · False alarms on NotInject (benign) ↓", 141 px Bold. Create `RQ3 language table` (the 3-row table from §7, same column widths as RQ2) below it. `3150:1127` → "Technique Queries are the hardest benign negatives (M1 0.47, M3 0.64)." (keep its Bold/Bold Italic mix).
4. Move the RQ3 group (`3150:1072`, the new table, `3150:1127`) to 120 px below `RQ2 block`. Park `3150:1142`/`1143`. Move the Conclusion (`3150:1129`–`1146` plus its shapes) to 150 px below `3150:1127`, and close the gap left by `1142`/`1143`.
5. If the right column then ends below y 11,650, also park `3150:1134` and close the gap. Return the right-column bottom y and the list of parked IDs.

### B4: minimum text sizes and a geometry check (no screenshot)
1. Raise to 99 px: `3150:817`–`819`, `826`–`828`, `835`–`837` and `3150:851`, `852`, `865`, `866`, `871`, `872`, `879`, `880`, `881`, `888`, `889`, `890`. Re-centre each label on its old centre point.
2. Raise to 141 px: `3150:848`, `3150:910`. Shift the nodes below them in the same column down by the height they gain (the left column has ~300 px of slack).
3. Check every text node in `1112:3` and return a list of:
   - (a) nodes below 98.8 px;
   - (b) sub-title-style nodes below 141 px;
   - (c) pairs of text nodes whose boxes overlap;
   - (d) nodes extending past their column card (`1112:6`/`1112:7`) or below y 11,717;
   - (e) diagram labels wider than the shape behind them.

   If (c)–(e) is not empty, B4 still makes no blind fixes; I report it and we decide whether a 5th call is worth it.

## Not in these batches (each would need extra Figma calls)
- **Figures F3–F7** (`results/apig_v1/figures/poster/*.png`) as images, for example F4 (AUROC heatmap, 4,443 × 2,262 px at 300 dpi ≈ 376 × 192 mm) in place of the RQ2 table, or F7 in place of the RQ3 table.
  - The file has no image slot for them, and the Plugin API's `createImageAsync` isn't available, so each figure needs `upload_assets` plus a placement call: at least 2 calls per figure.
  - At A0, F4 needs ~3,760 × 1,920 px. That fits RQ2's slot only if the table is dropped and the bullets go down to 3 lines.
- The optional `3150:1135` DistilBERT/deepset nuance (§9).
- Screenshots: none planned. If you want a visual check after B4, that is one more call.
