"""Repeatability of ECG age and the prognostic value of a second recording.

Every estimate in the paper that rests on paired ECG ages can be recomputed with the functions below.
They need numpy and pandas only, and each takes plain arrays, so they work on your own recordings too.

OLDER is the threshold of Lima et al. 2021, in years above chronological age. RETEST holds the intercept and slope
of the retest curve, which were frozen before the external data were opened.
"""

from math import erfc, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

__version__ = "1.0.0"

OLDER = 8
RETEST = (-1.8812612456951385, 0.1679894036253837)
DATA = Path(__file__).resolve().parent / "data"


def load(name):
    """One of code_pairs, code_landmark, ptbxl_pairs, mimic_pairs or example_lead_ii."""
    return pd.read_csv(DATA / f"{name}.csv")


def repeatability(first, second):
    """Agreement between two readings of the same people, one pair per person."""
    a, b = np.asarray(first, float), np.asarray(second, float)
    d = a - b
    within = np.mean(d**2) / 2
    between = 2 * np.var((a + b) / 2, ddof=1)
    return {
        "pairs": len(d),
        "within_sd": sqrt(within),
        "repeatability": 1.96 * sqrt(2 * within),
        "icc": (between - within) / (between + within),
        "beyond_8_years": np.mean(np.abs(d) > OLDER),
    }


def reproduced(first, second, threshold=OLDER):
    """Chance that the other ECG carries the older label, given that one of them does."""
    a, b = np.asarray(first) > threshold, np.asarray(second) > threshold
    return 2 * np.sum(a & b) / (np.sum(a) + np.sum(b))


def interval(statistic, *columns, resamples=2000, seed=0):
    """95% bootstrap interval. People are resampled, so both of their readings stay together."""
    columns = [np.asarray(c) for c in columns]
    rng, n = np.random.default_rng(seed), len(columns[0])
    draws = [statistic(*(c[i] for c in columns)) for i in (rng.integers(0, n, n) for _ in range(resamples))]
    return tuple(np.quantile(draws, [0.025, 0.975]))


def chance_of_same_label(gap):
    """Probability that a repeat ECG reads more than 8 years older, given the gap on the first."""
    intercept, slope = RETEST
    return 1 / (1 + np.exp(-(intercept + slope * np.asarray(gap, float))))


def reliability_of_mean(icc, recordings):
    """Spearman and Brown: reliability of the mean of several ECGs."""
    return recordings * icc / (1 + (recordings - 1) * icc)


def cox(years, died, covariates, steps=25):
    """Cox regression with Breslow ties. Returns coefficients and their covariance."""
    order = np.argsort(-np.asarray(years), kind="stable")
    t, e = np.asarray(years)[order], np.asarray(died)[order].astype(bool)
    x = np.asarray(covariates, float)[order]
    x = x - x.mean(0)
    p, beta = x.shape[1], np.zeros(x.shape[1])
    at_risk = np.searchsorted(-t, -t[e], side="right") - 1
    outer = (x[:, :, None] * x[:, None, :]).reshape(len(x), -1)
    for _ in range(steps):
        w = np.exp(x @ beta)
        s0 = np.cumsum(w)[at_risk]
        s1 = np.cumsum(w[:, None] * x, 0)[at_risk] / s0[:, None]
        s2 = (np.cumsum(w[:, None] * outer, 0)[at_risk] / s0[:, None]).sum(0).reshape(p, p)
        information = s2 - s1.T @ s1
        change = np.linalg.solve(information, x[e].sum(0) - s1.sum(0))
        beta = beta + change
        if np.abs(change).max() < 1e-8:
            break
    return beta, np.linalg.inv(information)


def mortality(cohort, threshold=OLDER):
    """Hazard ratios for the older label on one or both ECGs, adjusted for age and sex."""
    a, b = cohort.gap_first > threshold, cohort.gap_second > threshold
    age = (cohort.age - 50) / 10
    beta, cov = cox(cohort.years, cohort.died, np.column_stack([a ^ b, a & b, age, age**2, cohort.male]))
    rows = {}
    for name, c in {"one vs neither": (1, 0), "both vs neither": (0, 1), "both vs one": (-1, 1)}.items():
        c = np.array([*c, 0, 0, 0])
        m, s = c @ beta, sqrt(c @ cov @ c)
        rows[name] = {
            "hazard_ratio": np.exp(m),
            "low": np.exp(m - 1.96 * s),
            "high": np.exp(m + 1.96 * s),
            "p": erfc(abs(m / s) / sqrt(2)),
        }
    return pd.DataFrame(rows).T


def standardized_mortality(cohort, years, threshold=OLDER):
    """Expected deaths if everyone had the label on neither, one or both ECGs. Years count from the landmark."""
    a, b = cohort.gap_first > threshold, cohort.gap_second > threshold
    age = (cohort.age - 50) / 10
    x = np.column_stack([a ^ b, a & b, age, age**2, cohort.male]).astype(float)
    beta, _ = cox(cohort.years, cohort.died, x)
    order = np.argsort(cohort.years.values)
    t, risk = cohort.years.values[order], np.exp(x[order] @ beta)
    hazard = np.concatenate([[0], np.cumsum(cohort.died.values[order] / np.cumsum(risk[::-1])[::-1])])
    others = np.exp(x[:, 2:] @ beta[2:])
    steps = hazard[np.searchsorted(t, years, "right")]
    return pd.DataFrame(
        {name: [np.mean(1 - np.exp(-h * others * np.exp(shift))) for h in steps]
         for name, shift in (("neither", 0), ("one", beta[0]), ("both", beta[1]))},
        index=pd.Index(years, name="years"),
    )
