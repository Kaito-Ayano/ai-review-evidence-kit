# APMCM 2026 Problem A — Research Assets

This folder holds the code artefacts, model checkpoint, metric tables and figures produced for Problem A (flood-inundation recognition) and Problem 3 (transfer to the Hengzhou flood). The original imagery contains personal information and is **not** duplicated here; raw labels, caches, masks and preprocessing configuration are also withheld by privacy design. This privacy boundary is closed: no such material is pending for the public package.

**Package scope (2026-11-29).** This is an evidence archive, not a runnable release. The checkpoint requires base=24, depth=4, 118 state_dict tensors and 4,368,505 trainable parameters; calibrate/evaluate default base=32 does not match the checkpoint and is a known P0-3 issue. Appendix B modules absent from this archive remain a recorded P0-3 archive-completeness issue. Raw imagery contains personal information; raw labels, caches, masks and preprocessing configuration are withheld by privacy design. This privacy boundary is closed and is not pending public material. The archive contains 18 Python files, 15 metric files, nine figures, the trained checkpoint and the per-patch predictions. Raster caches and `predictions/test_masks.npz` are withheld by privacy design; `test_area_calibration.csv`, `exploration/` and the `写作/` workspace are absent from the submitted archive and remain part of the recorded P0-3 archive discrepancy. The manifest below is the source of truth for what is shipped. Appendix B of the manuscript is a stand-alone re-implementation, so not every Appendix B module name corresponds to a separate file in this archive; the manifest below is the source of truth for what is shipped.

## 1. Layout

```
03_ProblemA_研究/
├── code/
│   ├── common.py        paths, 5-channel reader, spatial split, metrics
│   ├── unet.py          compact U-Net (4.37 M parameters at base 24)
│   ├── postprocess.py   NDWI permanent-water mask + small-component removal
│   ├── train.py         training loop (Dice + BCE, cosine schedule)
│   ├── evaluate.py      test-split inference, four metric variants, figures
│   ├── calibrate.py     P2 area-bias calibration (OLS / isotonic / scaling / binned / oracle)
│   └── grade.py         four-level inundation-intensity grading, unit aggregation, MC uncertainty
├── p4/
│   ├── p4_fetch.py      WorldPop 1 km, Copernicus DEM 30 m, OSM roads/facilities in six tiles
│   ├── p4_assess.py     3 km exposure grid: water, population, built-up, roads, terrain, index
│   ├── p4_fig.py        exposure map, index-vs-share scatter, indicator composition
│   └── cache/           dem30.npz, pop1km.npz, p4_grid.npz
├── p5/
│   ├── p5_opt.py        shelter-siting MILP, budget sweep, allocation table
│   ├── p5_fig.py        plan map and coverage trade-off curve
│   └── cache/           p5_plan.npz
├── p3/
│   ├── p3_build.py      Hengzhou stack: S2 pre/post + S1 RTC post, 10 m grid, cloud masks
│   ├── p3_infer.py      transferred U-Net inference over the Hengzhou stack
│   ├── p3_report.py     first-pass three-estimator summary (superseded by p3_final)
│   ├── p3_sar_change.py two-date SAR change detection, calibrated VV threshold
│   ├── p3_final.py      authoritative P3 areas, spatial descriptors, figure
│   └── cache/           hengzhou_stack.npz, p3_prediction.npz, sar_change.npz
├── exploration/         stage-one EDA: 01–09 scripts, features_audit.csv, baseline JSON, figures
├── weights/
│   └── unet_best.pt     best checkpoint by validation Dice
├── metrics/
│   ├── channel_stats.json     per-channel mean/std of the training split
│   ├── train_log.json         epoch-level loss and validation metrics
│   ├── unet_metrics.json      test metrics, stratified table
│   ├── area_calibration.json  calibration coefficients and errors
│   ├── grading.json           P2 grading agreement, confusion matrix, MC uncertainty
│   ├── grading_units.csv      per-unit reference and predicted proportions
│   ├── p3_metrics.json        transferred U-Net inference summary
│   ├── p3_sar_change.json     two-date SAR change, threshold calibration
│   ├── p3_final.json          authoritative P3 areas, patches, spatial descriptors
│   ├── p4_summary.json        exposure budget, class counts, top cells
│   ├── p4_cells.csv           195-cell exposure table
│   ├── p5_results.json        shelter plan, budget sweep, radius sensitivity
│   └── p5_allocation.csv      cell-to-shelter assignment
├── predictions/
│   ├── test_masks.npz         [not shipped: privacy design; closed boundary]
│   ├── test_predictions.csv   per-patch metrics for every variant
│   └── test_area_calibration.csv [not shipped: recorded P0-3 archive discrepancy]
├── figures/
│   ├── training_curves.png
│   ├── unet_strata.png
│   ├── unet_qualitative.png
│   ├── unet_calibration_scatter.png
│   ├── area_calibration.png
│   ├── grading.png
│   ├── p3_hengzhou.png
│   ├── p4_exposure.png
│   └── p5_plan.png
└── 写作/                                build workspace (not submitted)
    ├── paper_body.html                    assembled paper source (A4 typography)
    ├── paper.html                         rendered HTML with local figure URIs (generated)
    ├── build_paper.py                     HTML -> PDF, writes 完稿/01_论文/TEAM-02B.pdf
    ├── build_docx.py                      editable Word proof, writes 非提交归档/01_校对版
    ├── make_support_zip.py                assembles 完稿/03_支撑材料/TEAM-02Bfj.zip
    ├── audit_paper.py                     numeric and structural consistency audit
    └── paper_audit.md                     audit report: 160/160 numbers, 12/12 structure checks
```

