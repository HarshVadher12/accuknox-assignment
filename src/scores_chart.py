"""Task 2 - Fetch student test scores from an API, compute the average, and plot a bar chart.

Expected API response (assumption, documented in README):
    [{"student_id": 1, "name": "Aarav", "score": 78}, ...]
or {"students": [...]} with the same objects. Scores are on a 0-100 scale.

Usage:
    python src/mock_api.py &                                   # local API with sample data
    python src/scores_chart.py --url http://127.0.0.1:8000/scores
    python src/scores_chart.py --file data/scores.json         # offline
"""
from __future__ import annotations

import argparse
import json
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")  # headless: write a PNG, no display needed
import matplotlib.pyplot as plt  # noqa: E402

from http_client import ApiError, get_json  # noqa: E402


@dataclass(frozen=True)
class Score:
    name: str
    score: float


def parse_scores(payload: Any) -> tuple[list[Score], list[str]]:
    """Return valid scores plus human-readable reasons for any rejected records."""
    records = payload.get("students", []) if isinstance(payload, dict) else payload
    if not isinstance(records, list):
        raise ValueError("Expected a list of score records")

    scores, rejected = [], []
    for i, rec in enumerate(records):
        name = str((rec or {}).get("name") or "").strip() if isinstance(rec, dict) else ""
        try:
            value = float(rec["score"])  # type: ignore[index]
        except (TypeError, KeyError, ValueError):
            rejected.append(f"record {i}: missing or non-numeric score")
            continue
        if not name:
            rejected.append(f"record {i}: missing name")
        elif not 0 <= value <= 100:
            rejected.append(f"record {i} ({name}): score {value} outside 0-100")
        else:
            scores.append(Score(name, value))
    return scores, rejected


def summarize(scores: list[Score]) -> dict[str, float]:
    if not scores:
        raise ValueError("No valid scores to summarise")
    values = [s.score for s in scores]
    return {
        "count": len(values),
        "average": round(statistics.fmean(values), 2),
        "median": statistics.median(values),
        "min": min(values),
        "max": max(values),
        "stdev": round(statistics.pstdev(values), 2),
    }


def plot(scores: list[Score], average: float, out_path: str | Path) -> Path:
    ordered = sorted(scores, key=lambda s: s.score, reverse=True)
    names = [s.name for s in ordered]
    values = [s.score for s in ordered]
    colors = ["#2563eb" if v >= average else "#9ca3af" for v in values]

    fig, ax = plt.subplots(figsize=(10, 5.5), dpi=150)
    bars = ax.bar(names, values, color=colors)
    ax.bar_label(bars, fmt="%.0f", padding=3, fontsize=9)
    ax.axhline(average, color="#dc2626", linestyle="--", linewidth=1.3)
    ax.text(len(names) - 0.5, average + 1.5, f"Class average {average:.1f}", color="#dc2626",
            ha="right", fontsize=10)

    above = sum(v >= average for v in values)
    ax.set_title(f"{above} of {len(values)} students scored at or above the class average of {average:.1f}",
                 loc="left", fontsize=12, fontweight="bold")
    ax.set_ylabel("Test score (out of 100)")
    ax.set_ylim(0, 105)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)
    plt.xticks(rotation=35, ha="right")
    fig.tight_layout()

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    return out


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--url", default="http://127.0.0.1:8000/scores", help="scores API endpoint")
    source.add_argument("--file", help="read the same JSON from a local file instead")
    parser.add_argument("--out", default="output/scores_chart.png")
    args = parser.parse_args(argv)

    try:
        payload = json.loads(Path(args.file).read_text()) if args.file else get_json(args.url)
        scores, rejected = parse_scores(payload)
        stats = summarize(scores)
    except (ApiError, ValueError, OSError) as exc:
        raise SystemExit(f"Error: {exc}")

    print(f"Valid records: {stats['count']}  |  rejected: {len(rejected)}")
    for reason in rejected:
        print(f"  skipped -> {reason}")
    print(f"Average score: {stats['average']}  (median {stats['median']}, min {stats['min']}, "
          f"max {stats['max']}, std dev {stats['stdev']})")
    print(f"Chart saved to {plot(scores, stats['average'], args.out)}")


if __name__ == "__main__":
    main()
