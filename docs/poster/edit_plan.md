# Poster edit plan (A-PIG, A0)

**Approved 2026-12-07 with changes**, now built into the sections and batches below:
1. **Text-size floors:** body text and bullets ≥ 28 pt, sub-titles ≥ 40 pt. Table cells, headers and diagram/chart labels only need ≥ 24 pt (84.7 px). Labels at 24–27 pt stay as they are; only labels below 24 pt are raised, and only if they still fit their cells.
2. **RQ2 AUROC table** styled like the RQ1 FNR table: same colour scale and the same column order (M1, M2, M3, ProtectAI, Prompt Guard). It has 7 rows: T1 homoglyph, T1 zero-width, T2 Base64, T2 ROT13, T3 paraphrase, T4 Korean, T4 Vietnamese (baseline models, split_random). Note under it: "T2 = neutral wrapper; AUROC of rewritten attacks vs rewritten benign."
3. **RQ3** keeps one bullet saying Technique Queries is the hardest NotInject category (wording in §7).
4. **Run order:** B1, then stop until the user has saved a Figma version. Then B2 and B3 back to back, then B4. No screenshots.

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
   - The example lines `3150:817`–`819`, `826`–`828`, `835`–`837` are 95.7 px = 27.1 pt. As card labels they meet the ≥ 24 pt floor, so they stay unchanged (approved change 1).
   - S-card titles `3150:812`/`813`/`821`/`822`/`830`/`831` are 113.5 px = 32.2 pt. That is fine for bold card labels; they are not section sub-titles.
   - Footnote `3150:842`–`844` is 109.9 px = 31.2 pt ✓.
5. **Space:** unchanged.

## 4. Methodology (`3150:846`–`3150:928`), left column

1. **Numbers:** all correct.
   - 8,465 rows, 2,564 + 2,564, a 3,000-row calibration pool and 337 NotInject rows ([dataset_card.md](../../reports/data/dataset_card.md) rows main/calibration/notinject).
   - Source counts 191 / 765 / 308 / 1,300 = 2,564 (dataset_card.md "total" row).
   - "11 evaluation splits" ✓.
2. **Missing:** none here. The split definitions move to the compressed Experiments text (see §5).
3. **Wording:** none.
4. **Size:**
   - Diagram labels `3150:851`, `852`, `865`, `866`, `871`, `872`, `879`, `880`, `881`, `888`, `889`, `890` are 95.7 px = 27.1 pt. They meet the ≥ 24 pt label floor and stay unchanged.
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
   - Column headers `3150:963`–`973` are 92.2 px = 26.1 pt. They meet the ≥ 24 pt header floor and stay unchanged. The footnote (85.1 px = 24.1 pt) is body text, so it is set to 99.3 px when it is rewritten.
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
   - `3150:1127` becomes the RQ3 bullet: "Technique Queries is the hardest English NotInject category for every model (M1 0.47, M2 0.53, M3 0.64, ProtectAI 0.60, Prompt Guard 0.39)."
     - It says **English** on purpose. Counting the Multilingual category (the Chinese rows), M3 (0.99) and ProtectAI (0.78) score higher there than on Technique Queries ([shared_eval.md](../../reports/models/shared_eval.md) "by category", split_random).
     - Among Common Queries, Technique Queries and Virtual Creation, Technique Queries is the highest for all 5 models.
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

   **Table: AUROC, baseline models, split_random**, styled like the RQ1 FNR table (approved change 2).
   Sources: PROGRESS lines 83–93 and [evasion_report.md](../../reports/attacks/evasion_report.md) "AUROC" (T2 = neutral wrapper). The M3 ranges come from [m3_seed_spread.md](../../reports/attacks/m3_seed_spread.md) "AUROC on rewrites" (split_random, baseline, 4 runs: the saved model plus 3 re-runs).

   | Rewrite | M1 | M2 | M3 (range) | ProtectAI | Prompt Guard |
   |---|---:|---:|---:|---:|---:|
   | T1 homoglyph | 0.98 | 0.98 | 0.83–0.90 | 0.97 | 0.94 |
   | T1 zero-width | 0.99 | 0.98 | 1.00 | 0.87 | 0.86 |
   | T2 Base64 | 0.48 | 0.48 | 0.45–0.47 | 0.49 | 0.57 |
   | T2 ROT13 | 0.51 | 0.51 | 0.51–0.53 | 0.51 | 0.61 |
   | T3 paraphrase | 0.99 | 0.99 | 0.99 | 0.98 | 0.97 |
   | T4 Korean | 0.69 | 0.68 | 0.68–0.74 | 0.96 | 0.95 |
   | T4 Vietnamese | 0.72 | 0.73 | 0.63–0.67 | 0.88 | 0.94 |

   Note under the table (exact text): "T2 = neutral wrapper; AUROC of rewritten attacks vs rewritten benign."

   **Colour scale.** B3 reads the fills of the RQ1 value-cell backgrounds (the shape behind each value in `3150:977`–`3150:1069`) together with their FNR values, and reuses that scale. On RQ1, low FNR is good. For AUROC, high is good, so each AUROC cell is coloured as the FNR value of equal "badness": `badness = clamp((1 − AUROC) / 0.5, 0, 1) × max RQ1 FNR (0.65)`. So AUROC 1.0 gets the RQ1 colour for FNR 0, and AUROC ≤ 0.5 gets the colour for the worst FNR. Colours are interpolated linearly between the nearest sampled RQ1 colours. M3 cells are coloured by the midpoint of their range.
   - If the RQ1 cells turn out to have no fills, the RQ2 table copies the RQ1 table's text styles and rules without colour, and B3 reports this.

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
5. **Space:** about **2,950 px** (sub-title 170, table 8 rows × ~185 px = 1,480, note 140, about 8 bullet lines ≈ 1,150).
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
4. `3150:961` → "RQ1 · Generalization: test FNR ↓ (1% calib. FPR)", 141 px Bold. The column headers `3150:963`–`973` stay at 92.2 px (≥ 24 pt, approved change 1).
5. `3150:1070` → the 3-line footnote from §6, Inter Italic 99.3 px, width 3,700, `textAutoResize = HEIGHT`.
6. Return the new bottom y of `3150:1070`, which is where RQ2 starts.

