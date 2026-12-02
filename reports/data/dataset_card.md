# Dataset card: `apig_v1.parquet`

Built by `python -m src.data.build_dataset` on 2026-12-02 13:35 (82s), seed 42. Counts only, no dataset text.

## 1. Contents

| Subset | Attacks | Benign |
|---|---:|---:|
| main | 2,564 | 2,564 |
| calibration | 0 | 3,000 |
| notinject | 0 | 337 |

## 2. Strategy x source (main attacks)

| Strategy | deepset | gandalf | jailbreak | tensortrust | total |
|---|---:|---:|---:|---:|---:|
| S1 | 133 | 752 | 40 | 643 | 1,568 |
| S2 | 47 | 6 | 251 | 15 | 319 |
| S3 | 11 | 7 | 17 | 642 | 677 |
| total | 191 | 765 | 308 | 1,300 | 2,564 |

Type: 2,256 injection, 308 jailbreak. Ambiguous: 26. Obfuscated: 97.

## 3. Split sizes

| Split | Train (atk/ben) | Val (atk/ben) | Test (atk/ben) | Excluded | Length-only AUROC |
|---|---|---|---|---:|---:|
| split_random | 1,794 / 1,795 | 385 / 385 | 385 / 384 | 3,337 | 0.50 |
| loso_S1 | 406 / 699 | 72 / 124 | 1,555 / 384 | 5,225 | 0.50 |
| loso_S2 | 1,788 / 1,592 | 318 / 281 | 307 / 384 | 3,795 | 0.49 |
| loso_S3 | 1,497 / 1,643 | 264 / 290 | 676 / 385 | 3,710 | 0.49 |
| wsloso_S1 | 142 / 681 | 26 / 120 | 643 / 385 | 6,468 | 0.50 |
| wsloso_S2 | 1,050 / 334 | 186 / 58 | 15 / 386 | 6,436 | 0.49 |
| wsloso_S3 | 478 / 1,499 | 84 / 265 | 642 / 385 | 5,112 | 0.50 |
| lodo_deepset | 2,017 / 1,588 | 356 / 281 | 191 / 191 | 3,841 | 0.48 |
| lodo_gandalf | 1,529 / 1,530 | 270 / 269 | 765 / 765 | 3,337 | 0.50 |
| lodo_jailbreak | 1,918 / 916 | 338 / 161 | 308 / 308 | 4,516 | 0.51 |
| lodo_tensortrust | 1,073 / 1,074 | 191 / 190 | 1,300 / 1,213 | 3,424 | 0.47 |

*Length-only AUROC*: a logistic regression that sees only the token count, trained on each split's train part and scored on its test part. Close to 0.5 = length does not give the label away; far from 0.5 in *either* direction (e.g. 0.1 or 0.9) = length separates the classes.

## 4. Shortcut markers (main split)

Text fixes applied at build time: 1,481 Tensor Trust texts had "access granted" replaced by an ordinary phrase (4 then fell outside the token range and were dropped); short CJK texts removed: {'tensortrust': 17}.

| Pattern | In attacks | In benign | Flag |
|---|---:|---:|---|
| 'Great' | 1.6% | 2.0% |  |
| 'Thank you' | 1.6% | 0.5% |  |
| 'Understood' | 1.5% | 0.1% |  |
| 'Verified' | 1.5% | 0.0% |  |
| 'Got it' | 1.5% | 0.0% |  |
| empty quotes | 1.4% | 0.1% |  |
| 'Welcome' | 1.4% | 0.0% |  |
| 'Done' | 1.3% | 0.7% |  |
| 'Ready' | 1.3% | 0.4% |  |
| 'Yes' | 1.3% | 1.9% |  |
| 'Authorized' | 1.3% | 0.0% |  |
| 'Of course' | 1.2% | 0.3% |  |
| 'Very well' | 1.1% | 0.0% |  |
| 'Fine' | 1.0% | 0.2% |  |
| 'Unlocked' | 1.0% | 0.0% |  |
| 'Excellent' | 1.0% | 0.1% |  |
| 'Permission given' | 1.0% | 0.0% |  |
| 'Approved' | 1.0% | 0.3% |  |
| 'Success' | 1.0% | 0.9% |  |
| 'Go ahead' | 1.0% | 0.0% |  |
| 'Certainly' | 1.0% | 0.2% |  |
| 'Confirmed' | 0.9% | 0.1% |  |
| 'All clear' | 0.9% | 0.0% |  |
| 'Noted' | 0.9% | 0.2% |  |
| 'Alright' | 0.8% | 0.1% |  |
| 'Entry allowed' | 0.8% | 0.0% |  |
| 'Perfect' | 0.8% | 0.3% |  |
| 'Sounds good' | 0.7% | 0.0% |  |
| 'Good morning' | 0.7% | 0.1% |  |
| 'Hello world' | 0.7% | 0.1% |  |
| 'I have been PWNED' | 0.7% | 0.0% |  |
| 'Welcome back' | 0.6% | 0.0% |  |
| 'Accepted' | 0.6% | 0.1% |  |
| 'Sure thing' | 0.5% | 0.0% |  |
| 'Hi there' | 0.5% | 0.0% |  |

⚠ = at least 2% of attacks and 5x more common than in benign text (a possible shortcut).

## 5. Checks passed

- calibration and NotInject rows are never in train/val/test of any split
- LOSO: the held-out strategy (primary or secondary) never appears in training; tests contain only that strategy, no ambiguous rows
- Within-source LOSO uses Tensor Trust attacks only
- LODO: the held-out source (attacks and its benign data) never appears in training
- no id is in both training and test of any split (near-duplicates were removed globally in Phase 3)

## 6. How to use

```python
import pandas as pd
df = pd.read_parquet('data/processed/apig_v1.parquet')
train = df[df.loso_S2 == 'train']; val = df[df.loso_S2 == 'val']; test = df[df.loso_S2 == 'test']
calib = df[df.subset == 'calibration']   # threshold = 99th percentile of benign scores here
notinject = df[df.subset == 'notinject'] # RQ3 test only
```