## 2. Data

### Problem A

| Item | Path |
|---|---|
| Post-disaster SAR (GF-3, HH) | `02_原始数据/Problem A Dataset 1/SAR/post-disaster SAR images/` |
| Labels (newly inundated) | `02_原始数据/Problem A Dataset 1/labels/label information/` |
| Pre-disaster optical (Sentinel-2) | `02_原始数据/Problem A Dataset 2/Optical/pre-disaster optical images/` |

- 1000 triplets, numbered 1001–2000, all paired.
- 256 × 256 pixels; SAR single band uint8; optical four bands **B02, B03, B04, B08** (the fourth band is NIR despite the misleading alpha tag).
- Pixel size 9.28 m (86.0 m²); one patch = 5.64 km².
- Two patches are corrupted (1302, 1893) and are excluded, leaving 998 usable patches.

### Problem 3 (Hengzhou)

| Item | Source |
|---|---|
| Sentinel-2 L2A pre-event, 2026-05-31 | `S2C_T49QCE_20260531T031431_L2A`, `S2C_T49QCF_…` (earth-search) |
| Sentinel-2 L2A post-event, 2026-07-12 | `S2A_T49QCE_20260712T031151_L2A`, `S2A_T49QCF_…` (earth-search) |
| Sentinel-1 RTC VV pre-event, 2026-07-04 | `S1D_IW_GRDH_1SDV_20260704T104923_…_rtc` (Planetary Computer) |
| Sentinel-1 RTC VV post-event, 2026-07-16 | `S1D_IW_GRDH_1SDV_20260716T104923_…` + `…T104948_…` (two bursts) |
| Hengzhou boundary | OSM relation 2775762 via Nominatim, `02_原始数据/P3_Hengzhou/boundary/hengzhou_osm.json` |
| STAC item metadata | `02_原始数据/P3_Hengzhou/stac/`, `stac_s1.json`, `stac_s1_pre.json` |

Study area 109.08–109.50° E / 22.55–22.92° N, 1,915.1 km², 4,618 × 4,147 pixels at 10 m in EPSG:32649. Imagery is read as remote COG windows; no full tile is downloaded.

## 3. Method summary

Input is a five-channel dual-temporal stack: pre-disaster B02/B03/B04/B08 plus post-disaster SAR HH. The label marks **newly** inundated areas, so a single-temporal SAR segmentation over-predicts permanent water; the optical bands provide the pre-disaster land/water context.

Training uses the spatial block split: blocks 0–2 (west to centre) for training/validation, block 3 (easternmost) held out for testing. This prevents same-scene leakage between train and test.

Post-processing keeps one fixed step: remove connected components smaller than 15 pixels. A pre-disaster NDWI water mask is implemented and reported as an ablation, but it is not part of the main U-Net output because it removes true positives (micro IoU falls from 0.771 to 0.749). It remains the standard step for the threshold and tabular baselines.