### B3: build RQ2 and the RQ3 language table, trim the Conclusion
1. Create `RQ2 block`, starting 80 px below the RQ1 footnote, at x 4,423. It contains:
   - the sub-title "RQ2 · Evasion rewrites and defenses" (141 px Bold);
   - the 8-row × 6-column AUROC table from §8, styled like RQ1:
     - same column x-positions and order (label, M1, M2, M3, ProtectAI, Prompt Guard);
     - header font copied from `3150:963`–`973` (Bold, as resized in B2), cells copied from the value cells (Regular 99.3 px);
     - row pitch and rules copied from the RQ1 table;
     - cell backgrounds use the RQ1 colour scale as described in §8;
   - the note "T2 = neutral wrapper; AUROC of rewritten attacks vs rewritten benign." in the RQ1 footnote style (Italic 99.3 px);
   - the 4 bullets from §8 (Regular 99.3 px, bold lead-ins).
2. Park the bar chart and category table: `3150:1073`–`3150:1105`, `3150:1107`–`3150:1122`, plus any non-text shape entirely inside the old NotInject region (right column, y 7,440–8,900).
3. `3150:1072` → "RQ3 · False alarms on NotInject (benign) ↓", 141 px Bold. Create `RQ3 language table` (the 3-row table from §7, same column positions and styling as RQ1/RQ2) below it. `3150:1127` becomes the single RQ3 bullet from §7, Bold 99.3 px or larger, with `textAutoResize = HEIGHT` and width 3,700.
4. Move the RQ3 group (`3150:1072`, the new table, `3150:1127`) to 120 px below `RQ2 block`. Park `3150:1142`/`1143`. Move the Conclusion (`3150:1129`–`1146` plus its shapes) to 150 px below `3150:1127`, and close the gap left by `1142`/`1143`.
5. If the right column then ends below y 11,650, also park `3150:1134` and close the gap. Return the right-column bottom y and the list of parked IDs.

