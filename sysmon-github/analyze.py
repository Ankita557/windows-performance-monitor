"""Summarise a log from logger.py and chart the trends."""
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

def drain_rates(df, gap):
    """Battery %/hour for each continuous unplugged stretch of 10+ minutes."""
    d = df.dropna(subset=["battery_percent", "plugged_in"])
    new_block = (d.plugged_in != d.plugged_in.shift()) | (d.index.to_series().diff() > gap)
    rates = []
    for _, block in d.groupby(new_block.cumsum()):
        hours = (block.index[-1] - block.index[0]).total_seconds() / 3600
        if block.plugged_in.iloc[0] == 0 and hours >= 1 / 6:
            used = block.battery_percent.iloc[0] - block.battery_percent.iloc[-1]
            rates.append((block.index[0], hours, used / hours))
    return rates

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv", nargs="?", default="system_log.csv")
    args = ap.parse_args()
    df = pd.read_csv(args.csv, parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    if len(df) < 2:
        raise SystemExit("Need at least 2 samples.")
    step = df.index.to_series().diff().median()
    gap = max(step * 3, pd.Timedelta("5s"))

    lines = [f"Samples: {len(df)}   From {df.index[0]:%d %b %H:%M:%S} to {df.index[-1]:%d %b %H:%M:%S}", ""]
    for col, label in [("cpu_percent", "CPU"), ("mem_percent", "Memory")]:
        s = df[col]
        lines.append(f"{label}: mean {s.mean():.1f}%, median {s.median():.1f}%, "
                     f"95th percentile {s.quantile(.95):.1f}%, max {s.max():.1f}%, "
                     f"above 80% in {(s > 80).mean():.0%} of samples")
    busy = df.top_process.dropna().value_counts().head(5)
    lines += ["", "Most often the busiest process:"]
    lines += [f"  {name}: {n / len(df):.0%} of samples" for name, n in busy.items()]
    rates = drain_rates(df, gap)
    lines.append("")
    if df.battery_percent.isna().all():
        lines.append("Battery: no battery detected.")
    elif not rates:
        lines.append("Battery: log 10+ minutes unplugged to estimate drain.")
    for when, hours, rate in rates:
        life = f", about {100 / rate:.1f} h from full" if rate > 0 else ""
        lines.append(f"Battery from {when:%d %b %H:%M}: {rate:.1f}%/hour over {hours:.1f} h{life}")
    report = "\n".join(lines)
    print(report)
    with open("report.txt", "w", encoding="utf-8") as f:
        f.write(report + "\n")

    # Break the plotted lines where logging was paused
    breaks = df.index[df.index.to_series().diff() > gap] - step
    plot = df.reindex(df.index.append(breaks)).sort_index()
    window = max(step * 6, pd.Timedelta("5s"))
    fig, axes = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
    panels = [("cpu_percent", "CPU %", "tab:blue"), ("mem_percent", "Memory %", "tab:purple"),
              ("battery_percent", "Battery %", "tab:green")]
    for ax, (col, label, color) in zip(axes, panels):
        ax.set_ylabel(label)
        ax.set_ylim(0, 105)
        ax.grid(alpha=.3)
        if df[col].isna().all():
            ax.text(.5, .5, "No battery data", transform=ax.transAxes, ha="center")
            continue
        ax.plot(plot.index, plot[col], color=color, alpha=.45, label="reading")
        if col != "battery_percent":
            smooth = df[col].rolling(window).mean().reindex(plot.index)
            ax.plot(plot.index, smooth, color=color, lw=2, label="rolling average")
            ax.legend(loc="upper right")
    axes[0].set_title("System performance trends")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig("trends.png", dpi=130)
    print("\nWrote trends.png and report.txt")

if __name__ == "__main__":
    main()
