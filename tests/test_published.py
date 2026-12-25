"""The clean module has to agree with the results of the frozen analysis, and the README with both."""

import json
from pathlib import Path

import numpy as np
import pytest

import second_ecg as s

ROOT = Path(__file__).resolve().parent.parent
CODE = json.loads((ROOT / "data/published/code.json").read_text())
EXTERNAL = json.loads((ROOT / "data/published/external.json").read_text())
near = lambda x: pytest.approx(x, abs=2e-5)


def agrees(pairs, published):
    r = s.repeatability(*pairs)
    assert r["pairs"] == published["n"]
    assert r["within_sd"] == near(published["sem"][0])
    assert r["repeatability"] == near(published["rc"][0])
    assert r["beyond_8_years"] == near(published["lebih8"][0])
    if "icc" in published:
        assert r["icc"] == near(published["icc"][0])


def test_code():
    p = s.load("code_pairs")
    agrees((p.gap_first, p.gap_second), CODE["rel"])
    assert s.reproduced(p.gap_first, p.gap_second) == near(CODE["label"]["tetap"][0])


def test_ptbxl():
    p = s.load("ptbxl_pairs").query("days_apart <= 30")
    agrees((p.gap_first, p.gap_second), EXTERNAL["ptbxl"]["rel"])
    assert s.reproduced(p.gap_first, p.gap_second) == near(EXTERNAL["ptbxl"]["label"]["tetap"][0])
    assert np.mean(s.chance_of_same_label(np.r_[p.gap_first, p.gap_second])) == near(EXTERNAL["S3_ptbxl"]["ramal"][0])


def test_mimic():
    m = s.load("mimic_pairs")
    m = m[m.interval.isin(["within 1 hour", "1 to 24 hours"])]
    agrees((m.ecg_age_first, m.ecg_age_second), EXTERNAL["mimic"]["utama"])


def test_interval():
    p = s.load("ptbxl_pairs").query("days_apart <= 30")
    low, high = s.interval(lambda a, b: s.repeatability(a, b)["repeatability"], p.gap_first, p.gap_second)
    assert (low, high) == pytest.approx(EXTERNAL["ptbxl"]["rel"]["rc"][1:], abs=1e-4)


def test_mortality():
    cohort, table = s.load("code_landmark"), s.mortality(s.load("code_landmark"))
    assert (len(cohort), cohort.died.sum()) == (CODE["utama"]["n"], CODE["utama"]["mati"])
    for row, key in (("one vs neither", "satu"), ("both vs neither", "dua"), ("both vs one", "dua_vs_satu")):
        published = CODE["utama"][key]
        assert table.loc[row, ["hazard_ratio", "low", "high"]].tolist() == pytest.approx([published["hr"], published["lo"], published["hi"]], abs=1e-4)


def test_reliability():
    for k in (2, 4):
        assert s.reliability_of_mean(CODE["rel"]["icc"][0], k) == near(CODE["S6"]["gap"][str(k)])


def test_frozen_files_are_unchanged():
    import hashlib

    for line in (ROOT / "analysis/frozen/SHA256SUMS").read_text().splitlines():
        digest, name = line.split()
        assert hashlib.sha256((ROOT / "analysis/frozen" / name).read_bytes()).hexdigest() == digest, name


def test_readme_quotes_the_results():
    page = (ROOT / "README.md").read_text(encoding="utf8")
    post_hoc = json.loads((ROOT / "data/published/post_hoc.json").read_text())
    hour, month = (EXTERNAL["mimic"]["strata"][k]["sem"][0] for k in ("<=1 jam", "8-30 hari"))
    both, late = CODE["utama"]["dua_vs_satu"], post_hoc[">3"]["dua_vs_satu"]
    rc = [d["rc"] for d in (CODE["rel"], EXTERNAL["ptbxl"]["rel"], EXTERNAL["mimic"]["utama"])]
    quotes = [f"{v:.1f} ({low:.1f} to {high:.1f})" for v, low, high in rc]
    quotes += [f"{both['hr']:.2f} (95% CI {both['lo']:.2f} to {both['hi']:.2f})", f"({late['hr']:.2f}, {late['lo']:.2f} to {late['hi']:.2f})"]
    quotes += [f"already {hour:.1f} years", f"reached {month:.1f} years", f"only {CODE['S45']['dm'][0]:.3f}"]
    quotes += [f"is {100 * s.chance_of_same_label(8):.0f}%", f"curve {EXTERNAL['S3_ptbxl']['auc'][0]:.2f})"]
    quotes += [f"predicted {100 * EXTERNAL['S3_ptbxl']['ramal'][0]:.0f}% where {100 * EXTERNAL['S3_ptbxl']['amati'][0]:.0f}%"]
    quotes += [f"| {100 * d['label']['tetap'][0]:.0f}% |" for d in (CODE, EXTERNAL["ptbxl"])]
    assert [q for q in quotes if q not in page] == []
