"""Isolated, alternating-order MCP replay. Supply trusted Windows binaries."""

import argparse
import csv
import json
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path

import tiktoken

cli = argparse.ArgumentParser()
cli.add_argument("old", type=Path)
cli.add_argument("new", type=Path)
cli.add_argument(
    "--manifest", type=Path, help="Private frozen list of allowlisted reads"
)
cli.add_argument("--out", type=Path, default=Path("build/replay.csv"))
args = cli.parse_args()
enc = tiktoken.get_encoding("o200k_base")


def send(p, method, params):
    msg = (
        json.dumps(dict(jsonrpc="2.0", id=17, method=method, params=params)).encode()
        + b"\n"
    )
    start = time.perf_counter_ns()
    p.stdin.write(msg)
    p.stdin.flush()
    line = p.stdout.readline()
    elapsed = time.perf_counter_ns() - start
    return json.loads(line)["result"], elapsed


def launch(exe, temp):
    env = dict(
        os.environ,
        TEMP=str(temp),
        TMP=str(temp),
        FASTSH_NO_METRICS="1",
        FASTSH_METRICS_PATH=str(temp / "metrics"),
    )
    p = subprocess.Popen(
        [str(exe.resolve()), "mcp"],
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    send(
        p,
        "initialize",
        dict(
            protocolVersion="2025-03-26",
            capabilities={},
            clientInfo=dict(name="codex", version="1"),
        ),
    )
    p.stdin.write(b'{"jsonrpc":"2.0","method":"notifications/initialized"}\n')
    p.stdin.flush()
    send(p, "tools/list", {})
    return p


def fixture(temp):
    lines = [
        f"def evaluate_{i}(price, units): return price * units + {i}\n"
        for i in range(240)
    ]
    (temp / "ledger.py").write_text("".join(lines), encoding="utf8")
    for n in (12, 60, 200):
        for limit in (1024, 4096, 16384):
            for q in (
                [f"slice ledger.py:1-{n}"],
                ['rg -n "def " ledger.py'],
                [f"slice ledger.py:1-{n}", 'rg -n "return" ledger.py'],
            ):
                yield [str(temp), q, limit, False]


def check(root, cmd):
    m = re.fullmatch(r"slice ([a-zA-Z0-9_./-]+):\d+-\d+", cmd)
    if not m:
        m = re.fullmatch(
            r"""rg -n (?:'[\w|. -]+'|"[\w|. -]+"|[\w.-]+) ([a-zA-Z0-9_./-]+)""", cmd
        )
    if not m or m[1].startswith(("-", "/")):
        raise ValueError("Unsafe command")
    path = (Path(root) / m[1]).resolve()
    if not path.is_relative_to(Path(root).resolve()) or not path.is_file():
        raise ValueError("Invalid input path")


def summarize(result):
    o = result["content"][0]["text"]
    o = re.sub(r"fastsh-out-[\d-]+.txt", "file.txt", re.sub(r"\[\d+ms ·", "[1ms ·", o))
    return [
        len(enc.encode_ordinary(o)),
        len(re.findall(r"(?m)^\d+:", o)),
        int("capped at" in o),
        int("failed]" in o or result.get("isError", False)),
    ]


args.out.parent.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=args.out.parent.resolve()) as tmp:
    temp = Path(tmp)
    cases = (
        json.loads(args.manifest.read_text()) if args.manifest else list(fixture(temp))
    )
    for root, cmds, cap, hist in cases:
        for cmd in cmds:
            check(root, cmd)
    ps = []
    try:
        for exe in (args.old, args.new):
            ps.append(launch(exe, temp))
        with args.out.open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(
                "case compact rep old_first version ns tokens lines capped failed".split()
            )
            for compact in (0, 1):
                for rep in range(4):
                    for k, (root, cmds, cap, hist) in enumerate(cases):
                        first = (rep + k) % 2
                        params = dict(
                            name="run_batch",
                            arguments=dict(
                                cwd=root,
                                cmds=cmds,
                                max_output_bytes=cap,
                                compact=bool(compact),
                            ),
                        )
                        pair = []
                        for j in (first, 1 - first):
                            r, ns = send(ps[j], "tools/call", params)
                            pair.append((j, r, ns))
                        for j, r, ns in pair:
                            writer.writerow(
                                [
                                    k + 1,
                                    compact,
                                    rep + 1,
                                    1 - first,
                                    j,
                                    ns,
                                    *summarize(r),
                                ]
                            )
    finally:
        for p in ps:
            p.stdin.close()
            p.wait(timeout=5)
print("Completed", len(cases) * 16, "calls")