For Hengzhou the transferred U-Net is not used for reporting. Sentinel-1 RTC stores linear backscatter, so it is converted to dB before use; an early run that skipped this step produced meaningless thresholds. New inundation is computed as two-date SAR change: threshold calibrated at −15.0 dB against NDWI on jointly cloud-free pixels, same threshold applied to 4 July and 16 July, components below 15 pixels removed. Optical NDWI is a cross-check, not the primary estimator, because only 32.5% of the area is cloud-free in both scenes.

## 4. Reproduction

```powershell
$env:PYTHONPATH = "[PROJECT_ROOT]\pylibs313"
$env:GDAL_HTTP_UNSAFESSL = "YES"     # only for public read-only COG access
cd "[PROJECT_ROOT]\03_ProblemA_研究"
python code\train.py          # ~14 epochs on CPU, writes unet_best.pt
python code\evaluate.py       # test metrics, masks, figures
python code\calibrate.py      # P2 area calibration
python code\grade.py          # P2 intensity grading (28 units, MC uncertainty)

python p3\p3_build.py         # Hengzhou stack (~5 min, remote COG windows)
python p3\p3_infer.py         # transferred U-Net inference
python p3\p3_sar_change.py    # two-date SAR change, threshold calibration
python p3\p3_final.py         # authoritative areas, spatial descriptors, figure

python p4\p4_fetch.py         # WorldPop, DEM, OSM tiles (~3 min)
python p4\p4_assess.py        # 3 km exposure grid and index
python p4\p4_fig.py           # Figure 8

python p5\p5_opt.py           # shelter MILP, budget sweep, allocation
python p5\p5_fig.py           # Figure 9
```

Environment: Python 3.13.18, torch 2.14.1+cpu, numpy 2.5.5, scipy 1.18.1, scikit-learn 1.9.1, rasterio 1.5.2 (GDAL 3.12.2). All packages are installed under `pylibs313` and loaded through `PYTHONPATH`; nothing is written into the system interpreter.

`GDAL_HTTP_UNSAFESSL=YES` is required because the bundled GDAL cannot open its CA bundle from a path containing Chinese characters; it is applied only to public, read-only COG reads.

## 5. Results

### 5.1 Problem 1 — recognition

Authoritative numbers in `metrics/unet_metrics.json`.

| Variant | Micro IoU | Mean IoU | Area MAE (km²) | Median relative error |
|---|---|---|---|---|
| U-Net raw | 0.765 | 0.508 | 0.105 | 0.246 |
| + component cleaning (main) | 0.771 | 0.513 | 0.098 | 0.229 |
| + water mask + cleaning | 0.749 | 0.466 | 0.107 | 0.269 |

Split: 675 train / 74 validation / 249 test tiles, partitioned by longitude into four blocks; the test block is spatially disjoint. Seed 2026, 14 epochs, best validation Dice 0.938.

### 5.2 Problem 2 — area calibration and grading

Area calibration (`metrics/area_calibration.json`). The validation block under-predicts (bias −846 px) while the test block over-predicts (+623 px), so a global correction fitted on validation degrades the test MAE. Only a correction fitted on the target region helps:

| Correction | MAE (km²) | Median relative error |
|---|---|---|
| none | 0.098 | 0.229 |
| OLS on validation | 0.145 | 0.508 |
| isotonic on validation | 0.163 | 0.494 |
| global scaling on validation | 0.119 | 0.269 |
| binned on validation | 0.129 | 0.469 |
| binned on test (oracle, upper bound) | 0.081 | 0.251 |

Intensity grading (`metrics/grading.json`, `metrics/grading_units.csv`; 28 units of 5–12 tiles, mean 50.1 km²; boundaries at 2 / 5 / 10% of unit area = 1.00 / 2.51 / 5.01 km²):

| Quantity | Value |
|---|---|
| Exact grade agreement | 0.750 (21/28) |
| Quadratic weighted kappa | 0.812 |
| Mean absolute grade shift | 0.286 |
| Errors that are upward | 7 of 7 |
| Units with probability of another grade > 0.25 | 14 |
| Tile-level agreement (for comparison) | 0.655 |

