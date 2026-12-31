<p align="center"><img src="assets/banner.webp" width="100%" alt="A heart made of 21,075 grains, circled by a golden ECG, above the words A second ECG"></p>

<h1 align="center">A second ECG</h1>

<p align="center"><em>A network reads your age from your heartbeat. Ask it again tomorrow and the answer may have moved by a decade.</em></p>

<p align="center">
  <a href="https://colab.research.google.com/github/sharing-123/second-ecg/blob/main/second_ecg.ipynb"><img src="https://img.shields.io/badge/Open_in-Colab-e6bd6c?style=for-the-badge&labelColor=0b1228&logo=googlecolab&logoColor=e6bd6c" alt="Open the notebook in Colab"></a>
  <a href="https://sharing-123.github.io/second-ecg/"><img src="https://img.shields.io/badge/Live-3D_page-e6bd6c?style=for-the-badge&labelColor=0b1228" alt="Live 3D page"></a>
  <a href="https://github.com/sharing-123/second-ecg/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/sharing-123/second-ecg/ci.yml?branch=main&style=for-the-badge&label=Results_reproduced&labelColor=0b1228&color=4f7dff" alt="Whether the published results are reproduced"></a>
  <a href="https://pypi.org/project/second-ecg/"><img src="https://img.shields.io/pypi/v/second-ecg?style=for-the-badge&label=PyPI&labelColor=0b1228&color=e6bd6c" alt="Version on PyPI"></a>
  <a href="#data-and-licences"><img src="https://img.shields.io/badge/Data-open-4f7dff?style=for-the-badge&labelColor=0b1228" alt="Open data"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Code-MIT-4f7dff?style=for-the-badge&labelColor=0b1228" alt="Code under the MIT licence"></a>
</p>

<p align="center"><a href="#the-question">Question</a> &nbsp;·&nbsp; <a href="#what-we-found">Findings</a> &nbsp;·&nbsp; <a href="#run-it-yourself">Run it</a> &nbsp;·&nbsp; <a href="#how-it-was-done">Method</a> &nbsp;·&nbsp; <a href="#where-it-falls-short">Limits</a> &nbsp;·&nbsp; <a href="#data-and-licences">Data</a></p>

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/stats-light.svg">
  <img src="assets/stats-dark.svg" width="100%" alt="Limit of repeatability of 17.7 years in Brazil, 66% of older labels came back, hazard ratio of 1.64 for both ECGs versus one, 31,809 pairs from three countries">
</picture>

<p align="center"><img src="assets/journey.webp" width="100%" alt="A walk through a dark hall past seven instruments of gold, glass and pearl, each showing one result"></p>
<p align="center"><sub>One walk past all seven instruments, each drawn from the numbers in <a href="docs/evidence.json">evidence.json</a>. <a href="https://sharing-123.github.io/second-ecg/">Walk it yourself</a>.</sub></p>

## The question

A neural network can estimate age from a 12-lead electrocardiogram. People whose ECG age exceeds their true age by more than 8 years die sooner on average, and such a heart has been called older. That label usually rests on a single recording of ten seconds.

We took people with two recordings and asked the same network twice. How far apart are the answers, how often does the label come back, and does a label that comes back mean something different for survival?

<p align="center"><img src="assets/twice.webp" width="100%" alt="Two ECG traces of one man of 40, read as 58 and 47 years"></p>
<p align="center"><sub>One man, two ECGs, both annotated as normal. The pair was chosen because the readings disagree.</sub></p>

## What we found

### Two readings can differ by more than the threshold itself

<picture>
  <source media="(prefers-color-scheme: light)" srcset="assets/limits-light.svg">
  <img src="assets/limits-dark.svg" width="100%" alt="Limits of repeatability of 17.7, 15.0 and 13.4 years in three datasets, all beyond the 8-year threshold">
</picture>

| | Interval | Pairs | Repeatability coefficient, years (95% CI) | Older label reproduced |
|---|---|---:|---:|---:|
| CODE-15%, Brazil | same age in years | 29,943 | 17.7 (17.4 to 18.0) | 66% |
| PTB-XL, Germany | 30 days or less | 1,285 | 15.0 (14.1 to 16.0) | 76% |
| MIMIC-IV-ECG, USA | 24 hours or less | 581 | 13.4 (12.3 to 14.7) | age not open |

<table>
<tr>
<td width="50%"><img src="assets/spread.webp" width="100%" alt="1,285 beads heaped between two glass panes"><br><sub>Each bead is a patient from PTB-XL. The red ones differ by more than 8 years between two ECGs.</sub></td>
<td width="50%"><img src="assets/reproduced.webp" width="100%" alt="A ring of a hundred pearls from which 34 fall into a dish"><br><sub>A hundred older labels in Brazil. A second ECG gives 66 of them back.</sub></td>
</tr>
</table>

### The error is present within the hour

<p align="center"><img src="assets/time.webp" width="100%" alt="Six nested rings, each as wide as the error at its interval"></p>

The within-person SD was already 4.7 years for ECGs taken no more than an hour apart, and it reached 6.6 years at 8 to 30 days. Slow ageing cannot explain the first figure. Illness and treatment may have added to the second, since these were hospital patients.

### A wide gap lasts and a narrow one seldom does

<p align="center"><img src="assets/chance.webp" width="100%" alt="A golden curve with ten red points and a glass slab over the grey zone"></p>

With a gap of 8 years on the first ECG, the chance that the next one carries the label is 37%. It reaches 80% at about 19 years. The curve was fitted in Brazil and fixed before the German recordings were opened. It ranked those patients well (area under the curve 0.89) but predicted 33% where 38% was observed, so it needs recalibration before use elsewhere.

### A label seen twice carries more risk

