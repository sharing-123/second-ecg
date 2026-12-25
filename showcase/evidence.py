"""Collects the numbers behind the page, the figures and the README in docs/evidence.json."""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import second_ecg as s

published = {n: json.loads((ROOT / f"data/published/{n}.json").read_text()) for n in ("code", "external", "post_hoc")}
code, external = published["code"], published["external"]
trace, pairs, cohort = s.load("example_lead_ii"), s.load("ptbxl_pairs"), s.load("code_landmark")
near = pairs.query("days_apart <= 30")
example = pairs.query("ecg_1 == 6399").iloc[0]
gap, other = np.r_[near.gap_first, near.gap_second], np.r_[near.gap_second, near.gap_first] > s.OLDER
beads = []
for low in range(-15, 35, 5):
    k = (gap > low) & (gap <= low + 5)
    if k.sum() >= 10:
        beads.append([round(float(gap[k].mean()), 2), round(float(other[k].mean()), 4)])
strata = external["mimic"]["strata"]
r3 = lambda values: [round(float(v), 3) for v in values]
evidence = {
    "example": {
        "hours_apart": round(example.days_apart * 24),
        "age": int(example.age_first),
        "reads": r3([example.age_first + example.gap_first, example.age_second + example.gap_second]),
        "traces": [r3(trace.ecg_6399[:626]), r3(trace.ecg_6415[:626])],
    },
    "repeatability": {"code": code["rel"], "ptbxl": external["ptbxl"]["rel"], "mimic": external["mimic"]["utama"]},
    "differences": r3(near.gap_first - near.gap_second),
    "label": {"code": code["label"]["tetap"], "ptbxl": external["ptbxl"]["label"]["tetap"]},
    "within_sd": r3([external["mimic"]["dalam"][0]] + [strata[k]["sem"][0] for k in ("<=1 jam", "1-24 jam", "1-7 hari", "8-30 hari", "31-365 hari")]),
    "retest": {"parameters": s.RETEST, "zone": [code["S3"]["z20"], code["S3"]["z80"]], "observed": beads},
    "mortality": {
        "patients": code["utama"]["n"],
        "deaths": code["utama"]["mati"],
        "curves": {k: r3(100 * v) for k, v in s.standardized_mortality(cohort, np.linspace(0, 5, 41)).items()},
        "hazard_ratios": {k: code["utama"][v] for k, v in (("one", "satu"), ("both", "dua"), ("both_vs_one", "dua_vs_satu"))},
    },
}
(ROOT / "docs/evidence.json").write_text(json.dumps(evidence), newline="\n")
print(evidence["example"]["reads"], evidence["example"]["hours_apart"], evidence["within_sd"], beads, [v[-1] for v in evidence["mortality"]["curves"].values()])
