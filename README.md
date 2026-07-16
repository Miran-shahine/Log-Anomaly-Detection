# NLP-Based Log Parsing & Anomaly Detection

Parses raw system logs into normalized templates (masking variable
content like IPs, IDs, and numbers), then compares two anomaly
detection approaches against labeled ground truth: a simple
frequency-based method and an Isolation Forest over sliding-window
template distributions.

## Why this project

Large-scale computing infrastructure (data centers, HPC clusters,
distributed scientific computing platforms) generates huge volumes of
semi-structured log text. Manually reviewing it doesn't scale, which
is why log parsing and ML-based anomaly detection is an active
research area — turning free-text logs into structured templates,
then applying statistical or sequence models to catch failures early.
This project builds a small, transparent version of that pipeline,
with honest evaluation against known ground truth rather than just a
demo that "looks like it works."

## Structure

```
log-anomaly-detection/
├── data/
│   ├── system.log             # 3000 synthetic log lines
│   └── labels.csv              # ground-truth anomaly labels per line
├── src/
│   ├── generate_logs.py        # synthetic log stream with injected anomalies
│   ├── log_parsing.py          # masks variables, extracts templates
│   └── anomaly_detection.py    # frequency-based + Isolation Forest detection
├── results/
│   ├── templates.md
│   └── anomaly_detection_results.md
└── run_pipeline.py             # runs the full pipeline end to end
```

## 1. Log Parsing

Raw log lines are reduced to templates by masking variable tokens
(IP addresses, numeric values, job/node/key identifiers) with
placeholders, then grouping lines that reduce to the same masked
string. This is a simplified version of the approach used by log
parsers like Drain — exact-match grouping after masking rather than
Drain's tree-based clustering, chosen for transparency over
state-of-the-art parsing accuracy.

**Result:** 3000 raw log lines reduce to **33 unique templates**
(see [`results/templates.md`](results/templates.md) for the full
frequency table).

## 2. Anomaly Detection

Two approaches, evaluated against the actual injected anomaly labels
(353 of 3000 lines, 11.8%):

| Method | Precision | Recall | F1 |
|---|---|---|---|
| Frequency-based (rare templates) | 0.389 | 1.000 | 0.56 |
| Windowed Isolation Forest | 0.250 | 0.326 | 0.28 |

**Honest reading of this result — the trade-off is the point:**

- **Frequency-based detection catches every true anomaly (recall =
  1.0)** but at the cost of precision: many rare-but-legitimate
  templates (e.g. a specific user logging in, which happens to be
  less frequent than the most common actions) get flagged too. This
  is the classic problem with pure rarity-based detection — "rare"
  and "anomalous" are not the same thing.
- **Windowed Isolation Forest is more conservative** and misses more
  true anomalies, particularly isolated single-line anomalies that
  don't shift a 20-line window's overall template distribution enough
  to look statistically unusual.
- Neither method is "better" in isolation — which one you'd deploy
  depends on whether false positives (alert fatigue) or false
  negatives (missed incidents) are more costly in the specific
  operational context. In practice, these are often combined, or used
  as candidate generators feeding a downstream triage step rather than
  as final classifiers.

## Reproducing

```bash
pip install -r requirements.txt
python run_pipeline.py
```

## What would come next

- **Sequence-aware detection**: model log sequences with an n-gram or
  small RNN/transformer language model over template IDs, flagging
  low-probability *transitions* rather than just rare templates —
  this would likely catch anomalies the frequency method misses while
  keeping precision higher than the window-based method.
- **Real log data**: this project uses synthetic data (see
  `generate_logs.py` docstring for why — no dataset-host access in
  this environment); public log datasets like HDFS or BGL (used in
  most log-parsing research, including Drain's original evaluation)
  would be the natural next step for a less controlled, more realistic
  benchmark.
- **Threshold tuning**: the frequency-based method's precision/recall
  trade-off is entirely governed by the rarity threshold — sweeping it
  and plotting a precision-recall curve would make the trade-off
  concrete rather than a single operating point.