<p align="center"><img src="assets/risk.webp" width="100%" alt="Three ranks of organ pipes that rise with mortality"></p>

Among 21,075 patients, 813 of whom died, the hazard ratio for the label on both ECGs versus one was 1.64 (95% CI 1.25 to 2.13), adjusted for age and sex. Two results keep that in proportion. The second ECG raised the C-index by only 0.004. The difference was also gone after three years of follow-up (0.85, 0.43 to 1.71), in an analysis added after the main result was known.

## Run it yourself

The [notebook](https://colab.research.google.com/github/sharing-123/second-ecg/blob/main/second_ecg.ipynb) opens in your browser, shows every step with its output, and has a cell for your own recordings. To work on your own machine you need Python 3.11 or later. The package contains the functions and the paired readings.

```bash
pip install second-ecg
```

```python
import second_ecg as ecg

pairs = ecg.load("ptbxl_pairs").query("days_apart <= 30")
ecg.repeatability(pairs.gap_first, pairs.gap_second)  # within_sd 5.41, repeatability 15.00, icc 0.79
ecg.reproduced(pairs.gap_first, pairs.gap_second)  # 0.761
ecg.mortality(ecg.load("code_landmark"))  # hazard ratios for one and for both labels
```

A clone of the repository adds the frozen scripts and the tests. After `pip install -r requirements.txt`, `python -m pytest` recomputes the main results and compares them with the published ones. The same comparison runs on GitHub after every change, and a test fails when this page disagrees with the results.

| Where | What |
|---|---|
| [second_ecg.py](second_ecg.py) | the analysis as one short module |
| [second_ecg.ipynb](second_ecg.ipynb) | the guided version, with outputs |
| [data](data) | paired readings, and the full results as JSON |
| [analysis/protocol.md](analysis/protocol.md) | the plan and every change made to it |
| [analysis/frozen](analysis/frozen) | the original scripts, byte for byte, with their SHA-256 digests |
| [docs](docs) and [showcase](showcase) | the 3D page, and the code that films it |

## How it was done

```mermaid
%%{init: {"theme": "base", "themeVariables": {"primaryColor": "#15234a", "primaryTextColor": "#eef1fa", "primaryBorderColor": "#e6bd6c", "lineColor": "#b8924c", "fontFamily": "Georgia"}}}%%
flowchart LR
    A[CODE-15%, Brazil<br>345,779 ECGs] --> B[Adults, copies removed<br>338,387 ECGs]
    B --> C[29,943 pairs<br>at the same age]
    B --> D[21,075 patients<br>1-year landmark]
    C --> E[Repeatability and<br>retest curve]
    D --> F[Mortality<br>813 deaths]
    E --> G{{Curve and plan<br>frozen}}
    G --> H[PTB-XL, Germany<br>1,285 pairs]
    G --> I[MIMIC-IV-ECG, USA<br>581 pairs]
```

The network is the one published by [Lima and colleagues in 2021](https://doi.org/10.1038/s41467-021-25351-7), used with its released weights. CODE-15% was held out when it was trained. We recomputed 2,400 of the ECG ages distributed with that dataset and matched all of them to within 0.0003 years.

A patient must survive to have a second ECG. Counting that time would make a repeat ECG look protective, so follow-up starts one year after the first ECG, when the second had already been recorded. The external data were analysed once, after the plan and the curve had been fixed.

## Where it falls short

Mortality was studied in one country and has not been confirmed in another. The plan was fixed before the external data were opened, but it was not registered publicly in advance, and a pilot in CODE-15% came first. The plan was [registered retrospectively on OSF](https://doi.org/10.17605/OSF.IO/YBX4N) after the analysis was complete. We do not know why the second ECGs were taken. Hypertension, diabetes, smoking and treatment are missing from the open data, and recording dates are missing from CODE-15%.

One network was studied, and another may repeat better. The study does not show that acting on a confirmed label helps anybody. Nothing here is medical advice.

<table>
<tr>
<td width="68%"><img src="assets/heart.webp" width="100%" alt="A heart made of grains, one for each person"><br><sub>One grain for each person in the mortality analysis, red for those who died. It is a drawing and not anatomy, and the red grains are enlarged.</sub></td>
<td width="32%"><img src="assets/phone.webp" width="100%" alt="The same walk on a phone"><br><sub>The <a href="https://sharing-123.github.io/second-ecg/">3D page</a> fits a phone too.</sub></td>
</tr>
</table>

## Data and licences

The code is under the [MIT licence](LICENSE). The tables in [data](data) are derived from open, de-identified datasets and keep the terms of their sources. Version 1.0.0 is archived on Zenodo at [doi:10.5281/zenodo.25681345](https://doi.org/10.5281/zenodo.25681345).

| Table | Source | Licence |
|---|---|---|
| `code_pairs.csv`, `code_landmark.csv` | [CODE-15%](https://doi.org/10.5281/zenodo.4916206), Ribeiro et al. | CC BY 4.0 |
| `ptbxl_pairs.csv`, `example_lead_ii.csv` | [PTB-XL 1.0.3](https://doi.org/10.13026/kfzx-aw45), Wagner et al. | CC BY 4.0 |
| `mimic_pairs.csv` | [MIMIC-IV-ECG 1.0](https://doi.org/10.13026/4nqg-sb35), Gow et al. | ODbL 1.0 |

The [weights](https://doi.org/10.5281/zenodo.4892365) of the network are not copied here. PTB-XL and MIMIC-IV-ECG are distributed by [PhysioNet](https://doi.org/10.1161/01.CIR.101.23.e215). A manuscript is in preparation. Until it appears, please cite the repository through [CITATION.cff](CITATION.cff), and cite the datasets with it.