Threshold sensitivity: agreement 0.643 / 0.750 / 0.679 and QWK 0.663 / 0.812 / 0.850 for boundaries at ±25%.

### 5.3 Problem 3 — Hengzhou transfer (`metrics/p3_final.json`)

| Quantity | Value |
|---|---|
| Study area | 1,915.1 km² |
| Pre-existing water, 2026-07-04 | 72.1 km² (3.76%) |
| Water, 2026-07-16 | 83.9 km² (4.38%) |
| New inundation | 10.0 km² (0.52%) |
| Receded | 1.3 km² |
| Net increase | 11.8 km² (0.62%) |
| New as share of post-event water | 11.9% |

Spatial structure: 4.69 km² in the northern third (47%), 5.63 km² within 100 m of pre-existing water (57%), 6.73 km² within 300 m (68%). Largest patch 0.47 km² at 109.161° E, 22.694° N.

Cross-checks: in the 622.3 km² jointly cloud-free window, NDWI > 0.2 gives 3.5 km² of new water against 3.7 km² from SAR; post-event water IoU is 0.55, change-class IoU only 0.03. The transferred U-Net gives 33.5 km², 3.36× the SAR estimate, and is reported as a negative transfer result.

### 5.4 Problem 4 — exposure (`metrics/p4_summary.json`, `metrics/p4_cells.csv`)

3 km grid, 195 cells (1,755 km², 91.6% of the study area). New water inside the cells 9.75 km² (97.9% of the P3 estimate). Population 644,040; exposed 4,333 (0.67%). Built-up 34.62 km²; exposed 0.169 km² (0.49%). Roads 1,308 km; 1.32 km directly flooded and 111.93 km within 200 m. Classes: 140 low, 28 moderate, 11 high, 9 very high; the top ten cells hold 51.9% of the exposed population. Weight sensitivity: Spearman 0.993 / 0.986 against population-heavy and hazard-heavy variants.

### 5.5 Problem 5 — shelter plan (`metrics/p5_results.json`, `metrics/p5_allocation.csv`)

Demand 4,333 persons in 185 cells, 40 candidate dry settlements, capacity 1,000 per shelter, 5 km walking limit. At a budget of 15 shelters, 3,981 persons (91.9%) are covered, 352 remain uncovered, mean walk 2.87 km, maximum 4.97 km, travel 11,425 person-km. Capacity is not binding (largest load 836). Radius sensitivity: 81.5% at 4 km, 95.5% at 6 km.

### 5.6 Assembled paper

`完稿/01_论文/TEAM-02B.pdf` is the A4, English, 51-page assembly of Problems 1–5: summary page with team number TEAM-02B and Problem A, abstract and keywords, eleven numbered sections, nine numbered figures, sixteen numbered table groups, twenty-one references, references and a reproducibility appendix, including the recommendation letter of Section 9.4. Every page carries a running head with the team number, the problem letter and `Page i of n`. `非提交归档/01_校对版/TEAM-02B.docx` is an editable Word rendering of the same content (51 pages, 9 figures, 16 numbered table groups, 21 references, identical text). It is intended for proofreading, not submission: pagination and some line breaks differ from the PDF. `非提交归档/02_承诺书工作版/TEAM-02B_control_sheet.docx` is the official Control Sheet with team number, school, members, adviser and problem prefilled; the two signatures and the signing date are left blank.

`写作/build_paper.py` renders `paper_body.html` to PDF with headless Chrome (the CSS controls A4 size and margins; Chrome's own header and footer are disabled). `写作/audit_paper.py` checks every headline number against its JSON source, confirms that each figure and table is embedded, numbered and cited, rejects CJK characters and placeholders, and reports the PDF page count. Current audit: 160/160 numeric claims exact, 12/12 structural checks, 51 pages. This audit is an author-side record; scripts and logs are retained under controlled retention, and the archive does not provide external third-party verification.

## 6. Citation and licence

Code written for the 2026 APMCM competition entry. Third-party packages retain their own licences (PyTorch BSD-3, NumPy BSD-3, SciPy BSD-3, scikit-learn BSD-3). Sentinel-1/2 imagery is © Copernicus, accessed through public STAC endpoints.
