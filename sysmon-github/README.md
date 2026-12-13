# System performance and battery monitor

Needs Python 3.9+.

    pip install -r requirements.txt
    python logger.py --interval 5 --duration 3600   # or omit --duration and press Ctrl+C
    python analyze.py system_log.csv

`logger.py` appends CPU, memory, swap, battery and busiest-process readings to a CSV.
`analyze.py` writes `report.txt` (statistics, busy processes, battery drain) and `trends.png`.

## Experiment to try
Log 20-30 minutes unplugged while idle, then again while playing video, using a
different `--out` file for each. Compare the drain rate and average CPU.

## Limits
- Battery life "from full" is a straight-line estimate; real discharge is not linear.
- Desktops and most virtual machines report no battery.

## Tests

    python -m unittest discover -s tests -t .
