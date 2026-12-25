"""Draws the still figures in the README from docs/evidence.json, once for each GitHub theme."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E = json.loads((ROOT / "docs/evidence.json").read_text(encoding="utf8"))
SANS, SERIF = "Figtree,Segoe UI,Helvetica,Arial,sans-serif", "Cormorant Garamond,Garamond,Palatino Linotype,Cambria,serif"
THEMES = {
    "dark": {"card": "#0b1228", "edge": "#24335f", "text": "#eef1fa", "muted": "#a3aecb", "gold": "#e6bd6c", "red": "#ff6480"},
    "light": {"card": "#f7f9ff", "edge": "#cdd7ef", "text": "#111b3a", "muted": "#53608a", "gold": "#8a5f14", "red": "#b80f36"},
}  # fmt: skip


def text(x, y, words, size, fill, family=SANS, anchor="start"):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-family="{family}" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{words}</text>'


def save(name, theme, height, label, body):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="{height}" viewBox="0 0 1200 {height}" role="img" aria-label="{label}">{body}</svg>\n'
    (ROOT / "assets" / f"{name}-{theme}.svg").write_text(svg, encoding="utf8", newline="\n")


def stats(theme, c):
    r, hr = E["repeatability"], E["mortality"]["hazard_ratios"]["both_vs_one"]
    cards = [
        (f"{r['code']['rc'][0]:.1f} years", "limit of repeatability in Brazil", c["gold"]),
        (f"{100 * E['label']['code'][0]:.0f}%", "of older labels came back in Brazil", c["text"]),
        (f"{hr['hr']:.2f}", "hazard ratio, both ECGs vs one", c["red"]),
        (f"{r['code']['n'] + r['ptbxl']['n'] + r['mimic']['n']:,}", "pairs of recordings, three countries", c["text"]),
    ]
    width, body = 292.5, ""
    for i, (value, label, color) in enumerate(cards):
        x = i * (width + 10)
        body += f'<rect x="{x + 1}" y="1" width="{width - 2}" height="158" rx="14" fill="{c["card"]}" stroke="{c["edge"]}"/>'
        body += text(x + width / 2, 86, value, 52, color, SERIF, "middle") + text(x + width / 2, 124, label, 17, c["muted"], anchor="middle")
    save("stats", theme, 160, ", ".join(f"{v} {label}" for v, label, _ in cards), body)


def limits(theme, c):
    rows = [("CODE-15%, Brazil", "same age in years", "code"), ("PTB-XL, Germany", "30 days apart or less", "ptbxl"), ("MIMIC-IV-ECG, USA", "24 hours apart or less", "mimic")]
    x0, unit, body = 330, 38, f'<rect x="1" y="1" width="1198" height="318" rx="14" fill="{c["card"]}" stroke="{c["edge"]}"/>'
    body += text(40, 46, "How far apart two ECG ages of one person can be, 95% limit in years", 20, c["text"])
    for tick in (0, 5, 10, 15, 20):
        body += f'<path d="M{x0 + tick * unit} 74V262" stroke="{c["edge"]}"/>' + text(x0 + tick * unit, 288, tick, 15, c["muted"], anchor="middle")
    body += f'<path d="M{x0 + 8 * unit} 66V262" stroke="{c["red"]}" stroke-width="2" stroke-dasharray="6 5"/>' + text(
        x0 + 8 * unit, 306, "8 years calls a heart older", 15, c["red"], anchor="middle"
    )
    for i, (name, when, key) in enumerate(rows):
        y, (value, low, high) = 104 + i * 58, E["repeatability"][key]["rc"]
        body += text(40, y, name, 19, c["text"]) + text(40, y + 22, when, 15, c["muted"])
        body += f'<rect x="{x0}" y="{y - 12}" width="{value * unit:.1f}" height="26" rx="5" fill="{c["gold"]}" opacity="0.85"/>'
        body += f'<path d="M{x0 + low * unit:.1f} {y + 1}H{x0 + high * unit:.1f}" stroke="{c["text"]}" stroke-width="3"/>'
        body += text(x0 + high * unit + 14, y + 7, f"{value:.1f}", 20, c["text"])
    save("limits", theme, 320, "Limits of repeatability of 17.7, 15.0 and 13.4 years in three datasets, all beyond the 8-year threshold", body)


for name, colors in THEMES.items():
    stats(name, colors)
    limits(name, colors)
