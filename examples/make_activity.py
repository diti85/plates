"""Writes examples/activity.json: an invented year of activity for the heatmap example."""
import datetime as dt
import json
import random
from pathlib import Path

rnd = random.Random(26)
end = dt.date(2026, 12, 26)
start = end - dt.timedelta(days=370)
start -= dt.timedelta(days=(start.weekday() + 1) % 7)   # back to a Sunday
days, day = [], start
while day <= end:
    weekend = day.weekday() >= 5
    season = 1.0 + 0.6 * ((day.timetuple().tm_yday % 120) / 120)
    busy = rnd.random() < (0.35 if weekend else 0.86)
    count = int(rnd.gammavariate(2.0, 2.6) * season) if busy else 0
    days.append({"date": day.isoformat(), "count": count})
    day += dt.timedelta(days=1)
Path(__file__).with_name("activity.json").write_text(json.dumps(days, separators=(",", ":")) + "\n")
print(len(days), "days,", sum(d["count"] for d in days), "contributions")
