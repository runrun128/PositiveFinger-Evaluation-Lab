# PositiveFinger evaluation report

- Generated: `2026-12-12T06:24:07Z`
- Gold label source preference: `auto`
- **Sensitivity mode:** engine-flagged sarcasm is scored as `negative` instead of `ambiguous`.
- Frozen test: `positivefinger-1000` v2 (1000 records, sha256 `c1ace09c50d09f33…`)
- Human-reviewed: **0 / 1000**

> Provisional labels come from AI generation or template construction. They are not human ground truth; rows with `label_source=human` are the only reviewed labels.

## Run comparison

| run | engine | n | accuracy | macro F1 | weighted F1 | pos P/R/F1 | negative→positive | positive→negative |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `app-compare` | app | 1000 | 0.339 | 0.218 | 0.218 | 0.44/0.36/0.39 | 27 | 0 |
| `app-v2` | app | 1000 | 0.553 | 0.500 | 0.500 | 0.51/0.65/0.57 | 68 | 27 |
| `engine-default` | engine-default | 1000 | 0.553 | 0.500 | 0.500 | 0.51/0.65/0.57 | 68 | 27 |
| `engine-no-contrast` | engine-no-contrast | 1000 | 0.560 | 0.514 | 0.514 | 0.51/0.65/0.57 | 68 | 25 |
| `engine-no-sarcasm` | engine-no-sarcasm | 1000 | 0.550 | 0.497 | 0.497 | 0.50/0.66/0.57 | 73 | 25 |
| `legacy` | legacy | 1000 | 0.339 | 0.218 | 0.218 | 0.44/0.36/0.39 | 27 | 0 |
| `simple-dictionary` | simple-dictionary | 1000 | 0.417 | 0.277 | 0.277 | 0.45/0.67/0.54 | 85 | 0 |
| `v2` | v2 | 1000 | 0.553 | 0.500 | 0.500 | 0.51/0.65/0.57 | 68 | 27 |

## app-compare

Engine: `app(compare)` ・ records: 1000

### Confusion matrix (gold → predicted)

| gold \ predicted | positive | negative | neutral | ambiguous |
| --- | ---: | ---: | ---: | ---: |
| **positive** | 89 | 0 | 161 | 0 |
| **negative** | 27 | 0 | 223 | 0 |
| **neutral** | 0 | 0 | 250 | 0 |
| **ambiguous** | 85 | 0 | 165 | 0 |

### Per-class

| label | precision | recall | F1 | support |
| --- | ---: | ---: | ---: | ---: |
| positive | 0.443 | 0.356 | 0.395 | 250 |
| negative | 0.000 | 0.000 | 0.000 | 250 |
| neutral | 0.313 | 1.000 | 0.477 | 250 |
| ambiguous | 0.000 | 0.000 | 0.000 | 250 |

### Error counts

- **positive_miss**: 0 — positive → negative (喜びの取りこぼし)
- **negative_as_positive**: 27 — negative → positive (ネガティブをポジティブと誤判定)
- **negative_miss**: 223 — negative → neutral (不満の取りこぼし)
- **false_alarm**: 0 — neutral → negative (中立をネガティブと誤判定)

### By label source

| source | n | accuracy | macro F1 |
| --- | ---: | ---: | ---: |
| construction | 1000 | 0.339 | 0.218 |

### By category

| category | n | accuracy | neg→pos | pos→neg |
| --- | ---: | ---: | ---: | ---: |
| complex_emotion | 125 | 0.000 | 0 | 0 |
| context_dependent | 125 | 0.000 | 0 | 0 |
| contrast | 50 | 0.200 | 3 | 0 |
| daily_conversation | 120 | 0.650 | 0 | 0 |
| negation | 60 | 0.000 | 5 | 0 |
| negative_expression | 90 | 0.000 | 0 | 0 |
| neutral | 190 | 1.000 | 0 | 0 |
| positive_expression | 140 | 0.421 | 0 | 0 |
| sarcasm | 50 | 0.000 | 19 | 0 |
| slang | 50 | 0.040 | 0 | 0 |

