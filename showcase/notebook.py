"""Builds second_ecg.ipynb and runs it, so that every output in the file comes from the code above it."""

import re
import sys
from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent.parent
RAW, SITE = "https://raw.githubusercontent.com/sharing-123/second-ecg/main/assets", "https://sharing-123.github.io/second-ecg/"
REPO = "https://github.com/sharing-123/second-ecg"
cells = []


def md(source):
    cells.append(nbformat.v4.new_markdown_cell(source.strip()))


def code(source):
    cells.append(nbformat.v4.new_code_cell(source.strip()))


def film(name, alt):
    return f'<p align="center"><img src="{RAW}/{name}.webp" width="100%" alt="{alt}"></p>'


md(f"""{film("banner", "A heart made of 21,075 grains, circled by a golden ECG")}

<p align="center"><a href="{SITE}"><b>Open the live 3D page</b></a> &nbsp;·&nbsp; <a href="{REPO}"><b>GitHub</b></a> &nbsp;·&nbsp; <a href="{REPO}/blob/main/analysis/protocol.md"><b>Analysis plan</b></a></p>""")
md("## The live 3D page\n\nScroll inside the frame to walk from one instrument to the next. Run the cell below if the frame is empty.")
code(f'from IPython.display import IFrame\n\nIFrame("{SITE}", width="100%", height=700)')
md("""# Should an older heart be confirmed on a second ECG?

A neural network can estimate a person's age from an electrocardiogram. When the estimate exceeds the true age by more than 8 years, the heart has been called older, and people with that label die sooner on average. This notebook asks whether a second ECG would give the same label, and what it means when it does.

Every number below is computed in front of you from the paired readings of the study, and matches the paper. In Google Colab choose Runtime and then Run all. It takes about a minute and needs neither an account nor a file.

| | Section | What you will find |
|---|---|---|
| 1 | Get the data | four tables of paired readings and one small module |
| 2 | One man, two ECGs | what a disagreement looks like |
| 3 | Repeatability | how far apart two readings can be, in three countries |
| 4 | Time | how soon the error appears |
| 5 | The label | how often it comes back |
| 6 | The grey zone | how large a gap has to be before it lasts |
| 7 | Survival | what a confirmed label adds |
| 8 | Your own numbers | the same analysis on your recordings |
| 9 | Limits | what these data cannot tell you |""")
md("## 1. Get the data\n\nThe functions live in [second_ecg.py](https://github.com/sharing-123/second-ecg/blob/main/second_ecg.py), which needs numpy and pandas only.")
code(f"""import os
from pathlib import Path

if not Path("second_ecg.py").exists():
    os.system("git clone --quiet --depth 1 {REPO}")
    os.chdir("second-ecg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import second_ecg as ecg

NIGHT, PEARL, GOLD, RUBY, SKY = "#0b1228", "#eef1fa", "#e6bd6c", "#ff6480", "#7d9bff"
plt.rcParams.update({{
    "figure.facecolor": NIGHT, "axes.facecolor": NIGHT, "savefig.facecolor": NIGHT, "text.color": PEARL,
    "axes.labelcolor": PEARL, "xtick.color": "#a3aecb", "ytick.color": "#a3aecb", "axes.edgecolor": "#3a4a7a",
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 12, "figure.dpi": 110, "legend.frameon": False,
}})

code, ptbxl, mimic, cohort = (ecg.load(n) for n in ("code_pairs", "ptbxl_pairs", "mimic_pairs", "code_landmark"))
pd.DataFrame(
    [
        ("CODE-15%", "Brazil", len(code), "same age in years"),
        ("PTB-XL", "Germany", len(ptbxl), "shortest interval of each patient"),
        ("MIMIC-IV-ECG", "USA", len(mimic), "random sample in five intervals"),
    ],
    columns=["dataset", "country", "pairs", "how the pairs were chosen"],
)""")
md(f"""{film("twice", "Two ECG traces of one man, read as 58 and 47 years")}

## 2. One man, two ECGs

Lead II of a man of 40, recorded twice within 45 hours. Both recordings were annotated as normal and free of noise. We chose the pair because the readings disagree, so take it as an illustration and not as a typical case. His heart was beating faster in the first.""")
code("""trace = ecg.load("example_lead_ii")
pair = ptbxl[ptbxl.ecg_1 == 6399].iloc[0]
reads = pair.age_first + pair.gap_first, pair.age_second + pair.gap_second

fig, axes = plt.subplots(2, 1, figsize=(11, 4.4), sharex=True, sharey=True)
for ax, column, age, colour in zip(axes, ("ecg_6399", "ecg_6415"), reads, (RUBY, GOLD)):
    ax.plot(trace.seconds, trace[column], color=colour, lw=1.3)
    ax.set_title(f"ECG age {age:.0f}, true age {pair.age_first:.0f}", loc="left", color=colour)
    ax.set_ylabel("mV")
axes[1].set_xlabel("seconds")
plt.tight_layout()""")
md(f"""{film("spread", "1,285 beads between two glass panes at 15 years")}

## 3. How far apart can two readings be?

Subtract the true age from the ECG age and you have the gap. The within-person SD says how much the gap wanders between two ECGs of one person. Multiply it by 1.96 and by the square root of 2, and you have the repeatability coefficient, which 95% of differences should not exceed.

The primary analyses used pairs no more than 30 days apart in PTB-XL and no more than 24 hours apart in MIMIC-IV-ECG.""")
code("""near = ptbxl[ptbxl.days_apart <= 30]
soon = mimic[mimic.interval.isin(["within 1 hour", "1 to 24 hours"])]
datasets = {
    "CODE-15%": (code.gap_first, code.gap_second),
    "PTB-XL": (near.gap_first, near.gap_second),
    "MIMIC-IV-ECG": (soon.ecg_age_first, soon.ecg_age_second),
}

table = pd.DataFrame({name: ecg.repeatability(*pairs) for name, pairs in datasets.items()}).T
table.loc["MIMIC-IV-ECG", "icc"] = np.nan  # needs the gap, and age is not open there
table["low"], table["high"] = zip(
    *(ecg.interval(lambda a, b: ecg.repeatability(a, b)["repeatability"], *pairs, resamples=500) for pairs in datasets.values())
)
table.astype({"pairs": int}).round(2)""")
md(
    """The columns `low` and `high` are the 95% interval of the repeatability coefficient. They come from 500 resamples here and from 2,000 in the paper, so the last digit may differ. In all three countries the coefficient lies far beyond the 8 years that call a heart older."""
)
code("""fig, axes = plt.subplots(1, 3, figsize=(12, 3.9), sharey=True)
for ax, (name, (a, b)) in zip(axes, datasets.items()):
    d, limit = np.asarray(a) - np.asarray(b), table.loc[name, "repeatability"]
    ax.hist(d, bins=np.arange(-40, 41, 2), weights=np.full(len(d), 100 / len(d)), color=SKY, edgecolor=NIGHT)
    for side in (-limit, limit):
        ax.axvline(side, color=GOLD, lw=2)
    ax.axvspan(-8, 8, color=PEARL, alpha=0.10, lw=0)
    ax.set(title=f"{name}, ± {limit:.1f} years", xlabel="first minus second reading, years")
axes[0].set_ylabel("% of pairs")
plt.tight_layout()""")
md("The pale band spans 8 years on either side of zero, and the golden lines mark the limits of repeatability.")
md(f"""{film("time", "Six nested rings, each as wide as the error at its interval")}

## 4. How soon does the error appear?

If ECG age moved only because people grow older or fall ill, two ECGs taken within an hour should agree. They do not.""")
code("""order = ["within 1 hour", "1 to 24 hours", "1 to 7 days", "8 to 30 days", "31 to 365 days"]
sd = lambda a, b: ecg.repeatability(a, b)["within_sd"]
rows = []
for when in order:
    m = mimic[mimic.interval == when]
    rows.append((when, len(m), sd(m.ecg_age_first, m.ecg_age_second), *ecg.interval(sd, m.ecg_age_first, m.ecg_age_second)))
by_time = pd.DataFrame(rows, columns=["interval", "pairs", "within_sd", "low", "high"]).set_index("interval")
by_time.round(1)""")
code("""fig, ax = plt.subplots(figsize=(9, 3.8))
ax.errorbar(order, by_time.within_sd, [by_time.within_sd - by_time.low, by_time.high - by_time.within_sd], fmt="o", color=GOLD, ms=9, capsize=5, lw=1.8)
ax.set(ylim=(0, 8), ylabel="within-person SD, years", title="MIMIC-IV-ECG")
plt.tight_layout()""")
md(f"""{film("reproduced", "A ring of 100 pearls, from which 34 fall")}

## 5. Does the label come back?

Take a person called older on one ECG. How likely is the other ECG to agree? The order of the two recordings carries no meaning here, so both directions are counted.""")
code("""label = {}
for name in ("CODE-15%", "PTB-XL"):
    a, b = datasets[name]
    label[name] = (100 * ecg.reproduced(a, b), *(100 * x for x in ecg.interval(ecg.reproduced, a, b, resamples=500)))
pd.DataFrame(label, index=["reproduced, %", "low", "high"]).T.round(1)""")
md(f"""{film("chance", "A golden curve with ten red points and a glass slab over the grey zone")}

## 6. How large must the gap be?

A label that rests on a gap of 9 years is fragile, and one that rests on 25 years is not. The curve below gives the chance that a repeat ECG also reads more than 8 years older. It was fitted in CODE-15% and fixed before the PTB-XL recordings were opened.""")
code("""x = np.linspace(-15, 35, 300)
gap, again = np.r_[near.gap_first, near.gap_second], np.r_[near.gap_second, near.gap_first] > ecg.OLDER
bins = pd.cut(gap, np.arange(-15, 36, 5))
seen = pd.DataFrame({"gap": gap, "again": again}).groupby(bins, observed=True).mean()

fig, ax = plt.subplots(figsize=(9, 4.4))
ax.axvspan(2.9, 19.5, color=SKY, alpha=0.13, lw=0, label="grey zone, chance between 0.2 and 0.8")
ax.plot(x, ecg.chance_of_same_label(x), color=GOLD, lw=2.5, label="curve fixed in advance")
ax.plot(seen.gap, seen.again, "o", color=RUBY, ms=9, label="observed in PTB-XL")
ax.axvline(8, color=PEARL, ls=":", lw=1)
ax.set(xlabel="gap on the first ECG, years", ylabel="chance of the label on the repeat", ylim=(0, 1.02))
ax.legend(loc="upper left", fontsize=10)
plt.tight_layout()

pd.DataFrame({"gap on the first ECG": [5, 8, 12, 20, 30], "chance, %": (100 * ecg.chance_of_same_label([5, 8, 12, 20, 30])).round(0)})""")
code("""print(f"Average chance predicted  {100 * ecg.chance_of_same_label(gap).mean():.1f}%")
print(f"Average chance observed   {100 * again.mean():.1f}%")""")
md("""The red points sit above the curve over most of the grey zone. The model put PTB-XL patients in the right order but underestimated how often the label came back, so it needs recalibration before it is used in another population.

### Averaging helps

With two ECGs you can take the mean. The formula of Spearman and Brown shows how reliability grows with the number of recordings.""")
code("""k = np.arange(1, 7)
pd.DataFrame({"ECGs averaged": k, "reliability": ecg.reliability_of_mean(table.loc["CODE-15%", "icc"], k).round(2)}).set_index("ECGs averaged").T""")
md(f"""{film("risk", "Three ranks of organ pipes rising with mortality")}

## 7. What does a confirmed label mean for survival?

This part uses CODE-15% alone, because the other two open datasets have no suitable follow-up. A patient has to survive long enough to have a second ECG, and ignoring that would flatter everybody who had one. Follow-up therefore starts one year after the first ECG, by which time the second had been recorded.""")
code("""either = (cohort.gap_first > 8).astype(int) + (cohort.gap_second > 8)
summary = cohort.assign(label=either.map({0: "neither ECG", 1: "one ECG", 2: "both ECGs"})).groupby("label", sort=False)
summary.agg(patients=("died", "size"), deaths=("died", "sum"), mean_age=("age", "mean")).round(1).loc[["neither ECG", "one ECG", "both ECGs"]]""")
md("People with the label on both ECGs were 16 years younger than those without it, so raw deaths cannot be compared. The hazard ratios below are adjusted for age and sex.")
code("""hazard = ecg.mortality(cohort)
hazard.style.format({"hazard_ratio": "{:.2f}", "low": "{:.2f}", "high": "{:.2f}", "p": "{:.1g}"})""")
code("""years = np.linspace(0, 5, 41)
curves = 100 * ecg.standardized_mortality(cohort, years)

fig, ax = plt.subplots(figsize=(9, 4.4))
for name, colour, text in (("both", RUBY, "label on both ECGs"), ("one", GOLD, "label on one"), ("neither", PEARL, "label on neither")):
    ax.plot(1 + years, curves[name], color=colour, lw=2.6)
    ax.text(6.08, curves[name].iloc[-1], text, color=colour, va="center")
ax.set(xlabel="years since the first ECG", ylabel="mortality, %", xlim=(1, 7.4), ylim=(0, None), title="Standardized to the same age and sex")
plt.tight_layout()""")
md(
    """A label seen twice carried a higher hazard than a label seen once. Two findings temper that. The second ECG raised the C-index by only 0.004, so it sorts individuals more consistently without ranking a whole population much better. The difference had also gone after three years of follow-up, a result found after the main analysis and based on few deaths."""
)
md("""## 8. Try it on your own recordings

Replace the two lists with ECG ages of the same people, first and second recording. Ten people are enough to try the code and far too few to draw a conclusion. The numbers here are the first ten PTB-XL pairs.""")
code("""mine = near.head(10)
first = (mine.age_first + mine.gap_first).round(1).tolist()
second = (mine.age_second + mine.gap_second).round(1).tolist()
print(first)
print(second)

{k: round(float(v), 2) for k, v in ecg.repeatability(first, second).items()}""")
md(f"""{film("heart", "Everybody in the mortality analysis gathered into a heart")}

## 9. What these data cannot tell you

Mortality was studied in one country and awaits confirmation in another. The analysis plan was fixed before the external data were opened, but it followed a pilot in CODE-15% and was [registered on OSF](https://doi.org/10.17605/OSF.IO/YBX4N) only retrospectively, after the analysis was complete. Nobody knows why the second ECGs were taken, and hypertension, diabetes, smoking and treatment are not in the open data. One model was studied, and others may repeat better.

Nothing here is medical advice, and an ECG age should not guide the care of a patient by itself.

The recordings belong to [CODE-15%](https://doi.org/10.5281/zenodo.4916206), [PTB-XL](https://doi.org/10.13026/kfzx-aw45) and [MIMIC-IV-ECG](https://doi.org/10.13026/4nqg-sb35), and the model to [Lima and colleagues](https://doi.org/10.1038/s41467-021-25351-7).""")

book = nbformat.v4.new_notebook(
    cells=cells,
    metadata={
        "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
        "language_info": {"name": "python"},
        "colab": {"name": "second_ecg.ipynb", "provenance": []},
    },
)
for i, cell in enumerate(book.cells):
    cell["id"] = f"cell-{i:02d}"
NotebookClient(book, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}}).execute()
for cell in book.cells:
    cell.metadata.pop("execution", None)
text = nbformat.writes(book)
if re.search(r"Users|AppData|D:\\\\", text):
    sys.exit("a local path leaked into the notebook")
(ROOT / "second_ecg.ipynb").write_text(text + "\n", encoding="utf8", newline="\n")
empty = [i for i, c in enumerate(book.cells) if c.cell_type == "code" and not c.outputs]
print(len(book.cells), "cells, without output:", empty, f"{len(text) / 1e6:.1f} MB")
