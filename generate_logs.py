"""
Generates a synthetic system log stream with labeled anomalies.

Simulates a service emitting normal operational logs (connections,
logins, job completions, cache activity) with occasional injected
anomalies (errors, timeouts, failures, resource warnings), including
short anomaly "bursts" -- consecutive anomalous lines -- which is a
realistic pattern for real incidents (a failure cascades).

Ground-truth labels are saved alongside the raw log text, enabling
honest evaluation of parsing/detection methods against known anomalies.

Used instead of a public log dataset (e.g. HDFS, BGL) because this
environment's network access is restricted to package registries and
can't reach dataset hosts.
"""

import random
import csv

random.seed(42)

users = ["alice", "bob", "carol", "dave", "erin", "frank"]
job_ids = [f"job-{i:04d}" for i in range(1, 200)]
cache_keys = [f"key_{i:03d}" for i in range(1, 100)]

NORMAL_TEMPLATES = [
    lambda: f"INFO Connection established from 10.0.{random.randint(0,255)}.{random.randint(1,254)}",
    lambda: f"INFO User {random.choice(users)} logged in successfully",
    lambda: f"INFO Request processed in {random.randint(5, 300)} ms",
    lambda: f"INFO Cache miss for key {random.choice(cache_keys)}",
    lambda: f"INFO Cache hit for key {random.choice(cache_keys)}",
    lambda: f"INFO Job {random.choice(job_ids)} completed successfully in {random.randint(1,60)}s",
    lambda: f"INFO Scheduled task heartbeat OK",
    lambda: f"INFO User {random.choice(users)} logged out",
    lambda: f"DEBUG Health check passed for node-{random.randint(1,8)}",
    lambda: f"INFO Disk usage at {random.randint(20, 60)}%",
]

ANOMALY_TEMPLATES = [
    lambda: f"ERROR Connection timeout after {random.randint(3000, 9000)} ms",
    lambda: f"CRITICAL Disk usage at {random.randint(90, 99)}%",
    lambda: f"ERROR Job {random.choice(job_ids)} failed with exit code {random.choice([1,2,127,139])}",
    lambda: f"WARNING Memory usage high: {random.randint(85, 98)}%",
    lambda: f"ERROR Authentication failed for user {random.choice(users)}",
    lambda: f"CRITICAL Node node-{random.randint(1,8)} unresponsive",
    lambda: f"ERROR Database connection pool exhausted",
    lambda: f"WARNING Request latency spike: {random.randint(3000, 8000)} ms",
]


def generate_log_stream(n_lines: int, anomaly_rate: float = 0.06):
    """Generates (line, is_anomaly) tuples. Anomalies occur individually
    or in short bursts of 2-4 consecutive lines, which is more realistic
    than uniformly scattered single anomalies."""
    lines = []
    i = 0
    while i < n_lines:
        if random.random() < anomaly_rate:
            burst_len = random.choice([1, 1, 2, 3, 4])  # mostly single, sometimes bursts
            for _ in range(burst_len):
                if i >= n_lines:
                    break
                template = random.choice(ANOMALY_TEMPLATES)
                lines.append((template(), True))
                i += 1
        else:
            template = random.choice(NORMAL_TEMPLATES)
            lines.append((template(), False))
            i += 1
    return lines


def write_logs(path_log, path_labels, lines_with_labels):
    with open(path_log, "w", encoding="utf-8") as f_log, \
         open(path_labels, "w", newline="", encoding="utf-8") as f_lab:
        writer = csv.writer(f_lab)
        writer.writerow(["line_number", "is_anomaly"])
        for idx, (line, is_anomaly) in enumerate(lines_with_labels):
            f_log.write(line + "\n")
            writer.writerow([idx, int(is_anomaly)])


if __name__ == "__main__":
    lines_with_labels = generate_log_stream(n_lines=3000, anomaly_rate=0.06)
    write_logs("data/system.log", "data/labels.csv", lines_with_labels)

    n_anomalies = sum(1 for _, a in lines_with_labels if a)
    print(f"Wrote {len(lines_with_labels)} log lines "
          f"({n_anomalies} anomalies, {n_anomalies/len(lines_with_labels)*100:.1f}%) "
          f"to data/system.log")
