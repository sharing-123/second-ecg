"""Writes data/ from the outputs of the frozen analysis. Needs the study folder, so it runs once on the author's machine."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import wfdb

STUDY, OUT = Path(sys.argv[1]), Path(__file__).resolve().parent.parent / "data"
result = STUDY / "hasil"


def write(frame, name):
    frame.round(6).to_csv(OUT / name, index=False, lineterminator="\n")
    print(name, len(frame))


write(pd.read_csv(result / "pasangan_code.csv").rename(columns={"gap1": "gap_first", "gap2": "gap_second"}), "code_pairs.csv")
write(
    pd.read_csv(result / "kohort_code.csv").rename(columns={"t": "years", "e": "died", "m": "male", "gap": "gap_first", "gap_2": "gap_second"}),
    "code_landmark.csv",
)
p = pd.read_csv(result / "pasangan_ptbxl.csv")
for i in "12":
    p[f"ecg_{i}"] = p[f"r{i}"].str.extract(r"/(\d+)_hr$")[0].astype(int)
write(
    p.assign(male=1 - p.sex)[["ecg_1", "ecg_2", "jeda", "age1", "age2", "male", "gap1", "gap2"]].rename(
        columns={"jeda": "days_apart", "age1": "age_first", "age2": "age_second", "gap1": "gap_first", "gap2": "gap_second"}
    ),
    "ptbxl_pairs.csv",
)
m = pd.read_csv(result / "pasangan_mimic.csv")
names = {"<=1 jam": "within 1 hour", "1-24 jam": "1 to 24 hours", "1-7 hari": "1 to 7 days", "8-30 hari": "8 to 30 days", "31-365 hari": "31 to 365 days"}
write(
    m.assign(interval=m.strata.map(names))
    .dropna(subset=["u1", "u2"])[["interval", "jeda", "u1", "u2"]]
    .rename(columns={"jeda": "days_apart", "u1": "ecg_age_first", "u2": "ecg_age_second"}),
    "mimic_pairs.csv",
)
for source, name in (("internal", "code"), ("eksternal", "external"), ("posthoc", "post_hoc")):
    (OUT / "published").mkdir(exist_ok=True)
    (OUT / "published" / f"{name}.json").write_text(json.dumps(json.loads((result / f"{source}.json").read_text()), indent=1), newline="\n")

# One pair of real recordings, both annotated as normal and free of noise, thinned to 125 Hz for plotting.
trace = {}
for r in (6399, 6415):
    x, h = wfdb.rdsamp(str(Path(".cache/raw") / f"{r:05d}_hr"))
    trace[f"ecg_{r}"] = x[::4, h["sig_name"].index("II")]
write(pd.DataFrame({"seconds": np.arange(1250) / 125, **trace}), "example_lead_ii.csv")