Charts: `Reports/confusion_app-compare.svg`, `Reports/f1_app-compare.svg`, `Reports/distribution_app-compare.svg`

## app-v2

Engine: `app(v2)` ・ records: 1000

### Confusion matrix (gold → predicted)

| gold \ predicted | positive | negative | neutral | ambiguous |
| --- | ---: | ---: | ---: | ---: |
| **positive** | 162 | 27 | 57 | 4 |
| **negative** | 68 | 113 | 58 | 11 |
| **neutral** | 0 | 0 | 250 | 0 |
| **ambiguous** | 89 | 13 | 120 | 28 |

### Per-class

| label | precision | recall | F1 | support |
| --- | ---: | ---: | ---: | ---: |
| positive | 0.508 | 0.648 | 0.569 | 250 |
| negative | 0.739 | 0.452 | 0.561 | 250 |
| neutral | 0.515 | 1.000 | 0.680 | 250 |
| ambiguous | 0.651 | 0.112 | 0.191 | 250 |

### Error counts

- **positive_miss**: 27 — positive → negative (喜びの取りこぼし)
- **negative_as_positive**: 68 — negative → positive (ネガティブをポジティブと誤判定)
- **negative_miss**: 58 — negative → neutral (不満の取りこぼし)
- **false_alarm**: 0 — neutral → negative (中立をネガティブと誤判定)

### By label source

| source | n | accuracy | macro F1 |
| --- | ---: | ---: | ---: |
| construction | 1000 | 0.553 | 0.500 |

### By category

| category | n | accuracy | neg→pos | pos→neg |
| --- | ---: | ---: | ---: | ---: |
| complex_emotion | 125 | 0.224 | 0 | 0 |
| context_dependent | 125 | 0.000 | 0 | 0 |
| contrast | 50 | 0.280 | 11 | 3 |
| daily_conversation | 120 | 0.817 | 3 | 0 |
| negation | 60 | 0.000 | 24 | 24 |
| negative_expression | 90 | 0.678 | 2 | 0 |
| neutral | 190 | 1.000 | 0 | 0 |
| positive_expression | 140 | 0.807 | 0 | 0 |
| sarcasm | 50 | 0.120 | 28 | 0 |
| slang | 50 | 0.860 | 0 | 0 |

Charts: `Reports/confusion_app-v2.svg`, `Reports/f1_app-v2.svg`, `Reports/distribution_app-v2.svg`

## engine-default

Engine: `engine-default` ・ records: 1000

### Confusion matrix (gold → predicted)

| gold \ predicted | positive | negative | neutral | ambiguous |
| --- | ---: | ---: | ---: | ---: |
| **positive** | 162 | 27 | 57 | 4 |
| **negative** | 68 | 113 | 58 | 11 |
| **neutral** | 0 | 0 | 250 | 0 |
| **ambiguous** | 89 | 13 | 120 | 28 |

### Per-class

| label | precision | recall | F1 | support |
| --- | ---: | ---: | ---: | ---: |
| positive | 0.508 | 0.648 | 0.569 | 250 |
| negative | 0.739 | 0.452 | 0.561 | 250 |
| neutral | 0.515 | 1.000 | 0.680 | 250 |
| ambiguous | 0.651 | 0.112 | 0.191 | 250 |

### Error counts

- **positive_miss**: 27 — positive → negative (喜びの取りこぼし)
- **negative_as_positive**: 68 — negative → positive (ネガティブをポジティブと誤判定)
- **negative_miss**: 58 — negative → neutral (不満の取りこぼし)
- **false_alarm**: 0 — neutral → negative (中立をネガティブと誤判定)

### By label source

| source | n | accuracy | macro F1 |
| --- | ---: | ---: | ---: |
| construction | 1000 | 0.553 | 0.500 |

### By category

