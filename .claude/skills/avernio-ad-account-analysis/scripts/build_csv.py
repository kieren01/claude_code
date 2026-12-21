#!/usr/bin/env python3
"""Turn three Meta ad pulls (28d, 14d, 7d) into the dashboard's ads.csv.

Usage:
  build_csv.py dates [END_DATE]        # print the three windows as JSON (END defaults to yesterday, Asia/Singapore)
  build_csv.py csv INPUT.json OUT.csv  # build the CSV

INPUT.json:
{
  "end": "2026-12-17",
  "windows": {
    "28d": [{"id": "1202...", "name": "V146_1-3 Adv3 - Copy", "spend": 49118.13, "value": 81754.18, "purchases": 1290}, ...],
    "14d": [...],
    "7d":  [...]
  }
}
"purchases" is the purchase count (omni_purchase); CPA = spend / purchases.
Each list must be the top ads by amount spent, highest first (the order is the rank).
"""
import csv, json, sys, datetime as dt
from collections import Counter

WINDOWS = [("28d", 28), ("14d", 14), ("7d", 7)]


def windows(end):
    e = dt.date.fromisoformat(end)
    return {w: {"since": (e - dt.timedelta(days=n - 1)).isoformat(), "until": e.isoformat()} for w, n in WINDOWS}


def short_names(names):
    base = {n: n.split("_")[0].strip() for n in names}
    clash = Counter(base.values())
    out = {}
    for n in names:
        if clash[base[n]] == 1:
            out[n] = base[n]
        else:
            s = n.replace(" - Copy", "").strip()
            out[n] = s if len(s) <= 16 else s[:15] + "\u2026"
    # still colliding after that: fall back to the full name
    c2 = Counter(out.values())
    return {n: (n if c2[s] > 1 else s) for n, s in out.items()}


def build(inp, outp):
    data = json.load(open(inp))
    rng = windows(data["end"])
    names = sorted({a["name"] for w, _ in WINDOWS for a in data["windows"][w]})
    short = short_names(names)
    rows = []
    for w, _ in WINDOWS:
        seen = set()
        for i, a in enumerate(data["windows"][w], 1):
            if a["id"] in seen:
                sys.exit(f"duplicate ad id {a['id']} in {w}")
            seen.add(a["id"])
            rows.append({
                "ad_id": a["id"], "ad": a["name"], "short": short[a["name"]], "window": w, "rank": i,
                "spend": round(float(a["spend"]), 2), "value": round(float(a.get("value") or 0), 2),
                "purchases": int(a.get("purchases") or 0),
                "start": rng[w]["since"], "end": rng[w]["until"],
            })
    with open(outp, "w", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        wr.writeheader()
        wr.writerows(rows)
    print(f"wrote {len(rows)} rows to {outp}")


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "dates":
        if len(sys.argv) > 2:
            end = sys.argv[2]
        else:
            sgt = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
            end = (sgt.date() - dt.timedelta(days=1)).isoformat()
        print(json.dumps({"end": end, **windows(end)}, indent=1))
    elif len(sys.argv) == 4 and sys.argv[1] == "csv":
        build(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
