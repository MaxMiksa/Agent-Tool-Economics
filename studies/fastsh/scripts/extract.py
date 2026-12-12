"""Local-only reconstruction. No commands from transcripts are executed."""

import argparse
import bisect
import collections as C
import csv
import json
import re
import sqlite3
from pathlib import Path

import tiktoken

parser = argparse.ArgumentParser()
parser.add_argument("home", type=Path, help="Codex data directory")
parser.add_argument("--exclude", required=True, help="research thread prefix")
parser.add_argument("--out", type=Path, default=Path("private/reconstruction"))
args = parser.parse_args()
start, end = "2026-12-11T16:00:00", "2026-12-12T20:59:00"
out = args.out
out.mkdir(parents=True, exist_ok=True)
db = sqlite3.connect(
    (args.home.resolve() / "state_5.sqlite").as_uri() + "?mode=ro", uri=True
)
paths = {
    i: Path(p)
    for i, p in db.execute(
        "select id,rollout_path from threads where updated_at>=?", (1797001200,)
    )
}
for name in ("sessions", "archived_sessions"):
    for path in (args.home / name).rglob("*.jsonl"):
        if path.stat().st_mtime >= 1797004800:
            paths[path.stem[-36:]] = path
enc = tiktoken.get_encoding("o200k_base")


def tok(s):
    return len(enc.encode_ordinary(s))


calls, usage, turns, rules = {}, {}, {}, {}
skips = 0
for i, path in sorted(paths.items()):
    if i.startswith(args.exclude) or not path.is_file():
        continue
    active = sub = False
    for line in path.open("rb"):
        if (
            i not in rules
            and b"fastsh:start" in line
            and b"fastsh:end" in line
            and b'"role":"user"' in line[:220]
        ):
            text = "".join(
                a.get("text", "") for a in json.loads(line)["payload"]["content"]
            )
            if "fastsh:start" in text:
                rules[i] = tok(text.split("fastsh:start", 1)[1].split("fastsh:end")[0])
        if not any(k in line[:100] for k in (b'"session_meta"', b'"turn_context"')):
            if not active or (
                b'"response_item"' not in line[:100]
                and b'"token_count"' not in line[:150]
            ):
                continue
        try:
            event = json.loads(line)
        except ValueError:
            skips += 1
            continue
        ts, v = event["timestamp"], event["payload"]
        if ts >= end:
            continue
        if event["type"] == "session_meta":
            sub = "subagent" in str(v.get("source"))
        elif event["type"] == "turn_context":
            active = "6.3-astra" in v.get("model", "")
            turn = v.get("turn_id")
            if active and ts >= start:
                turns.setdefault(turn, (i, sub))
        elif ts >= start and active:
            key = v.get("call_id")
            if v.get("type") == "token_count" and v.get("info"):
                z = v["info"]
                usage.setdefault(
                    (turn, z["total_token_usage"]["total_tokens"]),
                    (i, ts, z["last_token_usage"]),
                )
            elif v.get("type") in ("custom_tool_call", "function_call"):
                calls.setdefault(
                    key, [i, v.get("input", v.get("arguments", "")), "", ""]
                )
            elif key in calls and "output" in v:
                o = v["output"]
                calls[key][2:] = [
                    o if isinstance(o, str) else "".join(a.get("text", "") for a in o),
                    ts,
                ]


def write(name, columns, rows):
    with (out / (name + ".csv")).open("w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(columns.split())
        w.writerows(rows)


groups = C.defaultdict(list)
daily = C.defaultdict(C.Counter)
for i, ts, a in sorted(usage.values()):
    groups[i].append((ts, a))
    d = daily[12 + int(ts >= "2026-12-12T16")]
    d["events"] += 1
    d["new"] += a["input_tokens"] - a["cached_input_tokens"]
    d["cached"] += a["cached_input_tokens"]
    d["out"] += a["output_tokens"]
    d["unknown"] += a["total_tokens"] - a["input_tokens"] - a["output_tokens"]
    assert not a.get("cache_write_input_tokens") and a["input_tokens"] <= 272000
cols = "events new cached out unknown"
write(
    "usage",
    "day " + cols,
    ([k] + [v[j] for j in cols.split()] for k, v in sorted(daily.items())),
)


def reads(i, ts):
    us = groups[i]
    k = bisect.bisect_left([t for t, a in us], ts)
    n = 0
    for _, a in us[k + 1 :]:
        if a["cached_input_tokens"] < us[k][1]["input_tokens"] - 1024:
            break
        n += 1
    return n


def clean(o):
    o = re.sub(r"=== \[(\d+)\] [^\n]{0,150}? ===", r"[\1]", o)
    o = re.sub(
        r"\[\d+ms · (?:\d+ jobs|built-in|mixed|external)[^]\n]{0,115}\]", "", o
    ).strip()
    return o


def strip_footer(o):
    return re.sub(
        r"\[batch output capped at [^]\n]*\]",
        "[truncated]",
        re.sub(r"\[see batch spill L[\d-]+\]", "…", o),
    )


limits = C.Counter()
over = [
    sum(rules.get(i, 0) for i in groups),
    sum(rules.get(i, 0) * (len(g) - 1) for i, g in groups.items()),
    0,
]
batches = []
nfast = 0
for i, x, o, ts in calls.values():
    if "exec_command" in x:
        m = re.search(r"max_output_tokens\s*:\s*(\d+)", x)
        limits[int(m[1]) if m else 10000] += 1
    if "ALL_TOOLS" in x and "fastsh" in x and len(x) < 200 and " jobs · " not in o:
        over[0] += tok(o)
        over[1] += (tok(o) + tok(x)) * reads(i, ts)
        over[2] += tok(x)
    if not re.search(
        r"\[\d+ms · (?:built-in|external|mixed|web|session|error|\d+ jobs)", o
    ):
        continue
    nfast += 1
    if not re.search(r"\[\d+ms · \d+ jobs ·", o):
        continue
    body = o.split("Output:\n", 1)[-1].replace("\r", "")
    b = sum(map(int, re.findall(r"capped at \d+B from (\d+)B", body)))
    jobs = list(map(int, re.findall(r"\[\d+ms · (\d+) jobs ·", body)))
    m = re.search(r"full batch saved to: ([^]]+\.txt)\]", o)
    full = -1
    if (
        m
        and len(jobs) == 1
        and o.count("Script completed") == 1
        and o.count("batch output capped") == 1
    ):
        import tempfile

        p = Path(m[1].replace("\\\\", "\\"))
        if (
            p.parent.resolve() == Path(tempfile.gettempdir()).resolve()
            and re.fullmatch(r"fastsh-out-[0-9-]+\.txt", p.name)
            and p.is_file()
            and p.stat().st_size + jobs[0] == b
        ):
            full = tok(clean(p.read_text(encoding="utf8")))
    batches.append(
        [tok(body), tok(strip_footer(clean(body))), b, sum(jobs), full, reads(i, ts)]
    )
write("batches", "visible lean raw_bytes jobs full reads", sorted(batches))
write("limits", "cap frequency", sorted(limits.items()))
write("overhead", "new cached out", [over])
print(
    "Threads, turns, events, returns, batches, matched, malformed:",
    len(set(turns.values())),
    len(turns),
    len(usage),
    nfast,
    len(batches),
    sum(r[4] >= 0 for r in batches),
    skips,
)
print(daily, over)
