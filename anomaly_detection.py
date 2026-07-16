"""
Anomaly detection on parsed log templates. Two approaches, evaluated
against the ground-truth labels from generate_logs.py:

  1. Frequency-based: flags any line whose template occurs less often
     than a rarity threshold. Simple, interpretable, no training needed.

  2. Isolation Forest on sliding-window template-count vectors: flags
     windows whose template distribution looks statistically unusual
     compared to the rest of the stream. Catches anomaly bursts even
     when individual anomalous templates aren't rare in aggregate.
"""

import csv

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import precision_recall_fscore_support, classification_report

from log_parsing import read_log_lines, extract_templates


def load_labels(path="data/labels.csv"):
    labels = []
    with open(path, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            labels.append(int(row["is_anomaly"]))
    return labels


def frequency_based_detection(template_ids, rarity_threshold: float = 0.03):
    """Flags lines whose template makes up less than `rarity_threshold`
    fraction of all lines."""
    counts = {}
    for tid in template_ids:
        counts[tid] = counts.get(tid, 0) + 1
    total = len(template_ids)

    predictions = [
        1 if counts[tid] / total < rarity_threshold else 0
        for tid in template_ids
    ]
    return predictions


def windowed_isolation_forest(template_ids, n_templates: int, window_size: int = 20,
                                contamination: float = 0.1):
    """Builds a template-count vector per sliding window, flags outlier
    windows with Isolation Forest, then projects window-level flags back
    to line-level predictions (every line in a flagged window is
    predicted anomalous)."""
    n = len(template_ids)
    windows = []
    window_bounds = []

    for start in range(0, n, window_size):
        end = min(start + window_size, n)
        window_ids = template_ids[start:end]
        vec = np.zeros(n_templates)
        for tid in window_ids:
            vec[tid] += 1
        windows.append(vec)
        window_bounds.append((start, end))

    X = np.array(windows)
    clf = IsolationForest(contamination=contamination, random_state=42)
    window_preds = clf.fit_predict(X)  # -1 = outlier, 1 = inlier

    line_predictions = [0] * n
    for (start, end), pred in zip(window_bounds, window_preds):
        if pred == -1:
            for i in range(start, end):
                line_predictions[i] = 1
    return line_predictions


def evaluate(name, y_true, y_pred, results):
    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", zero_division=0
    )
    results.append({"method": name, "precision": round(precision, 3),
                     "recall": round(recall, 3), "f1": round(f1, 3)})
    print(f"\n=== {name} ===")
    print(classification_report(y_true, y_pred, target_names=["normal", "anomaly"], zero_division=0))


def main():
    lines = read_log_lines()
    template_ids, id_to_template = extract_templates(lines)
    y_true = load_labels()

    results = []

    freq_preds = frequency_based_detection(template_ids, rarity_threshold=0.03)
    evaluate("Frequency-based (rare templates)", y_true, freq_preds, results)

    window_preds = windowed_isolation_forest(
        template_ids, n_templates=len(id_to_template), window_size=20, contamination=0.15
    )
    evaluate("Windowed Isolation Forest", y_true, window_preds, results)

    with open("results/anomaly_detection_results.md", "w") as f:
        f.write("# Anomaly Detection Results\n\n")
        f.write(f"{len(lines)} log lines, {sum(y_true)} true anomalies "
                f"({sum(y_true)/len(y_true)*100:.1f}%).\n\n")
        f.write("| Method | Precision | Recall | F1 |\n|---|---|---|---|\n")
        for r in results:
            f.write(f"| {r['method']} | {r['precision']} | {r['recall']} | {r['f1']} |\n")

    print("\nResults written to results/anomaly_detection_results.md")


if __name__ == "__main__":
    main()
