"""From backend run python -m experiments.benchmark --seeds 20 --rooms 20"""
import argparse
import csv
from dataclasses import asdict, fields
from math import ceil
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from app.algorithms.analytics import DungeonMetrics, analyze_dungeon
from app.generators.pipeline import GenerationFailed, generate_dungeon

PROBABILITIES = (0.0, 0.25, 0.5, 1.0)


def run_trial(rooms, seed, p):
    """Time the full pipeline including retries and validation, excluding analytics."""
    start = perf_counter()
    try:
        result = generate_dungeon(rooms, seed=seed, hallway_probability=p)
    except GenerationFailed as exc:
        elapsed = perf_counter() - start
        attempts = exc.attempts
        result = None
    else:
        elapsed = perf_counter() - start
        attempts = result.attempts

    row = dict(
        requested_seed=seed, probability=p, success=result is not None,
        effective_seed=result.seed if result is not None else None,
        generation_ms=elapsed * 1000, attempts=len(attempts),
        budget_hits=sum(a.budget_exhausted for a in attempts),
        nodes=sum(a.nodes_visited for a in attempts),
        backtracks=sum(a.backtracks for a in attempts),
    )
    row.update({field.name: None for field in fields(DungeonMetrics)})
    row["rooms"] = rooms
    if result is not None:
        row.update(asdict(analyze_dungeon(result)))
    return row


def summarize(rows):
    """Times include failed generations. Graph means use successful trials only."""
    times = sorted(r["generation_ms"] for r in rows)
    good = [r for r in rows if r["success"]]
    def avg(key):
        return f"{mean(r[key] for r in good):.2f}" if good else "-"
    return (
        f"{len(good)}/{len(rows)}  {median(times):8.2f}  "
        f"{times[ceil(0.95 * len(times)) - 1]:8.2f}  "
        + "  ".join(f"{avg(k):>6}" for k in (
            "cycles", "tree_steps", "solved_steps", "final_steps", "optional_steps_saved"
        ))
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rooms", type=int, default=20)
    parser.add_argument("--seeds", type=int, default=20)
    parser.add_argument("--csv", type=Path, help="New CSV path for per-trial metrics")
    args = parser.parse_args()
    if args.seeds < 1 or args.rooms < 2:
        parser.error("Need at least 1 seed and 2 rooms")
    if args.csv and args.csv.exists():
        parser.error("CSV already exists. Choose a new filename.")

    rows = []
    for seed in range(args.seeds):
        # Rotate the order so a single probability doesn't always run first.
        offset = seed % len(PROBABILITIES)
        for p in PROBABILITIES[offset:] + PROBABILITIES[:offset]:
            rows.append(run_trial(args.rooms, seed, p))

    print("p     success  med_ms    p95_ms  cycles    tree  solved   final   saved")
    for p in PROBABILITIES:
        print(f"{p:.2f}  {summarize([r for r in rows if r['probability'] == p])}")
    if args.csv:
        with args.csv.open("x", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
