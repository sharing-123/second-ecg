# Analysis plan, version 1

This is an English translation. The frozen original is [protocol.id.md](frozen/protocol.id.md), whose SHA-256 digest begins `f0861aaa11fa` and was recorded on 25 December 2026 at 06:03 UTC.

The plan was not registered publicly before the analysis. The internal data (CODE-15%) had already been seen in a pilot, so the internal part is planned and exploratory. PTB-XL and MIMIC-IV-ECG had not been opened. Only their description pages had been read, and the PTB-XL archive had been downloaded without being opened.

## Definitions

The gap is ECG age (Lima et al. 2021) minus chronological age, and the older label is a gap above 8 years. The age-corrected gap is the residual of a linear regression of ECG age on age, fitted with one random ECG per adult in CODE-15%.

The within-person SD is the square root of half the mean squared difference. The repeatability coefficient is 1.96 × √2 × that SD. Agreement is also given as ICC(1,1). Each patient contributes one pair. Two ECGs of one patient with an identical ECG age are taken to be copies, and one is kept.

## Corrections to the pilot, decided before the main analysis

The pilot contained copies. It also used age differences of 0 to 1 year with a 1-year landmark, although the true interval could approach 2 years and so create immortal time. The main analysis uses pairs at the same age in years with a 1-year landmark. Age differences of 0 to 1 year are used only with a 2-year landmark.

## Primary outcomes

U1 is the external repeatability coefficient. It succeeds if the lower 95% limit exceeds 8 years in PTB-XL (30 days or less) and in MIMIC-IV-ECG (24 hours or less).

U2 is mortality in CODE-15%, by Cox regression from a 1-year landmark in adults, adjusted for age (linear and quadratic) and sex. It compares the label on both ECGs with the label on exactly one, and succeeds if the 95% interval lies above 1.

## Secondary analyses

| | Question |
|---|---|
| S1 | How often the label recurs on the second ECG |
| S2 | Whether the second label adds information among patients labelled on the first ECG, after adjustment for the first gap |
| S3 | Logistic retest model fitted in CODE-15%, frozen, then tested in PTB-XL. The grey zone is a predicted probability of 0.2 to 0.8 |
| S4 | C-index for age and sex, then with the first gap, then with the mean of two |
| S5 | Correction for regression dilution, with the whole procedure bootstrapped |
| S6 | Number of ECGs needed for a reliability of 0.8 and 0.9, checked in people with four or more |
| S7 | Error within one recording, first against last 7 seconds |
| S8 | Within-person SD by interval |
| S9 | Patients with one ECG compared with those who have several |
| S10 | Strategies for a confirmatory ECG |

Sensitivity analyses cover copies included, thresholds of 5 and 10 years and 1 SD, the age-corrected gap, exclusion of conduction disease and atrial fibrillation, normal ECGs only, adjustment for ECG diagnoses, a 2-year landmark, age and sex subgroups, and other random draws of pairs.

## External data

In PTB-XL 1.0.3 each patient contributes the pair with the shortest interval. If fewer than 100 pairs lie within 30 days, the limit becomes 90 days. In MIMIC-IV-ECG 1.0 age is not open, so only the difference between ECG ages is used. The plan was to draw 800 patients in each of five interval strata.

Signals are resampled from 500 to 400 Hz, placed in the lead order of CODE and padded to 4,096 samples, without filtering. Recordings with a flat lead or more than 1% missing samples are excluded. Before any external file is opened, the code must reproduce the ECG ages distributed with CODE-15% to within 0.01 years. The external data are analysed once. Reporting follows GRRAS and STROBE.

# Amendments

| | When | Change |
|---|---|---|
| A1 | Before the external data were opened | Safer loading of the weights, and OpenVINO in place of PyTorch after both had given the same ages. Preprocessing unchanged |
| A2 | Before | Sensitivity analysis with doubled amplitude, because the physical scale of CODE-15% is uncertain |
| A3 | Before | The model was verified in part 11 of CODE-15% instead of part 17 |
| A4 | After the internal results, before the external data | Post hoc hazard ratios by period, because the proportional hazards test gave p = 0.018 |
| A5 | Before the external data were seen | 300 patients per MIMIC-IV-ECG stratum instead of 800, taken in the same random order, because the network was slow |
| A6 | Before the external results were seen | The reader uses the original file names. Contents and preprocessing unchanged |