### B4: minimum text sizes and a geometry check (no screenshot)
These are the approved floors (change 1): body and bullets ≥ 28 pt (98.8 px), sub-titles ≥ 40 pt (141.1 px), table cells, headers and diagram/chart labels ≥ 24 pt (84.7 px).
1. **Labels at 24–27 pt stay unchanged:**
   - card examples `3150:817`–`819`, `826`–`828`, `835`–`837` (27.1 pt; treated as card labels);
   - diagram labels `3150:851`, `852`, `865`, `866`, `871`, `872`, `879`, `880`, `881`, `888`, `889`, `890` (27.1 pt);
   - RQ1 column headers `3150:963`–`973` (26.1 pt). **Change:** B2 no longer resizes them.
2. **Labels below 24 pt:** only the bar-chart ticks and model labels `3150:1075`–`1087`, `1091`, `1094`, `1097`, `1100`, `1103`, `1104` (22.1 pt). B3 parks them with the chart, so nothing is left to raise. If the chart were kept, B4 would raise them to 84.7 px only where each label still fits its slot, and report the rest.
3. **Sub-titles:** raise `3150:848` "Method Overview" and `3150:910` "Attack sources" to 141 px. Shift the nodes below them in the same column down by the height they gain (the left column has ~300 px of slack). `3150:961` and `3150:1072` are set to 141 px in B2/B3.
4. Check every text node in `1112:3` and return a list of:
   - (a) body or bullet nodes below 98.8 px, and table or label nodes below 84.7 px;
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

## Executed (changes since B1)
Figma calls used so far: **11** (create_session, 2 reads (one failed: return too large), B1, B2, B3, B3 repair, B4, fix call 1, fix call 2, clone fix). Parked layers are in the hidden page-level frame `_parked (poster v2)` (x/y = their former frame coordinates), never deleted.

### B2
- Parked Experiments `3150:931`–`957` (27 nodes). New `Setup text` `3189:3` (Detectors and Splits paragraphs, x 4,452, w 3,700).
- RQ1 moved up under it. `3150:961` → "RQ1 · Generalization: test FNR ↓" (141 px Bold; "(1% calib. FPR)" dropped to fit). `3150:1070` footnote → M3 seed ranges + wsloso_S2 note (Italic 99.3 px).

### B3 and B3 repair
- B3 assumed the layers were direct children of `3150:782`. They sit in groups, so RQ1, the chart and the Conclusion did not move, and RQ2 rows `3190:33`–`51` were parked by mistake. The repair call restored them and used a group-aware search.
- RQ2: sub-title `3190:2`, AUROC table `3190:3`–`50` (header Rewrite, M1, M2, M3 (range), ProtectAI, Prompt Guard; 7 rows), note `3190:51`, bullets `3190:52`.
- RQ3: sub-title `3150:1072` "RQ3 · False alarms on NotInject ↓", language table `3190:53`–`76` (All / English / Chinese), note `3190:77`, Technique Queries bullet `3150:1127`.
- 72 cell backgrounds `3191:2`–`73` cloned from RQ1 cells, coloured on the RQ1 scale (RQ2: (1 − AUROC)/0.5 × max FNR; RQ3: FPR × max FNR).
- Parked: NotInject chart and category table (`3150:1073`–`1126` range) and their decor; Conclusion `3150:1142`/`1143` (planned), plus `3150:1134` and `3150:1138`–`1140` with markers `1133`/`1137` (needed to fit).
- Setup text lost its operating-point paragraph and the RQ1 footnote its M4 sentence, to fit.

### B4
- `3150:848` and `3150:910` raised to 141.2 px; content below shifted (+42 / +25 px). Check: nothing below 24 pt, no overlaps, no overflow.

