"""Save report charts as PNGs, including on servers without a display."""

from matplotlib import use

use("Agg")

from matplotlib import pyplot as plt


def draw_site_chart(sites, output_path, *, demo=False):
    measured = [site for site in sites if site["avg_ms"] is not None]
    labels = [site["url"].split("://", 1)[-1] for site in measured]
    fig, ax = plt.subplots(figsize=(9, max(4, len(labels) * 0.35)))
    ax.barh(labels, [site["avg_ms"] for site in measured], color="#2563a6")
    ax.invert_yaxis()
    if not measured:
        ax.text(0.5, 0.5, "No completed HTTP requests", ha="center", transform=ax.transAxes)
    ax.set_xlabel("Average response (ms)")
    title = "Average response by website"
    ax.set_title(f"{title} (SAMPLE DATA)" if demo else title)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)


def draw_hour_chart(hours, output_path, *, demo=False):
    averages = {int(row["hour"]): row["avg_ms"] for row in hours if row["avg_ms"] is not None}
    day_hours = range(24)
    fig, ax = plt.subplots(figsize=(9, 4))
    ax.plot(day_hours, [averages.get(hour, float("nan")) for hour in day_hours],
            marker="o", color="#2563a6")
    if not averages:
        ax.text(0.5, 0.5, "No completed HTTP requests", ha="center", transform=ax.transAxes)
    ax.set_xticks(day_hours)
    ax.set_xlabel("Hour (UTC)")
    ax.set_ylabel("Average response (ms)")
    title = "Average response by hour"
    ax.set_title(f"{title} (SAMPLE DATA)" if demo else title)
    fig.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
