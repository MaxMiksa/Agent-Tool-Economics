"""Offline numerical audit. Python 3.11; standard library only."""

import csv
import json
import math
import random
import statistics as st
from pathlib import Path

root = Path(__file__).resolve().parents[1]


def read(name):
    with (root / "data" / (name + ".csv")).open() as f:
        return list(csv.DictReader(f))


def numeric(name):
    return [dict((k, int(v)) for k, v in r.items()) for r in read(name)]


def price(fresh, hit, generated):
    return (8 * fresh + 0.4 * hit + 40 * generated) / 1e6


usage = numeric("usage")
observed = [sum(r[k] for r in usage) for k in ("new", "cached", "out")]
batches = numeric("batches")
limits = numeric("limits")
over = numeric("overhead")[0]
density = [0.2585682201240366, 0.2964162005643911, 0.3378616207466944]
header = 112.33333333333333


def impute(r, rho):
    return max(r["lean"], round((r["raw_bytes"] - header * r["jobs"]) * rho))


def delta(limit=None, rho=density[1], reuse=1, extra=0):
    fresh = -over["new"]
    hit = -over["cached"]
    generated = -over["out"] - extra * len(batches)
    for r in batches:
        full = r["full"]
        if full < 0:
            full = impute(r, rho) if r["raw_bytes"] else r["lean"]
        if limit is None:
            y = sum(
                min(full, item["cap"]) * item["frequency"] for item in limits
            ) / sum(item["frequency"] for item in limits)
        elif limit == 0:
            y = r["lean"]
        else:
            y = min(full, limit)
        diff = y - r["visible"] - extra
        fresh += diff
        hit += diff * r["reads"]
    hit *= reuse
    return dict(
        fresh=round(fresh),
        cached=round(hit),
        output=generated,
        total=round(fresh + hit + generated),
        usd=round(price(fresh, hit, generated), 6),
    )


def interval(values):
    q = st.quantiles(values, n=40, method="inclusive")
    return [round(q[0], 4), round(q[-1], 4)]


def bootstrap(cases):
    rng = random.Random(20261213)
    stats = []
    for _ in range(10000):
        sample = rng.choices(cases, k=len(cases))
        stats.append(100 * (sum(b for a, b in sample) / sum(a for a, b in sample) - 1))
    return interval(stats)


def replay(rows):
    result = {}
    for mode in [0, 1]:
        group = [r for r in rows if r["compact"] == mode]
        keys = sorted({r["case"] for r in group})

        def pairs(field):
            return [
                tuple(
                    st.mean(
                        r[field] for r in group if r["case"] == k and r["version"] == v
                    )
                    for v in [0, 1]
                )
                for k in keys
            ]

        tokens = pairs("tokens")
        case_times = pairs("ns")
        info = {
            "cases": len(keys),
            "token_interval": bootstrap(tokens),
            "time_interval": bootstrap(case_times),
            "token_directions": [
                sum(b > a for a, b in tokens),
                sum(a == b for a, b in tokens),
                sum(b < a for a, b in tokens),
            ],
        }
        for ver in [0, 1]:
            sub = [r for r in group if r["version"] == ver]
            assert len(sub) == 4 * len(keys)
            ms = sorted(r["ns"] / 1e6 for r in sub)
            info[str(ver)] = [
                sum(r["tokens"] for r in sub) / 4,
                sum(r["lines"] for r in sub) / 4,
                sum(r["capped"] for r in sub) / 4,
                sum(r["failed"] for r in sub) / 4,
                round(st.median(ms), 4),
                round(st.mean(ms), 4),
                round(ms[math.ceil(0.95 * len(ms)) - 1], 4),
            ]
        result[mode] = info
    return result


native = read("native")
pairs = [(int(r["native_ms"]), int(r["fast_ms"])) for r in native]
loo = [
    sum(a - b for r, (a, b) in zip(native, pairs) if r["case"] != k) / 12
    for k in set(r["case"] for r in native)
]
matched = [r for r in batches if r["full"] >= 0]
missing = [r for r in batches if r["raw_bytes"] and r["full"] < 0]
errors = [impute(r, density[1]) - r["full"] for r in matched]
baseline = delta()
report = {
    "classified": observed,
    "usd": price(*observed),
    "unclassified": sum(r["unknown"] for r in usage),
    "available_missing": [len(matched), len(missing)],
    "median_bytes": [st.median(r["raw_bytes"] for r in g) for g in (matched, missing)],
    "in_sample_mae": st.mean(map(abs, errors)),
    "density": [delta(rho=rho) for rho in density],
    "fixed_cap": {
        str(item): delta(limit=item) for item in [0, 1000, 2000, 4000, 10000]
    },
    "no_reuse": delta(reuse=0),
    "half_reuse": delta(reuse=0.5),
    "extra_generated_break_even": baseline["usd"]
    / (baseline["usd"] - delta(extra=1)["usd"]),
    "native_medians": [st.median(x) for x in zip(*pairs)],
    "native_totals": [sum(x) for x in zip(*pairs)],
    "native_leave_one_query_out_ms": [min(loo), max(loo)],
    "paired": replay(numeric("paired")),
    "synthetic": replay(numeric("synthetic")),
}
assert len(batches) == 3850 and len(matched) == 214 and len(native) == 14
assert sum(observed) == 732049126 and sum(item["frequency"] for item in limits) == 269
assert len(numeric("paired")) == 1008 and len(numeric("synthetic")) == 432
assert abs(baseline["usd"] - 4.5629) < 0.001
print(json.dumps(report))
(root / "results").mkdir(exist_ok=True)
(root / "results" / "estimates.json").write_text(json.dumps(report, indent=2) + "\n")
