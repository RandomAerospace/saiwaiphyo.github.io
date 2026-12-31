"""Read every visitor counter once and write visitors.json (see visitors.js).

Usage: python3 visitors/snapshot.py OUT.json
Only reads counters. Stops with an error, writing nothing, if any read fails,
so a counter outage can't replace good numbers with zeros.
"""
import datetime as dt
import json
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

API = "https://abacus.jasoncameron.dev/get/9v1wp.com/"
DAYS = 14
PAUSE = 0.4  # the limit is 30 requests per 10 s


def read(key):
    for attempt in range(5):
        time.sleep(PAUSE)
        try:
            req = urllib.request.Request(API + key, headers={"User-Agent": "visitor-stats"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return int(json.load(r)["value"])
        except urllib.error.HTTPError as e:
            if e.code == 404:  # never hit
                return 0
            error = e
        except (OSError, ValueError) as e:
            error = e
        time.sleep(11 * (attempt + 1))
    sys.exit(f"could not read {key}: {error}")


js = (pathlib.Path(__file__).parent / "visitors.js").read_text(encoding="utf-8")
codes = re.search(r"^const CODES = '([a-z ]+)'", js, re.M).group(1).split() + ["xx"]
now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
days = [(now - dt.timedelta(days=i)).date().isoformat() for i in range(DAYS)]

read("hits")  # reading also stops the counter from expiring
data = {
    "updated": now.isoformat().replace("+00:00", "Z"),
    "countries": {c: n for c in codes if (n := read(f"cc-{c}"))},
    "days": {d: n for d in reversed(days) if (n := read(f"day-{d}"))},
}
pathlib.Path(sys.argv[1]).write_text(json.dumps(data, indent=1) + "\n")
print(f"{len(data['countries'])} countries, {len(data['days'])} days")