| category | n | accuracy | neg→pos | pos→neg |
| --- | ---: | ---: | ---: | ---: |
| complex_emotion | 125 | 0.224 | 0 | 0 |
| context_dependent | 125 | 0.000 | 0 | 0 |
| contrast | 50 | 0.280 | 11 | 3 |
| daily_conversation | 120 | 0.817 | 3 | 0 |
| negation | 60 | 0.000 | 24 | 24 |
| negative_expression | 90 | 0.678 | 2 | 0 |
| neutral | 190 | 1.000 | 0 | 0 |
| positive_expression | 140 | 0.807 | 0 | 0 |
| sarcasm | 50 | 0.120 | 28 | 0 |
| slang | 50 | 0.860 | 0 | 0 |

Charts: `Reports/confusion_engine-default.svg`, `Reports/f1_engine-default.svg`, `Reports/distribution_engine-default.svg`

## engine-no-contrast

Engine: `engine-no-contrast` ・ records: 1000

### Confusion matrix (gold → predicted)

| gold \ predicted | positive | negative | neutral | ambiguous |
| --- | ---: | ---: | ---: | ---: |
| **positive** | 162 | 25 | 57 | 6 |
| **negative** | 68 | 112 | 58 | 12 |
| **neutral** | 0 | 0 | 250 | 0 |
| **ambiguous** | 86 | 8 | 120 | 36 |

### Per-class

| label | precision | recall | F1 | support |
| --- | ---: | ---: | ---: | ---: |
| positive | 0.513 | 0.648 | 0.572 | 250 |
| negative | 0.772 | 0.448 | 0.567 | 250 |
| neutral | 0.515 | 1.000 | 0.680 | 250 |
| ambiguous | 0.667 | 0.144 | 0.237 | 250 |

### Error counts

- **positive_miss**: 25 — positive → negative (喜びの取りこぼし)
- **negative_as_positive**: 68 — negative → positive (ネガティブをポジティブと誤判定)
- **negative_miss**: 58 — negative → neutral (不満の取りこぼし)
- **false_alarm**: 0 — neutral → negative (中立をネガティブと誤判定)

### By label source

| source | n | accuracy | macro F1 |
| --- | ---: | ---: | ---: |
| construction | 1000 | 0.560 | 0.514 |

### By category

| category | n | accuracy | neg→pos | pos→neg |
| --- | ---: | ---: | ---: | ---: |
| complex_emotion | 125 | 0.288 | 0 | 0 |
| context_dependent | 125 | 0.000 | 0 | 0 |
| contrast | 50 | 0.280 | 11 | 1 |
| daily_conversation | 120 | 0.817 | 3 | 0 |
| negation | 60 | 0.000 | 24 | 24 |
| negative_expression | 90 | 0.678 | 1 | 0 |
| neutral | 190 | 1.000 | 0 | 0 |
| positive_expression | 140 | 0.807 | 0 | 0 |
| sarcasm | 50 | 0.100 | 29 | 0 |
| slang | 50 | 0.860 | 0 | 0 |

Charts: `Reports/confusion_engine-no-contrast.svg`, `Reports/f1_engine-no-contrast.svg`, `Reports/distribution_engine-no-contrast.svg`

## engine-no-sarcasm

Engine: `engine-no-sarcasm` ・ records: 1000

### Confusion matrix (gold → predicted)

| gold \ predicted | positive | negative | neutral | ambiguous |
| --- | ---: | ---: | ---: | ---: |
| **positive** | 164 | 25 | 57 | 4 |
| **negative** | 73 | 108 | 58 | 11 |
| **neutral** | 0 | 0 | 250 | 0 |
| **ambiguous** | 89 | 13 | 120 | 28 |

### Per-class

| label | precision | recall | F1 | support |
| --- | ---: | ---: | ---: | ---: |
| positive | 0.503 | 0.656 | 0.569 | 250 |
| negative | 0.740 | 0.432 | 0.545 | 250 |
| neutral | 0.515 | 1.000 | 0.680 | 250 |
| ambiguous | 0.651 | 0.112 | 0.191 | 250 |

### Error counts

- **positive_miss**: 25 — positive → negative (喜びの取りこぼし)
- **negative_as_positive**: 73 — negative → positive (ネガティブをポジティブと誤判定)
- **negative_miss**: 58 — negative → neutral (不満の取りこぼし)
- **false_alarm**: 0 — neutral → negative (中立をネガティブと誤判定)