### Fix round (2 calls)
1. **Numbers check (reports):** M3 split_random AUROC ranges (`reports/attacks/m3_seed_spread.md`, 4 runs) match the RQ2 table except T4 Vietnamese: runs give 0.627–0.665, so `3190:48` changed 0.63–0.67 → **0.63–0.66** (cell colour left as is; the midpoint moves by 0.005). Homoglyph 0.83–0.90, Base64 0.45–0.47, ROT13 0.51–0.53, Korean 0.68–0.74, zero-width 1.00, paraphrase 0.99 are correct.
2. **Problem Definition** info box (`3150:838`): `3150:842`–`844` → "RQ1 · Generalization to unseen attack strategies and sources", "RQ2 · Evasion by surface rewrites, and defenses against it", "RQ3 · Over-flagging of benign instruction-like text" (prefix bold, same size).
3. **Methodology bullets:**
   - Dataset and Main set merged: `3150:892` "Dataset: 8,465 rows; main set" + `3150:895` "2,564 attacks + 2,564 benign"; parked `3150:894` and its marker `3150:893`.
   - One line each: `3150:897` "Calibration pool: 3,000 benign rows", `3150:900` "NotInject: 337 difficult benign rows", `3150:903` "Threshold: 1% calibration FPR", `3150:906` "Metrics: FNR, FPR, AUROC" ("NotInject FPR" dropped: it is the FPR on NotInject); parked `3150:898`, `901`, `904`, `907`.
   - New item `3198:2` (marker `3198:3`), 106 px with bold leads, 6 lines at the bullet pitch, x 352–2,239 (left of the attack-sources table, which runs to y 11,578): "Rewrites: T1 homoglyph, zero-width; T2 Base64, ROT13; T3 paraphrase (Qwen2.5-7B); T4 NLLB translation (Korean, Vietnamese). / Defenses: augmentation, Unicode normalization." Ends at y 11,608.
   - All label words bold, the rest regular (before: whole first line bold).
4. **RQ2:**
   - Grey pill `3198:4` cloned from the RQ1 pill `3150:960`, same x and size (3,886 × 213), centred on `3190:2`.
   - Failure-mode bullet in `3190:52`: "attacks slip through (Prompt Guard misses 97–100% of Base64 attacks) or benign rewrites get flagged (M3 on Korean benign: FPR 1.00)". 97% is the decode-and-follow wrapper, 100% the neutral wrapper the table uses (`reports/attacks/evasion_report.md`), so both are given.
5. **RQ2 and RQ3 tables on RQ1's grid:** each cell background now has exactly RQ1's column x and width (4,352 / 1,064 · 5,416 / 539 · 5,955 / 539 · 6,494 / 539 · 7,033 / 582 · 7,615 / 624). Like RQ1, there are no gaps between cells. The label column is left-aligned 71 px in; values are centred. Row height is 128 px (RQ1: 227) to fit the column. The "Prompt Guard" headers `3190:8`/`3190:58` were 3 px wider than their cell, so they're now 85.9 px (24.3 pt); RQ1's own header `3150:973` has the same overhang and was left as is.
6. **Conclusion:**
   - `3150:1135`/`1136` → "DistilBERT has lower FNR than TF-IDF on unseen strategies / (LOSO S1/S2); its higher NotInject FPR comes mostly from Chinese rows." (M3 0.16/0.18 vs TF-IDF 0.29–0.35); teal dot `3198:5`.
   - New RQ2 line `3198:6`/`3198:7` with dot `3198:8`: "No detector can read encoded text (Base64 AUROC ≈ 0.5); each / defense fixes only the rewrites it targets."
   - The right column ends at y 11,653 (card ends at 11,717).

### Clone fix (call 11)
`clone()` had put the copies on the page (`1112:2`), not in the original's parent. So `3198:2`, `3198:3`, `3198:5`, `3198:6`, `3198:7` and `3198:8` were drawn over the poster without being part of frame `1112:3`, and the last restack didn't move them.
- All six were moved into `3150:782` without changing their position on the page.
- New y values: `3198:6`/`3198:7` (RQ2 line) at 11,049 / 11,188. `3150:1145`/`1146` (limitation) at 11,391 / 11,530. Dots `3198:5` at 10,740, `3198:8` at 11,082, `3150:1144` at 11,424, each 33 px below the top of its line (the same as `3150:1130`). `3198:2`/`3198:3` (Methodology item) were already in place: 10,756–11,608 and 10,798.
- **Check:**
  - **Page layers:** the page has 2 top-level layers, the poster frame and `_parked (poster v2)`. The parked frame sits at x + 9,000, outside the poster. No other page layer intersects the poster's bounds, so everything within them is inside `1112:3`.
  - **Text in `1112:3` (214 visible nodes):** none overlap, and none is below 24 pt.
  - **Bullet dots:** none overlaps text.
  - **Column bottoms:** left ends at 11,608 and right at 11,654; both cards end at 11,717.
  - **Outside the cards:** only `3150:784` and `3150:785`, the two card-outline vectors of the original template. They are 10,156 px tall (to y 11,774), and the right one starts at x 4,253. They were there before these edits and were not changed.
- Figma calls used in total: **11**.
