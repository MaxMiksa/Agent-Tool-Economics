"""Draw vector charts from archived numeric records. PyMuPDF 1.27.2.2."""

import csv
import json
import statistics as st
from pathlib import Path

import fitz

root = Path(__file__).resolve().parents[1]
out = root / "paper" / "figures"
out.mkdir(exist_ok=True, parents=True)
stats = json.loads((root / "results/estimates.json").read_text())


def read(stem):
    with (root / "data" / (stem + ".csv")).open() as f:
        return list(csv.DictReader(f))


ink = (0.08, 0.16, 0.24)
green = (0, 0.38, 0.38)
rust = (0.67, 0.24, 0.1)
grid = (0.81, 0.85, 0.87)


def chart(h):
    global pdf, page
    pdf = fitz.open()
    page = pdf.new_page(width=440, height=h)


def label(x, y, s, size=10, color=ink, bold=False, align=0):
    face = "hebo" if bold else "helv"
    x -= align * fitz.get_text_length(str(s), fontname=face, fontsize=size)
    page.insert_text((x, y), str(s), fontsize=size, fontname=face, color=color)


def line(x, y, x2, y2, color=grid, w=0.6):
    page.draw_line((x, y), (x2, y2), color=color, width=w)


def save(name):
    pdf.save(out / (name + ".pdf"), garbage=4, deflate=True)
    pdf.close()


chart(198)
label(4, 12, "Native output cap", 10, ink, True)
label(428, 12, "USD saved by fastsh", 10, ink, True, 1)
for idx, (k, v) in enumerate(stats["fixed_cap"].items()):
    y = 35 + idx * 30
    label(4, y + 4, "Same content" if k == "0" else f"{int(k):,}")
    x = 295 + v["usd"] * 5.6
    color = green if v["usd"] > 0 else rust
    line(295, y, x, y, color, 10)
    label(
        x + (5 if x > 295 else -5),
        y + 3.5,
        f"{v['usd']:+.2f}",
        9,
        color,
        True,
        int(x < 295),
    )
line(295, 21, 295, 172, ink)
label(295, 189, "0", 9, ink, False, 0.5)
save("caps")
chart(216)
label(4, 12, "Native minus fastsh, milliseconds", 10, ink, True)
label(433, 12, "Two orders per query", 10, green, True, 1)
raw = read("native")
for x in [-3000, -2000, -1000, 0, 500]:
    p = 363 + x * 0.104
    line(p, 22, p, 189, grid if x else ink)
    label(p, 206, str(x), 9, ink, False, 0.5)
for k in range(1, 8):
    y = 35 + 23 * (k - 1)
    label(2, y + 3, f"Q{k}", 9, ink, True)
    for a in [r for r in raw if int(r["case"]) == k]:
        d = int(a["native_ms"]) - int(a["fast_ms"])
        py = y + (-3 if a["order"] == "NF" else 3)
        x = 363 + d * 0.104
        line(363, py, x, py, green if d > 0 else rust, 2.5)
        if d < -200:
            label(x + 4, py - 4, str(d), 8, rust)
save("native")
chart(185)
label(3, 12, "Paired change in response tokens, sorted by case mean", 10, ink, True)
rows = read("paired")
ds = []
for k in range(1, 64):
    t = [
        st.mean(
            int(r["tokens"])
            for r in rows
            if int(r["case"]) == k and int(r["version"]) == v and r["compact"] == "0"
        )
        for v in (0, 1)
    ]
    ds.append(t[1] - t[0])
mx = max(abs(v) for v in ds)
for t in [-1, -0.5, 0, 0.5, 1]:
    y = 101 - 72 * t
    line(48, y, 438, y, ink if t == 0 else grid)
    label(43, y + 3, f"{mx * t:,.0f}", 9, ink, False, 1)
for k, d in enumerate(sorted(ds)):
    x = 53 + 6.12 * k
    if d:
        line(x, 101, x, 101 - 72 * d / mx, green if d < 0 else rust, 4.5)
save("changes")
