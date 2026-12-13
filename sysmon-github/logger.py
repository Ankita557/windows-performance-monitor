"""Log CPU, memory and battery readings to a CSV file."""
import argparse, csv, os, time
from datetime import datetime
import psutil

FIELDS = ["timestamp", "cpu_percent", "mem_percent", "mem_used_gb", "swap_percent",
          "battery_percent", "plugged_in", "top_process", "top_process_cpu"]

def top_process():
    """Return (name, share of total CPU) for the busiest process."""
    best_name, best_cpu = "", 0.0
    for p in psutil.process_iter(["name"]):
        try:
            if p.pid == 0:          # Windows "System Idle Process"
                continue
            cpu = p.cpu_percent(None) / psutil.cpu_count()
            if cpu > best_cpu:
                best_name, best_cpu = p.info["name"], cpu
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return best_name, round(best_cpu, 1)

def sample():
    mem = psutil.virtual_memory()
    bat = psutil.sensors_battery() if hasattr(psutil, "sensors_battery") else None
    name, cpu = top_process()
    return {
        "timestamp": datetime.now().isoformat(timespec="milliseconds"),
        "cpu_percent": psutil.cpu_percent(None),
        "mem_percent": mem.percent,
        "mem_used_gb": round((mem.total - mem.available) / 1024**3, 2),
        "swap_percent": psutil.swap_memory().percent,
        "battery_percent": round(bat.percent, 1) if bat else "",
        "plugged_in": "" if not bat or bat.power_plugged is None else int(bat.power_plugged),
        "top_process": name,
        "top_process_cpu": cpu,
    }

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--interval", type=float, default=5, help="seconds between samples")
    ap.add_argument("--duration", type=float, default=0, help="seconds to run (0 = until Ctrl+C)")
    ap.add_argument("--out", default="system_log.csv")
    args = ap.parse_args()
    if args.interval <= 0:
        ap.error("--interval must be positive")

    new_file = not os.path.exists(args.out) or os.path.getsize(args.out) == 0
    psutil.cpu_percent(None)        # first call only sets the baseline
    top_process()
    start, count = time.monotonic(), 0
    with open(args.out, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        print(f"Logging to {args.out}. Press Ctrl+C to stop.")
        try:
            while not args.duration or time.monotonic() - start < args.duration:
                time.sleep(args.interval)
                row = sample()
                writer.writerow(row)
                f.flush()           # keep data even if the machine dies
                count += 1
                print(f"CPU {row['cpu_percent']:5.1f}%  MEM {row['mem_percent']:5.1f}%  "
                      f"BAT {row['battery_percent'] if row['battery_percent'] != '' else 'n/a'}")
        except KeyboardInterrupt:
            pass
    print(f"Saved {count} samples.")

if __name__ == "__main__":
    main()
