"""Build a workshop-inspired diagram/chart preview from audited aggregates only."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SOURCE = ROOT / "outputs/refutation_20261117_2e764cb/duration_rival_rerun.json"
INK = "#17364B"
TEAL = "#008C98"
GREY = "#8A939B"
MUTED = "#526571"
PALE = "#EDF6F6"
LINE = "#DAE2E5"


def bank(ax, x, label, contribution):
    """A generic schematic bank, not an observed institution or payment."""
    y, w = 0.46, 0.19
    ax.add_patch(Polygon([(x - w / 2, y + .14), (x, y + .24),
                          (x + w / 2, y + .14)], closed=True,
                         facecolor=TEAL, edgecolor="none"))
    for shift in [-.058, 0, .058]:
        ax.add_patch(Rectangle((x + shift - .014, y - .04), .028, .16,
                               facecolor=TEAL, edgecolor="none"))
    ax.add_patch(Rectangle((x - w / 2, y - .065), w, .024,
                           facecolor=TEAL, edgecolor="none"))
    ax.text(x, .83, label, ha="center", va="center", fontsize=14, color=INK)
    ax.text(x, .29, contribution, ha="center", va="center", fontsize=13,
            color=INK)


def build():
    evidence = json.loads(SOURCE.read_text())
    cohort = next(r for r in evidence["groups"]
                  if r["July payments"] == "Two or more slow banks")
    total = cohort["payments"]
    scores = [cohort["explained by the sum (%)"],
              cohort["explained by the largest alone (%)"]]
    assert total == 213253 and all(0 <= v <= 100 for v in scores)
    assert round(scores[0], 2) == 98.45 and round(scores[1], 2) == 44.92

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12,
                         "svg.fonttype": "none", "axes.unicode_minus": False})
    fig = plt.figure(figsize=(14.4, 8.1), facecolor="white")
    fig.text(.055, .94, "DURATION  /  VISUAL DIRECTION PREVIEW", fontsize=12,
             weight="bold", color=TEAL)
    fig.text(.055, .865, "Delays accumulate when a route has several slow banks",
             fontsize=26, weight="bold", color=INK)
    fig.text(.055, .811,
             f"Same July comparison: {total:,} eligible unlabelled payments with at least two slow banks",
             fontsize=14, color=MUTED)

    fig.text(.055, .729, "The proposed mechanism", fontsize=16, weight="bold", color=INK)
    fig.text(.055, .691, "Recorded route, shown schematically", fontsize=12, color=MUTED)
    mechanism = fig.add_axes([.055, .348, .425, .335])
    mechanism.set(xlim=(0, 1), ylim=(0, 1)); mechanism.axis("off")
    for x, name, label in [(.15, "Bank A", "fitted time A"),
                            (.50, "Bank B", "fitted time B"),
                            (.85, "Bank C", "fitted time C")]:
        bank(mechanism, x, name, label)
    for a, b in [(.26, .39), (.61, .74)]:
        mechanism.add_patch(FancyArrowPatch((a, .52), (b, .52),
                             arrowstyle="-|>", mutation_scale=18,
                             linewidth=1.8, color=MUTED))
    mechanism.text(.5, .055, "Expected time = A + B + C + fitted correction",
                    ha="center", va="center", fontsize=12, color=INK)

    fig.text(.555, .729, "Which explanation holds up?", fontsize=16,
             weight="bold", color=INK)
    fig.text(.555, .691, "Explained variation in duration (R²)", fontsize=12, color=MUTED)
    chart = fig.add_axes([.555, .395, .38, .225])
    chart.set_xlim(0, 100); chart.set_ylim(-.65, 1.65)
    chart.barh([1, 0], scores, height=.40, color=[TEAL, GREY], zorder=3)
    for y, value, label in zip([1, 0], scores,
                               ["Add the bank contributions", "Use the largest contribution alone"]):
        chart.text(0, y + .31, label, va="center", fontsize=12, color=INK)
        chart.text(value - 1.7, y, f"{value:.2f}%", ha="right", va="center",
                   fontsize=14, weight="bold", color="white", zorder=4)
    chart.set_xticks([0, 25, 50, 75, 100], labels=["0", "25", "50", "75", "100%"])
    chart.tick_params(axis="x", colors=MUTED, labelsize=11, length=0, pad=8)
    chart.set_yticks([])
    chart.xaxis.grid(True, color=LINE, linewidth=.7, zorder=0)
    for s in chart.spines.values(): s.set_visible(False)

    fig.text(.555, .34, "Method", fontsize=12, weight="bold", color=INK)
    fig.text(.555, .308, "Fit contributions before July; compare sum and largest\n"
             "contribution on the same eligible July payments.",
             fontsize=12, color=MUTED, linespacing=1.45, va="top")

    panel = Rectangle((.055, .13), .88, .109, transform=fig.transFigure,
                       facecolor=PALE, edgecolor="none", zorder=-1)
    fig.patches.append(panel)
    fig.text(.072, .205, "Business reading", fontsize=12, weight="bold", color=TEAL)
    fig.text(.072, .162,
             "In the fitted model, delays accumulate. One bottleneck alone misses routes with several slow banks.",
             fontsize=13, color=INK)
    fig.text(.055, .085,
             "Limit: inferred contributions, not measured bank service times. July was explored. Diagram is not an observed payment.",
             fontsize=11, color=MUTED)
    fig.text(.055, .047,
             "Evidence: executed duration-rival comparison, 17 Nov 2026  |  Source: duration_rival_rerun.json",
             fontsize=11, color=MUTED)

    fig.savefig(OUT / "duration_visual_direction.png", dpi=170, facecolor="white")
    fig.savefig(OUT / "duration_visual_direction.svg", facecolor="white")
    plt.close(fig)
    manifest = {
        "source": str(SOURCE.relative_to(ROOT)),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "cohort": cohort,
        "created": "2026-11-18",
        "purpose": "Visual direction preview; production dashboard/deck not changed",
        "diagram": "Schematic anonymous route, not an observed transaction",
        "values": "Existing executed audit; no new transaction calculations",
    }
    (OUT / "evidence.json").write_text(json.dumps(manifest, indent=2) + "\n")
    (OUT / "alt_text.txt").write_text(
        f"Duration visual direction preview. A schematic route adds fitted bank "
        f"contributions. For {total:,} eligible July payments with at least two "
        f"slow banks, the sum explains {scores[0]:.2f}% of duration variation "
        f"versus {scores[1]:.2f}% for the largest contribution alone. "
        "Contributions are inferred, not measured service times; July was explored.\n")
    print(OUT / "duration_visual_direction.png")


if __name__ == "__main__":
    build()