### By label source

| source | n | accuracy | macro F1 |
| --- | ---: | ---: | ---: |
| construction | 1000 | 0.550 | 0.497 |

### By category

| category | n | accuracy | neg→pos | pos→neg |
| --- | ---: | ---: | ---: | ---: |
| complex_emotion | 125 | 0.224 | 0 | 0 |
| context_dependent | 125 | 0.000 | 0 | 0 |
| contrast | 50 | 0.320 | 11 | 1 |
| daily_conversation | 120 | 0.817 | 3 | 0 |
| negation | 60 | 0.000 | 24 | 24 |
| negative_expression | 90 | 0.678 | 2 | 0 |
| neutral | 190 | 1.000 | 0 | 0 |
| positive_expression | 140 | 0.807 | 0 | 0 |
| sarcasm | 50 | 0.020 | 33 | 0 |
| slang | 50 | 0.860 | 0 | 0 |

Charts: `Reports/confusion_engine-no-sarcasm.svg`, `Reports/f1_engine-no-sarcasm.svg`, `Reports/distribution_engine-no-sarcasm.svg`

## legacy

Engine: `legacy` ・ records: 1000

### Confusion matrix (gold → predicted)

| gold \ predicted | positive | negative | neutral | ambiguous |
| --- | ---: | ---: | ---: | ---: |
| **positive** | 89 | 0 | 161 | 0 |
| **negative** | 27 | 0 | 223 | 0 |
| **neutral** | 0 | 0 | 250 | 0 |
| **ambiguous** | 85 | 0 | 165 | 0 |

### Per-class

| label | precision | recall | F1 | support |
| --- | ---: | ---: | ---: | ---: |
| positive | 0.443 | 0.356 | 0.395 | 250 |
| negative | 0.000 | 0.000 | 0.000 | 250 |
| neutral | 0.313 | 1.000 | 0.477 | 250 |
| ambiguous | 0.000 | 0.000 | 0.000 | 250 |

### Error counts

- **positive_miss**: 0 — positive → negative (喜びの取りこぼし)
- **negative_as_positive**: 27 — negative → positive (ネガティブをポジティブと誤判定)
- **negative_miss**: 223 — negative → neutral (不満の取りこぼし)
- **false_alarm**: 0 — neutral → negative (中立をネガティブと誤判定)

### By label source

| source | n | accuracy | macro F1 |
| --- | ---: | ---: | ---: |
| construction | 1000 | 0.339 | 0.218 |

### By category

| category | n | accuracy | neg→pos | pos→neg |
| --- | ---: | ---: | ---: | ---: |
| complex_emotion | 125 | 0.000 | 0 | 0 |
| context_dependent | 125 | 0.000 | 0 | 0 |
| contrast | 50 | 0.200 | 3 | 0 |
| daily_conversation | 120 | 0.650 | 0 | 0 |
| negation | 60 | 0.000 | 5 | 0 |
| negative_expression | 90 | 0.000 | 0 | 0 |
| neutral | 190 | 1.000 | 0 | 0 |
| positive_expression | 140 | 0.421 | 0 | 0 |
| sarcasm | 50 | 0.000 | 19 | 0 |
| slang | 50 | 0.040 | 0 | 0 |

Charts: `Reports/confusion_legacy.svg`, `Reports/f1_legacy.svg`, `Reports/distribution_legacy.svg`

## simple-dictionary

Engine: `simple-dictionary` ・ records: 1000

### Confusion matrix (gold → predicted)

| gold \ predicted | positive | negative | neutral | ambiguous |
| --- | ---: | ---: | ---: | ---: |
| **positive** | 167 | 0 | 83 | 0 |
| **negative** | 85 | 0 | 165 | 0 |
| **neutral** | 0 | 0 | 250 | 0 |
| **ambiguous** | 122 | 0 | 128 | 0 |

### Per-class

| label | precision | recall | F1 | support |
| --- | ---: | ---: | ---: | ---: |
| positive | 0.447 | 0.668 | 0.535 | 250 |
| negative | 0.000 | 0.000 | 0.000 | 250 |
| neutral | 0.399 | 1.000 | 0.571 | 250 |
| ambiguous | 0.000 | 0.000 | 0.000 | 250 |

