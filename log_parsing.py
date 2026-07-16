"""
Log parsing: extracts a normalized "template" from each raw log line
by masking variable parts (IPs, numbers, hex codes, identifiers) and
grouping lines that reduce to the same template.

This is a simplified version of the approach used by log-parsing tools
like Drain: real log parsers use more sophisticated tree-based
clustering, but masking + exact-match grouping captures the core idea
and is transparent and easy to reason about, which matters more here
than matching state-of-the-art parsing accuracy.
"""

import re
import csv
from collections import Counter, defaultdict

# Order matters: more specific patterns first
MASK_PATTERNS = [
    (re.compile(r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"), "<IP>"),
    (re.compile(r"\bnode-\d+\b"), "node-<NUM>"),
    (re.compile(r"\bjob-\d+\b"), "job-<NUM>"),
    (re.compile(r"\bkey_\d+\b"), "key_<NUM>"),
    (re.compile(r"\b\d+\s*(ms|s|%)\b"), "<NUM> \\1"),
    (re.compile(r"\b\d+\b"), "<NUM>"),
]


def mask_line(line: str) -> str:
    """Replaces variable tokens (IPs, numbers, IDs) with placeholders,
    turning a raw log line into a reusable template string."""
    masked = line
    for pattern, replacement in MASK_PATTERNS:
        masked = pattern.sub(replacement, masked)
    return masked


def extract_templates(lines: list):
    """Returns (template_ids, template_lookup) where template_ids[i]
    is the template index assigned to lines[i], and template_lookup
    maps template index -> template string."""
    template_to_id = {}
    template_ids = []

    for line in lines:
        masked = mask_line(line)
        if masked not in template_to_id:
            template_to_id[masked] = len(template_to_id)
        template_ids.append(template_to_id[masked])

    id_to_template = {v: k for k, v in template_to_id.items()}
    return template_ids, id_to_template


def read_log_lines(path="data/system.log"):
    with open(path, encoding="utf-8") as f:
        return [line.rstrip("\n") for line in f]


if __name__ == "__main__":
    lines = read_log_lines()
    template_ids, id_to_template = extract_templates(lines)

    print(f"{len(lines)} log lines reduced to {len(id_to_template)} unique templates.\n")

    counts = Counter(template_ids)
    print("Templates by frequency:")
    for tid, count in counts.most_common():
        print(f"  [{count:4d}x] {id_to_template[tid]}")

    with open("results/templates.md", "w") as f:
        f.write("# Extracted Log Templates\n\n")
        f.write(f"{len(lines)} log lines reduced to {len(id_to_template)} unique templates.\n\n")
        f.write("| Template | Count |\n|---|---|\n")
        for tid, count in counts.most_common():
            f.write(f"| `{id_to_template[tid]}` | {count} |\n")