### Error counts

- **positive_miss**: 0 — positive → negative (喜びの取りこぼし)
- **negative_as_positive**: 85 — negative → positive (ネガティブをポジティブと誤判定)
- **negative_miss**: 165 — negative → neutral (不満の取りこぼし)
- **false_alarm**: 0 — neutral → negative (中立をネガティブと誤判定)

### By label source

| source | n | accuracy | macro F1 |
| --- | ---: | ---: | ---: |
| construction | 1000 | 0.417 | 0.277 |

### By category

| category | n | accuracy | neg→pos | pos→neg |
| --- | ---: | ---: | ---: | ---: |
| complex_emotion | 125 | 0.000 | 0 | 0 |
| context_dependent | 125 | 0.000 | 0 | 0 |
| contrast | 50 | 0.180 | 11 | 0 |
| daily_conversation | 120 | 0.642 | 5 | 0 |
| negation | 60 | 0.067 | 24 | 0 |
| negative_expression | 90 | 0.000 | 7 | 0 |
| neutral | 190 | 1.000 | 0 | 0 |
| positive_expression | 140 | 0.807 | 0 | 0 |
| sarcasm | 50 | 0.000 | 37 | 0 |
| slang | 50 | 0.480 | 1 | 0 |

Charts: `Reports/confusion_simple-dictionary.svg`, `Reports/f1_simple-dictionary.svg`, `Reports/distribution_simple-dictionary.svg`

## v2

Engine: `v2` ・ records: 1000

### Confusion matrix (gold → predicted)

| gold \ predicted | positive | negative | neutral | ambiguous |
| --- | ---: | ---: | ---: | ---: |
| **positive** | 162 | 27 | 57 | 4 |
| **negative** | 68 | 113 | 58 | 11 |
| **neutral** | 0 | 0 | 250 | 0 |
| **ambiguous** | 89 | 13 | 120 | 28 |

### Per-class

| label | precision | recall | F1 | support |
| --- | ---: | ---: | ---: | ---: |
| positive | 0.508 | 0.648 | 0.569 | 250 |
| negative | 0.739 | 0.452 | 0.561 | 250 |
| neutral | 0.515 | 1.000 | 0.680 | 250 |
| ambiguous | 0.651 | 0.112 | 0.191 | 250 |

### Error counts

- **positive_miss**: 27 — positive → negative (喜びの取りこぼし)
- **negative_as_positive**: 68 — negative → positive (ネガティブをポジティブと誤判定)
- **negative_miss**: 58 — negative → neutral (不満の取りこぼし)
- **false_alarm**: 0 — neutral → negative (中立をネガティブと誤判定)

### By label source

| source | n | accuracy | macro F1 |
| --- | ---: | ---: | ---: |
| construction | 1000 | 0.553 | 0.500 |

### By category

| category | n | accuracy | neg→pos | pos→neg |
| --- | ---: | ---: | ---: | ---: |
| complex_emotion | 125 | 0.224 | 0 | 0 |
| context_dependent | 125 | 0.000 | 0 | 0 |
| contrast | 50 | 0.280 | 11 | 3 |
| daily_conversation | 120 | 0.817 | 3 | 0 |
| negation | 60 | 0.000 | 24 | 24 |
| negative_expression | 90 | 0.678 | 2 | 0 |
| neutral | 190 | 1.000 | 0 | 0 |
| positive_expression | 140 | 0.807 | 0 | 0 |
| sarcasm | 50 | 0.120 | 28 | 0 |
| slang | 50 | 0.860 | 0 | 0 |

Charts: `Reports/confusion_v2.svg`, `Reports/f1_v2.svg`, `Reports/distribution_v2.svg`

## Limitations

- The vendored engine is the shipping app's logic; the lab does not tune it.
- Label quality is bounded by the dataset. Provisional labels are not human truth.
- `ambiguous` is a research convenience class; the app itself does not commit to it.
- A frozen test set is required before drawing conclusions; re-freeze creates a new version.
