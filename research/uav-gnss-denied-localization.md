# UAV localization without GPS: papers, datasets, and new connections

Research date: 2026-12-03. Primary tool: the Lacuna Research MCP installed in this
project (`.mcp.json`). I made 218 MCP tool calls in four rounds, then ran web
searches to check novelty outside Lacuna's ML-focused corpus. The search log and
caveats are at the end.

## Summary

- **The field has split into six approaches.** The best recent systems combine
  several of them rather than relying on any single one (see the landscape section).
- **The classic benchmarks are saturated.** University-1652 and SUES-200 now
  show 96–99% Recall@1. DenseUAV, which looks like real low-altitude city
  flight, was thought open at 52.4%. SKYPART (NeurIPS 2026) now reports 91.85%
  under its own protocol (see 9b). Report results on UAV-VisLoc, GTA-UAV
  (cross-area), AnyVisLoc, OffNadirLoc, and a night (thermal) set. Measure
  metric error over whole flights, not only Recall@1.
- **The best overall design** is layered: visual-inertial odometry for relative
  motion, a belief filter over foundation-model descriptors for global position,
  6-DoF registration to orthophoto plus surface model (DSM) for precision, and an
  uncertainty gate on every absolute fix. A thermal branch covers night.
- **Five new connections** between papers survived prior-work checks. The two
  strongest:
  1. **Time-of-day-conditioned thermal reference maps.** This closes the
     day-night thermal gap that SCC-Loc (2026) names as open, using a mechanism
     from Solar-Flow (2026).
  2. **A targeted test of where "Localization Is Sufficient" breaks.** That paper
     names a regime its own benchmarks do not cover; existing datasets supply it.
- **December 2026 update** (section 9):
  - Twelve new papers.
  - A DenseUAV correction.
  - Two more connections: **C6**, a particle filter as the missing view-grouping
    step for training-free GeoLIFT whitening, and **C7**, using DAWN's
    thermal-translation uncertainty as a match mask.
- **Kaggle notebook (2×T4)** (section 10). It runs the layered design end to end
  on real multi-year Swiss orthophotos and includes DDP fine-tuning.
  - **First full GPU run:** 6.1 m median error with dense refinement and 3.6 m
    with the fine-tuned encoder, from a cold start.
  - **Real UAV-VisLoc flight:** the notebook now also runs on one. First CPU
    results are about 30–50 m.
  - **Dataset pitfalls:** its `Phi2` heading is the GPS course, which leaks
    GNSS, and the photo centres sit about 15 m ahead of the logged positions.
- **Three more connections, tested** (section 11), with a second Kaggle
  notebook, now run at full scale on 2×T4 (section 11a):
  - **C8, look-elsewhere-corrected recovery.** Supported on the well-calibrated
    flight. Adapted from a tracking hypothesis on Lacuna, it cut flight 03's
    jumps (photos more than 500 m off) from 21% with AMCL to 3%. On the harder
    flight 01 it beat AMCL but not a simpler robust rule. Its p-values are too
    optimistic: false peaks pass 9–58% of the time at α = 0.05, though that
    rate no longer grows with the search area.
  - **C9, dense-matching fixes as free labels.** The strongest result. Fixes
    made during the flight train an adapter that cuts flight 03's retrieval
    median from 76 m to 50 m, as well as true labels do (51 m), and its
    filter median from 43 m to 34 m.
  - **C10, archive-change-aware likelihood.** Its premise holds: archive change
    predicts failures (ρ = +0.28 at full scale, +0.42 in the prototype). The
    weighting itself does nothing. Averaging each place's descriptor over the
    archive and current map does the good: retrieval 46 → 37 m.
- **Five more connections, C11–C15** (section 12, and a paper in
  [`paper/main.pdf`](paper/main.pdf)):
  - **C11 (random field theory): negative.**
  - **C12 (conformal calibration of the gate), C13 (the filter's track as
    labels) and C14 (the adapter also helps the gate): supported.**
  - **C15, verified registration.** Candidates are verified with SuperPoint +
    LightGlue on attitude-corrected photos. The threshold is set at
    known-wrong places, and the filter re-localizes only at verified places.
    With a photo-to-photo fallback for single photos, every photo of flight 03
    is within 100 m on our stand-ins for ContinuLoc's two test sets. That
    holds as single photos and in the filter.
  - **Against ContinuLoc.** ContinuLoc with GIM reports 99.33% and 98.00%,
    which is within noise of 100%. We use no ground truth from the flight, and the
    protocols differ (see 12a). **Correction, 2026-12-23:** its data are public now.
    On its own 150 cross-area photos of flight 03, C24 places 149 and ContinuLoc with
    GIM 147. Its corrected positions of flights 03 and 04 have a sign error in the
    north component, so its medians (31–36 m) cannot be set against ours (about 5 m),
    and its recall on flight 04 may be too low
    ([`continuloc_check.md`](continuloc_check.md)).
  - **Second flight, Taizhou04 (flight 04), settings unchanged.** Single
    photos reach 100% (same-area) and 82.4% (cross-area) within 100 m,
    against 88.03% and 81.12% for ContinuLoc with GIM. By the published numbers that is a clear
    win on same-area and a tie on cross-area; because of the sign error above, the win is
    not established. An independent GPU re-run gives 99.3% and
    79.7%, so the cross-area tie can fall either way. The filter keeps 737 of 738 photos
    within 100 m (median 8.9 m), missing only the first photo (12a-2).
  - **Flight 03 is a development set.** C15 was refined after inspecting its
    test results. Rerun as first frozen, it reaches 94.8% and 97.4% on single
    photos and 92.3% in the filter, so flight 04 is the fair measure (12a-3).
  - **C16, a pre-registered improvement (13).** C16 was fixed and committed
    before any run. It verifies 10 candidates instead of 5 and takes its
    threshold from look-alike wrong places, because C15's wrong windows partly
    overlapped the true place. Results, one run:
    - flight 04 cross-area: 89.9% against 82.4% (+11 photos, none lost,
      p = 0.001). That is 8.7 points above ContinuLoc with GIM, just beyond
      two standard errors, but flight 04 was not blind for it.
    - flight 01, blind, cross-area: 60.4% against 56.7% (p = 0.031).
    - same-area: unchanged.
    - no false accepts anywhere.
  - **C17, without the logged yaw (14).** Pre-registered like C16, C17
    searches 12 headings instead of reading the test photo's yaw. It is worse
    on every split of both flights. Flight 04 drops to 95.3% (same-area) and
    64.9% (cross-area), and flight 01 to 69.3% and 37.2%. It makes one false
    accept, on flight 01. It recovers heading to a median of 2–6° and keeps
    its accuracy on the photos it places. So the single-photo results above
    depend on the heading log. The loss is a look-elsewhere effect over
    heading, in retrieval.

---

## 1. Landscape: the six approaches and their best current papers

| # | Approach | What it does | Best current papers (Lacuna links) |
|---|---|---|---|
| A | **Tile retrieval** (cross-view geo-localization) | Embed the drone image; retrieve the closest satellite tile | [BGG (2026)](https://lacuna.tiptreesystems.com/work/bgg-bridging-the-geometric-gap-between-cross-view): adapter on a frozen DINOv3, top University-1652 and SUES-200 scores · [JRN-Geo (2025)](https://lacuna.tiptreesystems.com/work/jrn-geo-a-joint-perception-network-based/version/art_be2e9171a8954e3fbfa6eeef592f5a71): RGB plus surface normals · [InfoGeo (ICML 2026)](https://lacuna.tiptreesystems.com/work/infogeo-information-theoretic-object-centric-learning/version/art_9dc36ab5c849470cbbfa528fed9c67e1): object slots for cross-domain generalization · [Sample4Geo (ICCV 2023)](https://lacuna.tiptreesystems.com/work/sample4geo-hard-negative-sampling-for-cross-view-geo/version/art_00e5256398e249da9cee8d5c291b83d5) · [SDPL (2024)](https://lacuna.tiptreesystems.com/work/sdpl-shifting-dense-partition-learning-for-uav-view/version/art_c220e1d7cc45479690ccc8f5aab829d9) · [MobileGeo (2025)](https://lacuna.tiptreesystems.com/work/mobilegeo-exploring-hierarchical-knowledge-distillation/version/art_4a4ff7afb72b413b9cb81a322cb2304c): 251.5 FPS on Jetson AGX Orin |
| A′ | Robustness within retrieval | Weather, missing pairs, noisy labels, partial overlap | [WeatherPrompt (NeurIPS 2025)](https://lacuna.tiptreesystems.com/work/weatherprompt-multi-modality-representation-learning-for-all/version/art_9f33e037d42e44008e944fffef42eb0f) · [GeoFuse (2026)](https://lacuna.tiptreesystems.com/work/road-maps-as-free-geometric-priors-weather-invariant): road maps as weather-invariant priors · [PAUL (CVPR 2026)](https://lacuna.tiptreesystems.com/work/paul-uncertainty-guided-partition-and-augmentation): GPS-drift-misaligned training pairs · [Game4Loc / GTA-UAV (2024)](https://lacuna.tiptreesystems.com/work/game4loc-a-uav-geo-localization-benchmark-from-game/version/art_600abe2fb72a43edbf1e7e5092aaa91c): partial-overlap matching · [CAEVL, "Beyond Paired Data" (WACV 2026)](https://lacuna.tiptreesystems.com/work/beyond-paired-data-self-supervised-uav-geo-localization/version/art_ac68b6a7ffa645dc8a8e24320b339ceb): trains on satellite images only |
| B | **Continuous and metric pose** (no tile grid) | Regress or search position, heading, and scale directly | [ContinuLoc (NeurIPS 2026)](https://lacuna.tiptreesystems.com/work/continuloc-continuous-pose-inference-over-neural-fields): neural-field map queried at any 4-DoF pose · [Bearing-UAV (2026)](https://lacuna.tiptreesystems.com/work/beyond-matching-to-tiles-bridging-unaligned-aerial): coordinates plus heading, under 10 m · [Hierarchical AVL (2025)](https://lacuna.tiptreesystems.com/work/hierarchical-image-matching-for-uav-absolute-visual/version/art_31558b3b1ec84fd0932e1c57cc23a741) · [GLVL (2023)](https://lacuna.tiptreesystems.com/work/jointly-optimized-global-local-visual-localization-of-uavs/version/art_146f571e6c754e5bbf9e8f5e1455ec6a) · [SkyReg, pixel-wise geo-registration (2026)](https://lacuna.tiptreesystems.com/work/pixel-wise-geo-registration-of-drone-and-satellite) |
| C | **6-DoF registration to geodata** | Register frames to an orthophoto plus DSM, a 3D mesh, or a building-outline (LoD) city model | [PiLoT (CVPR 2026)](https://lacuna.tiptreesystems.com/work/pilot-neural-pixel-to-3d-registration-for-uav): over 25 FPS on embedded hardware, no GNSS or IMU · [PiLoT v2 (2026)](https://lacuna.tiptreesystems.com/work/pilot-v2-pixel-to-orthogonal-map-alignment): orthophoto plus DSM, storage cut by more than 97% · [OrthoLoC (2025)](https://lacuna.tiptreesystems.com/work/ortholoc-uav-6-dof-localization-and-calibration) · [OrthoTrack (2026)](https://lacuna.tiptreesystems.com/work/orthotrack-continuous-6-dof-uav-trajectory-estimation): training-free, keyframes plus optical flow · [LoD-Loc](https://lacuna.tiptreesystems.com/work/lod-loc-aerial-visual-localization-using-lod-3d/version/art_9fba8b1fea954c9bb96ab102183b1f2d) → [v2](https://lacuna.tiptreesystems.com/work/lod-loc-v2-aerial-visual-localization/version/art_2d8f4d0054dd43cbadda022e7cf6cf50) → [v3](https://lacuna.tiptreesystems.com/work/lod-loc-v3-generalized-aerial-localization-in-dense) → [v4 (2026)](https://lacuna.tiptreesystems.com/work/lod-loc-v4-towards-generalized-aerial-visual-localization): roads, vegetation, and water as well as buildings, so it works in rural areas |
| D | **Sequential belief and fusion** | Filter many frames over time; fuse with IMU or VIO | [Localization Is Sufficient (2026)](https://lacuna.tiptreesystems.com/work/localization-is-sufficient-for-gps-denied-aerial-navigation): particle filter with AnyLoc descriptors, closed control loop, stale maps · [FoundLoc (2023)](https://lacuna.tiptreesystems.com/work/foundloc-vision-based-onboard-aerial-localization/version/art_e7c9c1a016884b05b5d3408d4e82534f): DINO plus VIO · [TACO (2026)](https://lacuna.tiptreesystems.com/work/taco-trajectory-aligning-cross-view-optimisation): matches only when IMU uncertainty grows · [SWA-PF (2025)](https://lacuna.tiptreesystems.com/work/swa-pf-semantic-weighted-adaptive-particle-filter/version/art_c048b55a9cac473c94d006225102f3bf) · [Video2BEV (ICCV 2025)](https://lacuna.tiptreesystems.com/work/video2bev-transforming-drone-videos-to-bevs-for-video/version/art_334229117dd44eae9dc57ff6cd4d38df) |
| E | **Night and thermal** | Match thermal images to optical maps | [Long-range thermal (2023)](https://lacuna.tiptreesystems.com/work/long-range-uav-thermal-geo-localization-with-satellite/version/art_2e2aa011ffb04623bd4e1979fa30966c) → [STHN (2024)](https://lacuna.tiptreesystems.com/work/sthn-deep-homography-estimation-for-uav-thermal-geo/version/art_f5955f0cd4f34a97ad8c12a1f56edbd7) → [UASTHN (2025)](https://lacuna.tiptreesystems.com/work/uasthn-uncertainty-aware-deep-homography-estimation-for-uav/version/art_d47313a03b2b4a48b452a543666a01f4): 7 m error, 97% success in a 512 m radius, flags its own failures · SCC-Loc (2026, [arXiv 2604.03120](https://arxiv.org/abs/2604.03120)): zero-shot DINOv2 · [AnyThermal (2026)](https://lacuna.tiptreesystems.com/work/anythermal-towards-learning-universal-representations/version/art_acb6ce7a6ff547b1922811b1e4e29f09): DINOv2 distilled into a thermal backbone |
| F | **Non-RGB fallbacks** | Terrain height, events, magnetics | [SPRIN-D winner (2025)](https://lacuna.tiptreesystems.com/work/kilometer-scale-gnss-denied-uav-navigation-via-heightmap/version/art_19cefb5c20e848849c4c5bafbfa806fc): LiDAR heightmap gradients against prior geodata, 9 km, RMSE under 11 m, CPU-only, flight under 25 m · [EV-Pose (2025)](https://lacuna.tiptreesystems.com/work/enabling-high-frequency-cross-modality-visual-positioning): event-camera positioning for landing |

Relevant Lacuna research directions:
- [Bridging the Perspective Gap Between Ground and Overhead Views](https://lacuna.tiptreesystems.com/direction/bridging-the-perspective-gap-between-ground-and-overhead-views-25122) (413 papers)
- [Resolving Perceptual Aliasing in Visual Localization](https://lacuna.tiptreesystems.com/direction/resolving-perceptual-aliasing-in-visual-localization-25339) (518)
- [Visual Place Recognition Across Extreme Appearance Changes](https://lacuna.tiptreesystems.com/direction/visual-place-recognition-across-extreme-appearance-changes-25336)
- [Urban Localization Without Satellite Signals](https://lacuna.tiptreesystems.com/direction/urban-localization-without-satellite-signals-25401) (271)
- [Appearance Invariant Localization Using Structural Geometry](https://lacuna.tiptreesystems.com/direction/appearance-invariant-localization-using-structural-geometry-9612) (161)
- [Temporal Sequence Matching for Visual Place Recognition](https://lacuna.tiptreesystems.com/direction/temporal-sequence-matching-for-visual-place-recognition-14271)
- [Overcoming Cumulative Trajectory Drift in Visual Odometry](https://lacuna.tiptreesystems.com/direction/overcoming-cumulative-trajectory-drift-in-visual-odometry-24443)

## 2. Benchmark reality check (Lacuna leaderboards)

The scores below are best reported values that Lacuna extracted from papers.
Protocols, altitude splits, and query direction vary, so treat them as ranges,
not one shared test.

| Benchmark | Best Recall@1 | By | What it means |
|---|---|---|---|
| [University-1652](https://lacuna.tiptreesystems.com/benchmark/university-1652) (2020) | 96.7 (JRN-Geo) / 96.2 (BGG, drone→satellite); mAP 96.8 (BGG) | 2025–26 | Saturated. Its drone views are synthetic, and every query has a perfectly centered tile. |
| [SUES-200](https://lacuna.tiptreesystems.com/benchmark/sues-200) (2023) | 99.3 (BGG), 98.8 (JRN-Geo) | 2025–26 | Saturated |
| [DenseUAV](https://lacuna.tiptreesystems.com/benchmark/denseuav) (2022/23) | 52.4 (GeoFuse, mean over weather, 80 m), 38.7 (original MSBA); **SKYPART reports 91.85 clean / 89.83 with weather** (not yet in the leaderboard) | 2026 | Was wide open; see the correction in 9b |
| [VIGOR](https://lacuna.tiptreesystems.com/benchmark/vigor) (ground↔satellite) | 78.0 (CLNet) | 2025 | Still open; a related task |
| [EuRoC](https://lacuna.tiptreesystems.com/benchmark/euroc) (VIO) | ATE about 0.014–0.024 m (Stereo-NEC, ORB-SLAM3, DROID-SLAM) | — | Indoor and short; says little about drift over kilometers |

CAEVL's authors draw the same conclusion: University-1652 and SUES-200 "have been
largely superseded" by DenseUAV, UAV-VisLoc, AnyVisLoc, and GTA-UAV. **A new method
should report on the harder sets.** A 1–2 point gain on University-1652 no
longer separates methods.

## 3. Datasets

### 3a. Drone to satellite or map (core)

| Dataset | Year | What it is | Use it for | Where |
|---|---|---|---|---|
| **UAV-VisLoc** | 2024 | Real multi-rotor and fixed-wing flights, 11 locations in China, orthorectified satellite maps, per-image latitude/longitude, altitude, and heading | Main real-flight benchmark for absolute localization; sequential flights. Practical notes in section 10. | [paper](https://lacuna.tiptreesystems.com/work/uav-visloc-a-large-scale-dataset-for-uav/version/art_3481df018c6e4aeaac693aa16c1dba5e) · [github.com/IntelliSensing/UAV-VisLoc](https://github.com/intellisensing/UAV-VisLoc) |
| **GTA-UAV** (Game4Loc) | 2024 | Synthetic (GTA V), about 81 km² of continuous area, varying altitude and camera attitude, partial-overlap ground truth | Cross-area generalization; partial-overlap training; pretraining | [paper](https://lacuna.tiptreesystems.com/work/game4loc-a-uav-geo-localization-benchmark-from-game/version/art_600abe2fb72a43edbf1e7e5092aaa91c) · [github.com/Yux1angJi/GTA-UAV](https://github.com/Yux1angJi/GTA-UAV) |
| **DenseUAV** | 2022/23 | Low-altitude urban, 14 universities; train 6,768 UAV / 13,536 satellite images; gallery 9,099 / 18,198 | Dense self-positioning; leaderboard best 52%, but SKYPART (NeurIPS 2026) reports 91.85% (section 9b) | [paper](https://lacuna.tiptreesystems.com/work/vision-based-uav-localization-system-in-denial-environments/version/art_ccf32cc1b0c841a2bafdbe43accb170a) · [github.com/Dmmm1997/DenseUAV](https://github.com/Dmmm1997/DenseUAV); the mirrors disagree on whether downloads are open or by request |
| **AnyVisLoc** | 2025 | 18,000 low-altitude oblique images, 15 cities, PDM@K metric | Oblique, low-altitude absolute localization | [paper](https://lacuna.tiptreesystems.com/work/exploring-the-best-way-for-uav-visual-localization/version/art_680f2803ed254e089b51fdbc42ec6bad) |
| **OffNadirLoc** | 2026 | Large off-nadir (steeply tilted) views | Robustness to camera tilt | [paper](https://lacuna.tiptreesystems.com/work/offnadirloc-benchmark-and-framework-for-challenging-uav) |
| **MTA-Dataset** | 2026 | UAV–satellite pairs at several tilt angles | Image matching under tilt | [paper](https://lacuna.tiptreesystems.com/work/mta-dataset-multiple-tilt-angle-dataset-for-uavsatellite/version/art_02a3b2be4a51419f806971e8bdec4250) |
| **ContinuScenes** (ContinuLoc) | 2026 | Several cities (UAV-VisLoc China plus swisstopo Switzerland), multi-date maps, **continuous flight routes** | Sequential and filtering work; varying map staleness | [paper](https://lacuna.tiptreesystems.com/work/continuloc-continuous-pose-inference-over-neural-fields) |
| **Bearing-UAV-90K** | 2026 | Multiple cities; coordinates plus heading | Continuous position and heading regression | [paper](https://lacuna.tiptreesystems.com/work/beyond-matching-to-tiles-bridging-unaligned-aerial) |
| **ViLD** (CAEVL) | 2026 | Real flights up to **1,600 m**; mostly fields and forests with few distinctive features; vignetting; non-nadir views | High-altitude, low-texture stress test | [paper](https://lacuna.tiptreesystems.com/work/beyond-paired-data-self-supervised-uav-geo-localization/version/art_ac68b6a7ffa645dc8a8e24320b339ceb) |
| **AerialVL** | 2024 (RA-L) | 11 image sequences, about 70 km of trajectory, satellite reference | Long-range sequential localization | [record](https://udspace.udel.edu/items/338c0b7c-993b-476c-a095-6820c6f1c031); not in Lacuna results |
| University-1652 / SUES-200 | 2020 / 2023 | Classic retrieval benchmarks (synthetic and real drone views) | Baselines only; saturated | [U-1652](https://lacuna.tiptreesystems.com/work/university-1652-a-multi-view-multi-source-benchmark/version/art_51b876ced54e4bce93ec9c58e74d4fe4) · [SUES-200](https://lacuna.tiptreesystems.com/work/sues-200-a-multi-height-multi-scene) |
| VPAIR / ALTO | 2022 | Aerial place recognition | Place recognition from altitude | [VPAIR](https://lacuna.tiptreesystems.com/work/vpair-aerial-visual-place-recognition-and-localization/version/art_77ca9bc880d64c73884e46ab0428e5b0) · [ALTO](https://lacuna.tiptreesystems.com/work/alto-a-large-scale-dataset-for-uav-visual/version/art_73d955a196df4bd3b5133d0bcecfea6c) |
| GeoText-1652 / UniV | 2024 / 2025 | Text descriptions of drone views; drone **video** | Language-guided and video-based localization | [GeoText](https://lacuna.tiptreesystems.com/work/towards-natural-language-guided-drones-geotext-1652-rm6f/version/art_344f8bfdc7af40e8b9cdec11dad690af) · [Video2BEV/UniV](https://lacuna.tiptreesystems.com/work/video2bev-transforming-drone-videos-to-bevs-for-video/version/art_334229117dd44eae9dc57ff6cd4d38df) |

### 3b. 6-DoF and 3D geodata

| Dataset | What it is | Where |
|---|---|---|
| **OrthoLoC** (2025) | More than 16k UAV images paired with orthophotos and DSMs, 6-DoF ground truth | [paper](https://lacuna.tiptreesystems.com/work/ortholoc-uav-6-dof-localization-and-calibration) |
| **UAVD4L** (3DV 2024) | Large-scale UAV 6-DoF localization | [paper](https://lacuna.tiptreesystems.com/work/uavd4l-a-large-scale-dataset-for-uav-6/version/art_621ed867de054296b65ea771b16be17b) |
| AirPan (LoD-Loc v4, 2026) | Synthetic panoptic building-outline (LoD) maps, including rural areas | [paper](https://lacuna.tiptreesystems.com/work/lod-loc-v4-towards-generalized-aerial-visual-localization) |
| AerialMegaDepth (CVPR 2025) | Co-registered aerial and ground 3D data | [paper](https://lacuna.tiptreesystems.com/work/aerialmegadepth-learning-aerial-ground-reconstruction/version/art_1adea7384d0b43cb949aab06f5074c88) |
| AerialMetric (2026) | 52k real and 16k synthetic UAV depth pairs (MoGe2-Aerial) | [paper](https://lacuna.tiptreesystems.com/work/aerialmetric-benchmarking-and-adapting-uav-monocular-metric) |

### 3c. Night, thermal, and events

| Dataset | What it is | Where |
|---|---|---|
| **Boson-nighttime** (STHN) | 10,256 / 13,011 / 26,568 train/val/test satellite-RGB–thermal pairs, nadir view, captured 21:00–04:00, about 1 m/px; STHN adds generated thermal images over 215.78 km² of desert and farmland | [STHN](https://lacuna.tiptreesystems.com/work/sthn-deep-homography-estimation-for-uav-thermal-geo/version/art_f5955f0cd4f34a97ad8c12a1f56edbd7) · [code](https://github.com/arplaboratory/satellite-thermal-geo-localization) |
| Thermal-UAV (SCC-Loc) | 11,890 thermal queries with orthophoto and DSM | [arXiv 2604.03120](https://arxiv.org/abs/2604.03120) |
| **Solar-Flow** paired aerial visible-to-infrared set | Paired visible and infrared images across **14 hour groups** of the day | [paper](https://lacuna.tiptreesystems.com/work/solar-conditioned-flow-matching-for-multitemporal-aerial) |
| Caltech Aerial RGB-T (ECCV 2024) | Synchronized RGB, thermal, GPS, and IMU in natural terrain | [paper](https://lacuna.tiptreesystems.com/work/caltech-aerial-rgb-thermal-dataset-in-the-wild/version/art_6111c984e824469b822da4819e6f2e66) |
| TartanRGBT (AnyThermal) | Diverse RGB-T, including aerial | [paper](https://lacuna.tiptreesystems.com/work/anythermal-towards-learning-universal-representations/version/art_acb6ce7a6ff547b1922811b1e4e29f09) |
| FRED (2025) | More than 7 h of synchronized HD RGB and event-camera drone video | [paper](https://lacuna.tiptreesystems.com/work/fred-the-florence-rgb-event-drone-dataset/version/art_f698e58b5b724e67b825c50c50b6cb9a) |

### 3d. Relative motion (VIO and SLAM)

[EuRoC](https://lacuna.tiptreesystems.com/benchmark/euroc) ·
[TartanAir](https://lacuna.tiptreesystems.com/work/tartanair-a-dataset-to-push-the-limits/version/art_925d8f6ed8424f7b81be6e376d359c7f) ·
[Blackbird](https://lacuna.tiptreesystems.com/work/the-blackbird-dataset-a-large-scale-dataset/version/art_418a3ef157554501bce57a7437249fe2) (aggressive flight up to 7 m/s) ·
[Mid-Air](https://lacuna.tiptreesystems.com/work/mid-air-a-multi-modal-dataset-for-extremely/version/art_3a70e7512baf4e99aa3590dffa32b2f4) (very low altitude, synthetic, weather and seasons).

## 4. The best way to combine current methods

No single approach covers every condition. The strongest recent systems use
three layers and gate each absolute fix by its uncertainty.

```
          IMU ──► VIO (relative, high-rate, drifts)
                      │ motion model
                      ▼
   ┌──────── belief over pose (particle filter / factor graph) ────────┐
   │                                                                    │
   │  coarse global fix     fine 6-DoF fix          fallback cues        │
   │  foundation-model      orthophoto+DSM          heightmap gradients  │
   │  descriptors / neural  registration           (LiDAR), road maps,  │
   │  field (any 4-DoF)     (PiLoT v2, OrthoTrack)  thermal branch       │
   │        └───────────── uncertainty gate (UASTHN CropTTA) ───────────┘
   │  trigger matching when VIO covariance grows (TACO)                  │
   └────────────────────────────────────────────────────────────────────┘
```

1. **Global position:** a particle filter weighted by off-the-shelf foundation-model
   descriptors needs no task training and handles stale maps.
   *Localization Is Sufficient* reports 0.91 and 0.60 success on SwissView100 and
   post-disaster xBD, against 0.76/0.36 for reinforcement learning and 0.51/0.08
   for SLAM+A*. Its theory: the belief settles at a rate set by **terrain
   distinctiveness minus map staleness**.
2. **Continuous pose:** replace tile grids with ContinuLoc's neural field. It
   matches the densest retrieval library's median error (10.2 m vs 11.9 m) with
   2.8 GB of storage instead of 26.9 GB, and adds heading and scale.
3. **Precision:** OrthoTrack (keyframe registration to orthophoto plus DSM, then
   optical flow between keyframes) or PiLoT v2 (more than 97% less storage than
   3D meshes). LoD-Loc v4 suits privacy-preserving building-outline maps and
   rural areas.
4. **Gating:** UASTHN's crop-based test-time augmentation (CropTTA) flags its
   main failure cases (textureless or corrupted views, self-similar or outdated
   maps, a UAV outside the search area) so a bad fix never enters the filter.
   TACO runs matching only when IMU uncertainty grows, which saves power.
5. **Hard regimes:** thermal (STHN, UASTHN, SCC-Loc) at night; road-map priors
   (GeoFuse) in bad weather; LiDAR heightmap gradients (SPRIN-D) below about 25 m,
   where satellite matching breaks down.

## 5. Five new connections between papers (with prior-work checks)

Each connection joins two or more papers that, in the results I examined, do
not cite or combine each other. "Novelty" means I found no matching paper in
the Lacuna results or a web search. It does **not** prove that none exists.

### C1. Time-of-day-conditioned thermal reference maps for localization around the clock. Novelty: **high**

- **The gap.** SCC-Loc (2026) notes that existing thermal localization datasets
  were collected purely at night and miss how thermal appearance changes over
  the day. STHN's night data was flown between 21:00 and 04:00.
- **The missing mechanism already exists.** STHN's Thermal Generative Module
  turns satellite images into synthetic thermal training data, and it is a
  **pix2pix GAN** with no time input. Solar-Flow (2026) conditions
  visible-to-infrared translation on three values computed from timestamp and
  GPS: solar elevation, a "thermal phase clock" (hours of heating since sunrise
  or cooling since sunset), and flight altitude. Its authors state that **"the
  same condition transfers to GAN-based translators."**
- **The connection.** Give STHN's generator the Solar-Flow condition. Before a
  mission, render the satellite map as thermal *for the planned flight hour*,
  then run STHN/UASTHN homography matching against it. Use UASTHN's CropTTA
  uncertainty to detect the dawn and dusk "thermal crossover" hours, when
  thermal contrast collapses, and switch to RGB then.
- **Testable prediction.** Without the condition, localization error should rise
  away from the night hours the generator was trained on. With it, error should
  stay flatter across hours. Uncertainty should still spike at crossover,
  because the contrast is truly gone, so the measurable win is correct
  rejection there, not lower error.
- **Data.** Solar-Flow's 14-hour-group paired set (to train the conditioning) ·
  STHN night set · SCC-Loc Thermal-UAV · Caltech Aerial RGB-T.
  Cheap extra ablation: swap the STHN encoder for AnyThermal. AnyThermal's data
  platform used FLIR Boson 640 cameras, and STHN's dataset is named
  "Boson-nighttime", which suggests the same sensor family. Confirm this before
  relying on it.
- **Closest prior.** SCC-Loc names the gap but does not synthesize
  time-conditioned references. Solar-Flow does translation only, with no
  localization. TIGER (CVPR 2026) does time-aware retrieval, but for RGB ground
  images. No result in Lacuna or the web search combined them.

### C2. A recursive belief filter over a continuous neural-field map. Novelty: **medium–high**

- *Localization Is Sufficient* runs its particle filter over AnyLoc descriptors
  of map crops on a half-overlapping grid. The state is 2-D position only, and
  the likelihood temperature is fixed.
- ContinuLoc stores the map as a hash-grid neural field that can be queried at
  any (x, y, heading, scale). It already runs **particle populations**, but
  re-initializes them for every image and never carries them over time.
- **The connection.** Keep ContinuLoc's populations alive across frames and
  propagate them with a motion model (VIO, or the commanded heading as in
  *Localization Is Sufficient*). The result is the *Localization Is Sufficient*
  filter, but in **4-DoF, with no tile quantization and about 10× less
  storage**. It also warm-starts each frame instead of rerunning ContinuLoc's
  three-stage global search (about 336 ms per frame for the full pipeline).
- **Testable prediction** from *Localization Is Sufficient*'s own bound: the gain
  should be largest when maps are fresh, where map fidelity limits accuracy. It
  should shrink to nothing when staleness dominates, because no map
  representation can recover content the map lacks. ContinuScenes provides
  multi-date maps and continuous routes, so staleness can be varied directly.
- **Closest prior.**
  [Fast Monte-Carlo Localization with continuous belief (CVPR 2018)](https://lacuna.tiptreesystems.com/work/fast-monte-carlo-localization-on-aerial-vehicles/version/art_768c417742984908a5139be86dbeca70)
  (indoor maps built from mixtures of Gaussians) ·
  SWA-PF (semantic distance maps) ·
  [BEV-Patch-PF](https://lacuna.tiptreesystems.com/work/bev-patch-pf-particle-filtering-with-bev-aerial/version/art_8cba87c814bac14c130d70a354f3bfe6)
  and [SeqLoc](https://lacuna.tiptreesystems.com/work/seqloc-beyond-the-single-frame-for-cross-view)
  (ground robots). None uses a learned neural-field descriptor map as the
  likelihood for a UAV filter.

### C3. Testing where "Localization Is Sufficient" fails. Novelty: **high**, and cheap

- *Localization Is Sufficient* shows that detours to gather information do not
  help on its benchmarks, but writes: *"Between these lies a regime of sharply
  varying margin in which a detour can pay, and which our benchmarks do not
  isolate."*
- **That regime can be built from existing data:**
  - ViLD: high-altitude fields and forests with almost no distinctive features.
  - STHN's 215 km² desert and farmland extension, where UASTHN reports false
    matches on self-similar terrain.
  - UAV-VisLoc's mixed terrain.

  Use *Localization Is Sufficient*'s own ambiguity map (its Eq. 8) to pick routes
  where distinctiveness changes sharply within detour reach, such as a blank
  field next to a town.
- **Experiment.** Compare three controllers: plain goal-pointing, an
  information-gain detour, and ActiveGeo-style viewpoint selection
  ([Towards Active Cross-View Object Geo-Localization, 2026](https://lacuna.tiptreesystems.com/work/towards-active-cross-view-object-geo-localization)).
  This runs offline in a gym built from orthophotos, so no new flights are needed.
- **Prediction.** Detours pay off only when the change in distinctiveness within
  reach outweighs the staleness term. Either outcome is informative: one
  confirms the bound, the other limits it.
- **First test (December 2026, notebook section 5, full 2×T4 run).** The
  map-only localizability score did **not** predict where single-frame
  retrieval fails (Spearman ρ = −0.04, p = 0.6, 240 frames). How much the place
  changed between the drone's imagery and the map did (ρ = −0.45,
  p = 2×10⁻¹³), but the drone cannot know that. So in this setting the hard
  places are the stale ones, not the look-alike ones. The usable version of that
  signal is the change between two *archive* map flights, which the notebook
  now tests (2021 against current). If it holds up, C3's "sharply varying
  margin" routes should be built from staleness, not from distinctiveness.

### C4. Event-camera geo-localization trained only on satellite imagery. Novelty: **medium**, because a commercial system already exists

- CAEVL reduces both satellite and drone images to **Canny edge maps** and
  trains on satellite images alone, with augmentations that imitate the drone's
  view. An event camera reports brightness changes, which occur mostly at
  edges, so its output is close to an edge map already.
- **The connection.** Use ESIM, an
  [open event-camera simulator](https://lacuna.tiptreesystems.com/work/esim-an-open-event-camera-simulator/version/art_7a77ac4ba7c84c0c90bbfd363ce7eb37),
  to fly a virtual camera over orthophotos. This produces unlimited paired
  event–satellite data for any region. Then train a CAEVL-style encoder on it.
- **The technical twist CAEVL lacks.** Events fire only at edges whose gradient
  has a component along the image motion. Edges parallel to the flight direction
  stay silent. The augmentation therefore needs to drop edges according to
  motion direction, using IMU velocity at test time.
- **Why it matters.** Event cameras do not blur at the speeds Blackbird flies
  (up to 7 m/s), handle the extreme light contrast of dusk and dawn, and respond
  within microseconds. EV-Pose shows that event-based positioning works for
  landing.
- **Closest prior.**
  - [EV-Pose (2025)](https://lacuna.tiptreesystems.com/work/enabling-high-frequency-cross-modality-visual-positioning):
    events plus IMU, for landing only.
  - A **commercial** neuromorphic terrain-fingerprint system from Advanced
    Navigation and MBDA, matched against fingerprints built from satellite
    imagery. Its method is not public, and press reports say it cannot fly at
    night ([report](https://www.digitalcameraworld.com/news/new-neuromorphic-camera-technology-could-enable-drones-navigate-in-areas-where-gps-fails)).

  I found no academic method or benchmark for wide-area event-to-satellite
  localization.
- **Data.** FRED (real RGB plus events from drones) and ESIM output from
  UAV-VisLoc or ContinuScenes orthophotos. A real-flight evaluation would need a
  new recording with an event camera; that dataset does not exist yet.

### C5. Learning from ordinary GPS-tagged flight logs. Novelty: **medium**

- Game4Loc weights each positive pair in its contrastive loss by the *known*
  overlap between drone and satellite views. That overlap is only known in
  synthetic data.
- PAUL (CVPR 2026) estimates, per pair, how much GPS drift has misaligned it.
- AutoCompass (2026) trains map matchers from noisy 2-D GPS, but for ground
  vehicles.
- **The connection.** Use PAUL's per-pair estimate as Game4Loc's overlap weight.
  Compute the expected overlap from the logged attitude and GPS (projected onto
  the DSM, as OrthoLoC does), and let PAUL's estimate correct for drift. The
  training data is then the routine flight logs that drone fleets record while
  GPS still works. That is far more real data than DenseUAV or UAV-VisLoc.
- **Closest prior:** PAUL, AutoCompass, and CAEVL each cover part of this. I did
  not find the combination.

### Checked and found crowded or partly done

- **Monocular depth matched against elevation maps instead of LiDAR:** already
  done by AeroMap3D ([2607.14009](https://arxiv.org/pdf/2607.14009)),
  DECO ([2608.22289](https://arxiv.org/pdf/2608.22289)), and
  TanDepth ([2409.05142](https://arxiv.org/abs/2409.05142v2)).
  What remains is narrow: add UnLoc's depth-uncertainty weighting (ICLR 2026,
  indoor floorplans) to SPRIN-D's heightmap-gradient matcher, with MoGe2-Aerial
  depth (AerialMetric) replacing LiDAR below 25 m.
- **Zero-shot DINOv2 thermal localization:** SCC-Loc already does this. Using
  AnyThermal's thermal-distilled backbone is left as an ablation inside C1.

## 6. Relevant Lacuna generated hypotheses

Lacuna's generated proposals barely cover this area. A search for "UAV
geo-localization GPS-denied" returned mostly unrelated proposals, and only these
five are relevant. They are machine-generated ideas, not published evidence.

- [Condition-gated pyramid descriptors for drone-to-satellite matching](https://lacuna.tiptreesystems.com/hypothesis/letting-the-query-decide-which-scale-to-trust-condition-gated-pyramid-7171744c0e678c0d): weather and altitude damage different spatial scales, so let the query choose which scale to trust.
- [Satellite as second camera](https://lacuna.tiptreesystems.com/hypothesis/satellite-as-second-camera-segment-wise-height-for-hovering-uav-registration-9849e1d114fa4aa9): a hovering drone sees no parallax, so use the satellite view as the second viewpoint to recover height. This fits PiLoT v2 and OrthoLoC.
- [Evidence-gated synthesis for cross-area localization](https://lacuna.tiptreesystems.com/hypothesis/evidence-gated-synthesis-for-cross-area-cross-view-localization-eb44ab3bd71347f0)
- [Keeping the edges: frequency-aware propagation for sub-meter accuracy](https://lacuna.tiptreesystems.com/hypothesis/keeping-the-edges-frequency-aware-propagation-for-sub-meter-cross-view-2cc3a4e46c0aedb0)
- [Calibration-free cross-view localization via geometry-preserving token merging](https://lacuna.tiptreesystems.com/hypothesis/merging-tokens-without-losing-the-geometry-calibration-free-cross-view-8c110cd236a5df94)

## 7. Caveats

- Lacuna's paper summaries are generated text. I read the **full text** of
  *Localization Is Sufficient*, ContinuLoc, CAEVL, UASTHN, STHN, AnyThermal, and
  Solar-Flow; every mechanism that C1–C5 depends on comes from those. The other
  papers I read as summaries only, so check any number from them in the original
  before relying on it.
- Leaderboard values are Lacuna's extractions; setups differ between papers.
- Lacuna's date is that of the indexed version. Some 2026 papers may have earlier
  preprints.
- Lacuna's corpus is ML-centric, so robotics venues are only partly covered. I
  ran web searches for the novelty checks, which surfaced SCC-Loc, AeroMap3D,
  DECO, TanDepth, and the Advanced Navigation and MBDA system.
- Lacuna's resource index has almost no datasets in this niche. Name searches
  for University-1652, SUES-200, DenseUAV, and GTA-UAV returned nothing. I
  found the datasets through their papers and benchmark pages instead.

## 8. Search log

Every call below went through the installed MCP server
(`uvx lacuna-research-mcp`, driven by `scripts/lacuna_call.py`). The exact
call lists are in `research/queries/round{1..4}.json` and can be re-run.

| Round | Calls | Purpose |
|---|---|---|
| 1 | 47 | Landscape. 19 paper searches (default and semantic ranking), 5 direction searches, 11 dataset-resource searches, 2 code-resource searches, 6 benchmark searches, 4 hypothesis searches |
| 2 | 81 | Leaderboards (University-1652, SUES-200, CVUSA, EuRoC). 22 dataset-paper searches. 32 paper contexts. 6 hypotheses, plus 7 more hypothesis searches. 5 direction searches and 5 direction contexts |
| 3 | 64 | Prior-work checks for six candidate connections (semantic plus lexical), 4 full texts, 22 paper and dataset contexts, 8 benchmark searches, 4 directions, 2 direction-paper pages |
| 4 | 26 | Second-pass prior-work checks (thermal, events, depth, terrain), 3 full texts, 10 contexts, 3 benchmark searches, DenseUAV / VIGOR / TartanAir leaderboards |
| 5 (Dec 2026 update) | 22 | Native MCP tools: 6 date-filtered paper searches (from 2026-06), 1 NeurIPS 2026 schedule search, 12 paper summaries, 2 prior-work checks for C6/C7, DenseUAV leaderboard |
| 6 (C8–C10, section 11) | 16 | Native MCP tools: 13 paper and hypothesis searches (recovery significance, conformal and extreme-value scores, test-time adaptation, change-aware maps, multi-epoch references), 2 hypothesis contexts, 1 paper context |
| 7 (C11–C15, section 12) | 43 | Native MCP tools: 18 searches (significance of peaks and look-elsewhere corrections, conformal rejection, pseudo-label safeguards and verified self-training, camera self-calibration from map registration, dense-matcher confidence, test-time adaptation during flight, UAV-VisLoc results), 19 paper summaries and full texts (ContinuLoc, AirLock+, SkyReg, SeqLoc and others), 1 hypothesis context, 1 benchmark search, 4 paper-benchmark lookups |

Web sources used for the novelty and dataset checks:
- [SCC-Loc (arXiv 2604.03120)](https://arxiv.org/abs/2604.03120)
- [AeroMap3D (arXiv 2607.14009)](https://arxiv.org/pdf/2607.14009)
- [DECO (arXiv 2608.22289)](https://arxiv.org/pdf/2608.22289)
- [TanDepth (arXiv 2409.05142)](https://arxiv.org/abs/2409.05142v2)
- [Neuromorphic navigation, Advanced Navigation / MBDA](https://www.digitalcameraworld.com/news/new-neuromorphic-camera-technology-could-enable-drones-navigate-in-areas-where-gps-fails)
- [GTA-UAV repository](https://github.com/Yux1angJi/GTA-UAV)
- [DenseUAV (arXiv 2201.09201)](https://arxiv.org/abs/2201.09201)
- [AerialVL record](https://udspace.udel.edu/items/338c0b7c-993b-476c-a095-6820c6f1c031)
- [UAV-VisLoc (arXiv 2405.11936)](https://arxiv.org/abs/2405.11936v1)

## 9. December 2026 update: recent papers (July–December 2026)

Searched 2026-12-03/04 with the installed Lacuna MCP (native tools this time):
six `search_lacuna` paper searches restricted to `date_from` 2026-06/07/08,
one NeurIPS 2026 schedule search (no matching sessions), 12 paper summaries,
two prior-work checks and the DenseUAV leaderboard. I read summaries only, not
full texts, so verify any number below in the paper before relying on it.

### 9a. What changed

| Approach | Paper (Lacuna) | What is new | Numbers reported |
|---|---|---|---|
| A, retrieval | [SKYPART: prototype-based semantic parts (NeurIPS 2026)](https://lacuna.tiptreesystems.com/work/weather-robust-cross-view-geo-localization-via-prototype) | 12 learnable part prototypes on DINOv2 ViT-S/14, a graph-attention layout branch, altitude FiLM used only in training, uncertainty-weighted multi-task loss; 26.95M parameters, single pass | Recall@1 98.74 SUES-200, 96.47 University-1652, **91.85 DenseUAV**; with 10 weather conditions 94.71 / 90.36 / 89.83 (WeatherPrompt 62.52 on SUES-200, Sample4Geo 71.60 on DenseUAV). Uses 448 px inputs, larger than most baselines |
| A, retrieval | [GeoCoM, warp-free consensus mining (2026)](https://lacuna.tiptreesystems.com/work/warp-free-cross-view-geo-localization-via-feature) | A joint-view attention pathway and shared "pattern probes" used only during training; inference cost unchanged | University-1652 drone→satellite Recall@1 97.42; VIGOR cross-area 73.60 |
| A′, post-processing | [Diagnose, Then Correct / GeoLIFT (2026)](https://lacuna.tiptreesystems.com/work/diagnose-then-correct-training-free-post-processing) | Training-free: PCA whitening, multi-view mean fusion, Sinkhorn de-hubbing on a frozen encoder | SUES-200 Recall@1 +5.3 to +12.1 points; University-1652 98.29 with 54 views; UAV-VisLoc single frame within 100 m 14.63% → 16.73%, median error 3.29 → 2.57 km, +2.8 ms per frame. **Averaging consecutive frames on a straight flight makes UAV-VisLoc worse**, and grouping views during continuous flight is left open |
| B, fine registration | [SkyReg, pixel-wise geo-registration (2026)](https://lacuna.tiptreesystems.com/work/pixel-wise-geo-registration-of-drone-and-satellite) | MASt3R/DUSt3R-style feed-forward 3-D reconstruction of the drone image and satellite tile, then per-pixel coordinates. No flat-ground homography | Mean geodetic error 44.88 m urban (RoMa 133.06 m), 21.34 m suburban (RoMa 112.10 m); within 20 m: 78.78% urban, 74.94% suburban; SuperPoint+SuperGlue below 2% in urban scenes. New SkyReg-Train/Bench data (LiDAR-derived dense labels) |
| B, fine registration | [Match Before You Merge (2026)](https://lacuna.tiptreesystems.com/work/match-before-you-merge-region-evidence) | Match each satellite patch to the drone grid **before** pooling; analytic, zero-initialised readout | Same accuracy in 5.8–7.0× fewer updates than GAGeo; +1.34 points when converged; gains concentrate at IoU ≥ 0.9 (CMA-Loc) |
| D, sequential | [SeqLoc (2026)](https://lacuna.tiptreesystems.com/work/seqloc-beyond-the-single-frame-for-cross-view) | Training-free online belief over a pose volume: entropy-tempered updates, map-shaped recovery prior, peak-anchored sub-grid readout | Rural CV-FSS: 5 m position recall 10.6% → 75.0%, 3° heading recall 18.4% → 86.2%. **Ground vehicles with OpenStreetMap**, not UAVs |
| D, sequential | [X²Localizer (2026)](https://lacuna.tiptreesystems.com/work/x-2-localizer-cross-grained-alignment-for-progressive) | Streaming ("progressive") video localization, with sliding-window re-localization for recovery | Single frame +4.7 Recall@1 and +11.5 Recall@10 over GAReT on GAMa (ground video) |
| C, 3-D geodata | [SOAR: LiDAR relocalization for UAVs (NeurIPS 2026)](https://lacuna.tiptreesystems.com/work/soar-regression-based-lidar-relocalization-for-uavs) | Map-free scene-coordinate regression from LiDAR that drops raw coordinates (coordinate-independent serialisation), so it tolerates yaw and altitude changes | New **UAVLoc** dataset (128-beam Ouster, 4 scenes, 13 irregular paths, 40–90 m altitude): mean 2.26 m / 2.03°, 91.96% within 5 m and 5° (RALoc 48.90%) |
| E, thermal | [DAWN (2026)](https://lacuna.tiptreesystems.com/work/dawn-regression-and-flow-matching-on-lora-tuned) | Thermal-to-visible translation through a bilateral grid plus coarse colour, predicted by LoRA-tuned DINOv3; a flow-matching variant gives per-pixel uncertainty from 8 samples | 20.48 dB L* PSNR, about 90 FPS; frame-level uncertainty ranks true error with Spearman 0.77. **Daytime only**; night is untested |
| Ground robots | [Meridian (2026)](https://lacuna.tiptreesystems.com/work/meridian-metric-semantic-primitive-matching-for-cross-view-9tv8) | SAM + DINOv2 primitives (points, bounded line segments) matched to aerial imagery; robust pose graph | 2.4 m average trajectory error over 19 km of parks and camps; with **1.5-year-old** imagery 2.91 m vs 2.38 m |
| VIO | [Not Losing Your Way (2026)](https://lacuna.tiptreesystems.com/work/not-losing-your-way-mitigating-visual-inertial-odometry) | The UAV drops markers or paints walls when an EKF information metric shows VIO is degrading | −35% RMSE in a white-cloth corridor; divergence 76% → 4% at 0.5 m/s in simulation |

Also new, seen as titles only (not read): [OffNadirLoc (CVPR 2026 Findings)](https://lacuna.tiptreesystems.com/work/offnadirloc-benchmark-and-framework-for-challenging-uav),
[MatchCityLoc](https://lacuna.tiptreesystems.com/work/matchcityloc-aerial-localization-in-lod-city-models) and
[PlanarCityLoc](https://lacuna.tiptreesystems.com/work/planarcityloc-breaking-silhouette-ambiguity-in-lod-aerial) (LoD city models),
[SemCityLoc](https://lacuna.tiptreesystems.com/work/semcityloc-aerial-6dof-localization-using-semantic-3d-city),
[UniGeo (text-guided cross-view localization with an MLLM)](https://lacuna.tiptreesystems.com/work/unigeo-a-multi-modal-large-language-model),
[Geo2 (CVPR 2026)](https://lacuna.tiptreesystems.com/work/geo2-geometry-guided-cross-view-geo-localization),
[SplatTether (VIO against Gaussian-splat maps)](https://lacuna.tiptreesystems.com/work/splattether-tightly-coupled-visual-inertial-localization),
[Towards Active Cross-View Object Geo-Localization](https://lacuna.tiptreesystems.com/work/towards-active-cross-view-object-geo-localization).

### 9b. Correction to the benchmark section

Section 2 called DenseUAV "wide open" at 52.4 Recall@1. Lacuna's DenseUAV
leaderboard holds only two papers: GeoFuse's 52.43, a mean over weather
conditions at 80 m altitude, and the original MSBA's 38.65. SKYPART now reports
91.85 clean and 89.83 averaged over its own DenseUAV weather extension. The
protocols differ (input size, which weather pipeline), so the numbers are not
directly comparable. Even so, DenseUAV retrieval is no longer an unsolved
benchmark. The open problems sit downstream: metric error over real flights,
stale maps, night, and oblique views.

### 9c. New datasets worth adding

| Dataset | What it is | Where |
|---|---|---|
| **SkyReg-Train / SkyReg-Bench** (2026) | Drone–satellite pairs with **per-pixel** geodetic labels from USGS LiDAR (Seattle, San Francisco) and SfM (83 landmarks); held-out Chicago (urban) and WRIVA-style suburban and disaster-affected areas | [paper](https://lacuna.tiptreesystems.com/work/pixel-wise-geo-registration-of-drone-and-satellite) |
| **UAVLoc** (SOAR, 2026) | UAV LiDAR relocalization: 128-beam Ouster, 4 scenes, 13 irregular paths, 40–90 m, aggressive yaw | [paper](https://lacuna.tiptreesystems.com/work/soar-regression-based-lidar-relocalization-for-uavs) |
| DenseUAV weather extension (SKYPART, 2026) | WeatherPrompt's 9 corruptions applied to DenseUAV queries | [paper](https://lacuna.tiptreesystems.com/work/weather-robust-cross-view-geo-localization-via-prototype) |
| CV-FSS (SeqLoc, 2026) | 34.8k panoramic frames on rural routes with OpenStreetMap tiles; ground vehicle, but the right shape for feature-sparse sequential tests | [paper](https://lacuna.tiptreesystems.com/work/seqloc-beyond-the-single-frame-for-cross-view) |
| **SWISSIMAGE time series** (swisstopo) | Free national orthophotos re-flown about every 3 years; the WMTS archive serves every epoch back to the 1990s for the same tile. Gives **real map staleness** for free | `https://wmts.geo.admin.ch/1.0.0/ch.swisstopo.swissimage-product/default/{year}/3857/{z}/{x}/{y}.jpeg` (used by the notebook) |
| CVW500k (2026) | 500k limited-FoV ground-to-satellite pairs from 225 countries (ground level, not UAV) | [paper](https://lacuna.tiptreesystems.com/work/seeing-less-in-a-sparse-world-cross-view) |
| Titles only: Subterra (GNSS-denied tunnels), GOOSELoc (ground-to-aerial off-road), OpenCVL, MultiFly | | Lacuna search results, 2026-08 to 2026-11 |

### 9d. Two more connections from the new papers

**C6. The particle filter is the missing "view grouping" step in GeoLIFT. Novelty: medium.**
- GeoLIFT shows two things: training-free whitening helps frozen encoders, and
  naive multi-view averaging *hurts* during straight flight on UAV-VisLoc,
  because consecutive frames show different ground. It leaves "automatically
  grouping views during continuous flight" open.
- A belief filter over position (*Localization Is Sufficient*) groups views
  correctly by construction: the VIO motion model moves each hypothesis before
  the next frame's evidence is applied. SeqLoc supplies the missing weighting,
  tempering each frame by its own similarity-map entropy, but it was built for
  cars on OpenStreetMap.
- **Combination.** Whitening fitted on map crops only, plus entropy-tempered
  particle-filter updates over DINOv2 descriptors, with augmented-MCL recovery.
  That is GeoLIFT's whitening and SeqLoc's tempering inside *Localization Is
  Sufficient*'s filter. The Kaggle notebook implements exactly this and reports
  each piece as an ablation.
- **Prior-work check.** A semantic Lacuna search for UAV filters that weight
  frames by retrieval entropy returned OrthoTrack, OrthoLoC, UASTHN, PiLoT and
  SeqLoc itself, and none of them combine these pieces. The components are
  individually known, which is why novelty is only medium.
- **First evidence (notebook, full 2×T4 run, one seed).** The plain particle
  filter latched onto a wrong place about 2 km away and never recovered
  (median error 1,982 m). With tempering and recovery it also latched on
  wrongly at first, but locked on at frame 23, meaning ten frames in a row
  within 50 m (median 21 m; 6.1 m with dense refinement). More seeds and the real UAV-VisLoc flight are needed before
  calling it a general result.
- **Real flight (UAV-VisLoc flight 03, CPU, reduced scale; section 10d).** The
  result did not carry over cleanly. The plain filter mostly held on, and
  recovery caused most of the large errors: it pulled particles towards runs of
  confidently wrong retrievals over uniform farmland. A robust likelihood with
  capped recovery cut the share of photos more than 500 m off from about 15% to
  1–5%, at the cost of a worse median. Recovery should probably draw only from
  retrieval peaks that stay consistent across frames.

**C7. Use DAWN's per-pixel uncertainty as the match mask for thermal-to-satellite registration (extends C1). Novelty: medium–high.**
- STHN generates thermal *references* from satellite images with pix2pix.
  UASTHN estimates the uncertainty of the *homography*. Neither knows which
  pixels of a thermal frame carry trustworthy visible-domain structure.
- DAWN-Flow outputs per-pixel lightness and colour spread for a thermal frame
  translated to visible. Its frame-level uncertainty ranks true error with
  Spearman 0.77, at about 47 FPS.
- **Combination.** Translate the thermal frame with DAWN-Flow, down-weight
  high-spread pixels in dense matching against the satellite map, and feed the
  remaining uncertainty to UASTHN's gate.
- **Caveat.** DAWN is trained and tested on **daytime** frames only. Its own
  limitation, that night breaks the solar-heating cue, is the gap C1's
  time-of-day conditioning is meant to close, so C1 and C7 should be tested
  together.
- **Prior-work check.** A semantic Lacuna search returned UASTHN, STHN,
  DiffusionUavLoc and GeoFuse, with no paper that uses translation uncertainty
  for matching.

## 10. Kaggle notebook (2×T4)

[`research/notebooks/uav_gnss_denied_localization_kaggle_t4x2.ipynb`](notebooks/uav_gnss_denied_localization_kaggle_t4x2.ipynb)
is a runnable version of section 4's layered design, plus C3 and C6.
- **Data.** Real swisstopo orthophotos for a 4 km × 4 km area near Burgdorf.
  The drone sees the 2018 flight; the map is the current one. Section 10 of the
  notebook adds a real flight from UAV-VisLoc (10c below).
- **Flight.** Simulated on the Swiss data: pinhole camera, ±2.5° gimbal error,
  drifting VIO, biased compass, noisy barometer.
- **Retrieval.** DINOv2 ViT-B/14 descriptors computed on both GPUs in parallel,
  with and without map-only PCA whitening.
- **Filter.** A cold-start particle filter with entropy tempering and
  augmented-MCL recovery.
- **Refinement.** SIFT versus dense DINOv2 patch matching across the six-year gap.
- **C3 test.** Map-only scores (localizability, and the change between the 2021
  archive flight and the current map) checked against per-frame error.
- **Fine-tuning.** Optional DDP fine-tuning on two other Swiss regions with
  `torch.distributed.run` on both T4s (AMP fp16, overlap-weighted InfoNCE), then
  re-evaluation on the untouched test area.

### 10a. Results of the first full 2×T4 run

From one run on Kaggle (ViT-B/14 at 280 px, 40 m grid stride, 240 frames,
one seed):

| Method (Swiss test area, 240 frames) | Median error | Within 25 m | Locked on at frame |
|---|---|---|---|
| VIO only (known start) | 106 m | 7% | – |
| Per-frame retrieval (whitened) | 46 m | 24% | – |
| Plain particle filter, cold start | 1,982 m | 0% | never |
| + entropy tempering + recovery | 21 m | 56% | 23 |
| + dense DINOv2 refinement | 6.1 m | 93% | 7 |
| + retrieval fine-tuned with DDP | 3.6 m | 97% | 8 |

- **Two GPUs.** Embedding ran at 252 images/s on both T4s against 131 on one.
  DDP fine-tuning took 493 s.
- **Fine-tuning** brought single-frame retrieval from a 45.6 m to a 29.5 m
  median, and from 79% to 95% within 100 m.
- **Refinement.** Dense matching gave 199 accepted fixes with a 4.3 m median
  error. SIFT rejected every frame.
- **Failures.** Frames 170–180 are a stretch where every method degrades.
- **C3 and C6.** The first results are in the C3 and C6 entries above.

### 10b. Fixed after that run

- **Learnable temperature.** The InfoNCE temperature stayed at its starting
  value (0.050) for the whole fine-tuning run. Adam moves each parameter by
  about one learning rate per step, and at the encoder's learning rate the
  log-scale could not move. It now has its own learning rate (5e-3).
- **A fair C3 test.** The change score that predicted failures in the run
  compared the map with the drone's own imagery year, which a drone cannot do.
  Section 5 now also scores change between the 2021 archive flight and the
  current map, which is known before take-off. Each score gets a Spearman ρ with
  a block-bootstrap confidence interval (20-frame blocks, 500 resamples).
  This has not been run on GPU yet.

### 10c. UAV-VisLoc in practice

The notebook's section 10 runs the same pipeline on flight 03 of
[UAV-VisLoc](https://github.com/intellisensing/UAV-VisLoc): Taizhou, 768 photos
over 74 km at 466 m in October 2018, with a satellite map from April 2021.
Things worth knowing before using the dataset, all checked against the files:

- **Access.** Two zips on the authors' Google Drive: an "example" zip (2.0 GB,
  flight 03 only) and the full set (16.4 GB, flights 01–11). Google Drive
  serves both with HTTP range requests. The notebook reads the zip index
  remotely and fetches only one flight's files (3.4 GB for flight 03,
  CRC-checked). The README gives no licence.
- **File quirks.**
  - The coordinate file is `satellite_ coordinates_range.csv`, with a space.
  - Map names in it are `03.tif` in the example zip and `satellite03.tif` in
    the full one.
  - Flight 09's map is four tiles.
  - Flight 07 has no attitude columns.
  - Flights 05 and 11 log height above sea level and up to 13° of tilt.
  - The maps are EPSG:4326 with equal-angle pixels (about 0.25 m × 0.30 m
    on the ground at 32°N), so they must be resampled before metric work.
- **Yaw is clockwise from north.** The paper's footnote says 0° is east. The
  data disagree.
- **`Phi2` is the GPS course.** It matches the direction between consecutive
  GPS fixes (median difference 0.0°, interquartile range 1.4°). Using it as a
  compass leaks GNSS into a GNSS-denied test. `Phi1` differs from the course by
  a few degrees of wind crab (median 4.3°), as a real yaw should, and is the one
  to use.
- **No EXIF.** The 3976 × 2652 JPEGs carry no camera metadata. The notebook
  calibrates the camera on 12–16 frames with known positions, by dense matching
  against the map:
  - image-up = `Phi1` − 4.3°;
  - horizontal field of view 52.3°, so the footprint is about 458 m × 305 m;
  - this yaw sign aligned 11 of 12 frames, against 5 of 12 for the opposite
    sign.
- **The photo centre is not the logged position.** The registered photo centres
  sit 15–18 m ahead of the logged GPS position in both flight directions, and
  about 5 m to the right. That is about 1.1–1.4 s of flight at 13.6 m/s, or a
  camera tilted about 2° forward. The dataset does not document it. Removing it
  lowers the median fix error from 20.6 m to 18.2 m in the CPU test.
- **Survey shape.** The flight is a lawnmower pattern with two headings (about
  125° and 310°) and no photos during the turns. Retrieval only ever sees two
  orientations of the map.
- **Other flights are harder to use.** The same camera calibration was tried on
  flights 01, 06 and 10 (December 2026, CPU):

  | Flight | Photos | Frames aligned (opposite yaw sign) | Field of view | Status |
  |---|---|---|---|---|
  | 01 (Changjiang) | 817 at 405 m | 5/12 (0/12) | about 46° | Usable |
  | 06 (Zhuxi) | 344 | 3/12 (2/12) | about 22° | Sign undecided |
  | 10 (Huailai) | 144 | 0/12 | – | Failed |

  - On flights 06 and 10 the logged height is probably above sea level. Flight
    10 logs 772 m, but its photos show fields a few hundred metres across.
  - Flight 10's map is five years newer and from a different season. Dense
    matching found about 7 matching points per frame even at the true
    position.
  - Flight 01's `Phi1` differs from the GPS course by a median of 18° and an
    interquartile range of 43°.

### 10d. First real-flight results (CPU, reduced scale)

These come from CPU prototype runs, not the GPU configuration:
- every 4th photo (192 of 768);
- ViT-S/14 at 224 px with whitening;
- 80 m grid stride;
- dense refinement every 3rd photo;
- simulated VIO, as on the Swiss data.

They are a first look, not a benchmark result.

| Method (flight 03, 192 photos) | Median error after photo 20, per seed | Photos > 500 m off |
|---|---|---|
| Per-frame retrieval (whitened; raw: 206 m) | 107 m (47% within 100 m) | – |
| Plain particle filter, cold start | 39–62 m (4 seeds) | 0–2% |
| + entropy tempering + recovery | 39–55 m (4 seeds) | about 15% |
| + dense refinement | 33–43 m (3 seeds) | 13–15% |
| + robust likelihood and capped recovery | 36–53 m (3 seeds) | 1–5% |

- **Harder than the Swiss case.** Retrieval is about twice as far off. Accepted
  fixes land about 18 m from the logged position, against 4.3 m on the Swiss
  data. Likely causes:
  - the different camera, and the fact that its field of view had to be
    estimated;
  - uncompensated tilt;
  - ortho errors in the satellite map;
  - October against April.
- **A new failure mode.** Near the north-west end of the survey, over uniform
  farmland, retrieval was confidently wrong (1.2–2.7 km off) for about ten
  photos in a row. Augmented-MCL recovery then replaced 25% of the particles per
  photo from those wrong peaks, and the filter followed them with a spread under
  100 m. It came back only when retrieval became right again. The U-turns
  themselves were not the cause: VIO steps and roll were normal there.
- **Tempering and recovery helped less here.** In one Swiss run, tempering and
  recovery rescued a filter that the plain version lost. On flight 03, the plain
  filter mostly did not fail, and recovery caused most of the large errors. This
  is the C6 caveat in concrete form: recovery that trusts one confident peak
  becomes a liability when retrieval is confidently wrong several times in a row.
- **The robust variant**, now a row in the notebook, mixes a 1% outlier floor
  into the likelihood (so one frame can lower a hypothesis by at most a factor
  of 100) and caps recovery at 10% of the particles. It cut the large errors but
  raised the median and accepted fewer fixes. A better fix is probably to let
  recovery draw only where retrieval agrees with itself across several frames.

The full GPU configuration (ViT-B, 280 px, 40 m stride, all 768 photos,
refinement on every photo, plus the encoder fine-tuned on Swiss data) has not
been run yet. The notebook runs it by default on Kaggle.

A CPU smoke test of the whole notebook (`UAVLOC_FAST=1`: 2 km Swiss area,
ViT-S, 60 frames, 3 DDP steps on two gloo processes, every 4th VisLoc photo on a
100 m grid) runs end to end in about 8 minutes on 4 cores, including the
UAV-VisLoc section.

## 11. Three more connections, tested (C8–C10)

The UAV-VisLoc run (10d) showed a failure the simulated flight never did:
recovery that trusts one confident retrieval peak. A second round of Lacuna
searches looked for ideas from other fields that address it, or that use what
a GNSS-denied drone has during a flight. Three are tested below.

The numbers come from CPU prototype runs at reduced scale:
- ViT-S/14 at 224 px.
- Flight 03: every 4th photo on an 80 m grid.
- Swiss area: 4 km on a 60 m grid, 240 frames.

[`notebooks/uav_new_connections_kaggle_t4x2.ipynb`](notebooks/uav_new_connections_kaggle_t4x2.ipynb)
runs the full-scale versions on Kaggle (2×T4): UAV-VisLoc flights 03 and 01 and
the Swiss area, each over several seeds. Its CPU smoke test checks that the code
runs end to end (10 minutes on 4 cores). Its numbers are mostly too small to
judge the ideas by. It did, however, give a first look at the second real
flight, 01:
- every second photo;
- camera calibration weak, with 3 of 12 frames aligned;
- two seeds.

On it, both ideas held:
- **C8.** Photos more than 500 m off dropped from 19% with AMCL to 2% with the
  look-elsewhere test. The median got slightly worse, 79 → 85 m.
- **C9.** Retrieval more than 400 m from any label improved from 553 m to
  447 m, against 455 m with true labels. The filter median went from 85 m to
  71 m.

| | Connection | Novelty | Result at reduced scale (CPU) | Result of the full 2×T4 run (11a) |
|---|---|---|---|---|
| C8 | Look-elsewhere-corrected recovery | medium–high | Supported. Photos more than 500 m off: 15% → 0–3% | Supported on flight 03 (21% → 3%). On flight 01 it beats AMCL but not the simpler robust rule. P-values too optimistic |
| C9 | Registration fixes as free labels for in-flight adaptation | medium | Supported. Retrieval at unseen places: 126 → 98 m | Supported on both flights. Flight 03 retrieval 76 → 50 m (true labels 51 m), filter 43 → 34 m |
| C10 | Archive-change-aware likelihood | medium | Premise supported (ρ = +0.42); the weighting itself adds little | Premise supported (ρ = +0.28, p = 1.5×10⁻⁵); weighting has no effect; fusing epochs 46 → 37 m |

### C8. Look-elsewhere-corrected recovery. Novelty: **medium–high**

- **Sources.**
  - The Lacuna hypothesis [*Counting Trials Before Reacquiring: Look-Elsewhere-Corrected Recovery for UAV Trackers*](https://lacuna.tiptreesystems.com/hypothesis/counting-trials-before-reacquiring-look-elsewhere-corrected-recovery-for-uav-dc068424869eadc5).
    It concerns target re-detection in UAV object tracking. It borrows the
    trials factor from the Telescope Array hotspot analysis and frame
    coincidence from multimessenger astronomy. It is untested.
  - It replaces augmented Monte Carlo localization (AMCL; Thrun, Burgard and
    Fox), the recovery step used in section 10.
- **Connection.** Recovery in a map-based filter makes the same decision as
  re-acquisition in a tracker: trust the best-scoring place in a search area.
  The best score in an area grows with the area even when the true place is
  not in it. The trap is bigger for map localization: flight 03's map holds
  about 600 independent 280 m places. The test computes a corrected p-value
  for each frame's peak:
  - the background is every place farther than one crop from the peak, with
    an exponential tail above its 90th percentile;
  - the number of independent places is the window area divided by one
    correlation cell of the similarity map;
  - recovery may only draw on frames that pass.
- **Prior-work check.** Lacuna searches for look-elsewhere, trials-factor and
  extreme-value significance tests in place recognition, loop closure and
  localization returned nothing on point. The closest,
  [Visual Loop Closure Detection Through Deep Graph Consensus (2025)](https://lacuna.tiptreesystems.com/work/visual-loop-closure-detection-through-deep-graph-consensus),
  verifies loop closures by graph consensus, not significance. This rules out
  only what the searches cover.
- **Calibration test (flight 03).** Take windows of the similarity maps that
  exclude the true position, so their best peak is always a false candidate.
  The raw-score and peak-to-sidelobe (PSR) thresholds were matched to the test
  in the 500 m window.

  | Window side | 0.5 km | 1 km | 2 km | 4 km | 7 km |
  |---|---|---|---|---|---|
  | Raw score accepts | 17% | 46% | 79% | 99% | 100% |
  | PSR accepts | 17% | 42% | 74% | 98% | 100% |
  | Look-elsewhere test accepts (α = 0.05) | 17% | 16% | 10% | 4% | 1% |

  The test is somewhat liberal in small windows, but it does not degrade with
  area, which is the property recovery needs. A generalized-Pareto tail fitted
  per frame failed badly (73–95% accepted at α = 0.05). Its fitted tail was
  bounded, every peak fell beyond the endpoint, and every peak looked
  infinitely significant.
- **Ranking test.** Area under the ROC curve for telling right single-frame
  peaks (within 100 m) from wrong ones:

  | Score | Raw score | PSR | Entropy | Look-elsewhere p-value |
  |---|---|---|---|---|
  | AUROC | 0.64 | 0.71 | 0.75 | 0.77 |

- **Filter test (flight 03, four seeds, no refinement).**

  | Recovery rule | Photos > 500 m off | Median per seed |
  |---|---|---|
  | AMCL | 15% | 34–66 m |
  | 1% outlier floor, 10% cap (section 10d) | 2% | 39–78 m |
  | Look-elsewhere test, α = 0.05 | 3% | 34–68 m |
  | Look-elsewhere test, α = 0.01 | 0% | 33–60 m |

  Particles injected per run fell from 47,300 to 9,900 and 2,252. With
  refinement added (one seed), the α = 0.05 filter reached a 29 m median over
  the whole flight.
- **Negative result.** Stacking 3–5 frames along the VIO track before testing,
  the hypothesis's coincidence idea, did worse: 8% of photos more than 500 m
  off. More wrong places passed. Two likely reasons:
  - the averaged map has a smoother background, so its peaks look more
    significant;
  - on a lawnmower survey, a wrong strip parallel to the true one stays
    consistent with the motion.

  The notebook's CPU smoke run (two seeds on a 100 m grid) disagreed: there,
  stacking had the lowest median on flight 03 (44 m) and 1% of photos over
  500 m. Treat stacking as open.
- **Where recovery is not needed.** On the small simulated Swiss flight in the
  smoke run, the plain filter without recovery was best (21 m median, against
  34–44 m for the recovery rules). Gating limits how much recovery can hurt;
  it does not make recovery free.
- **Verdict.** Supported on one real flight at reduced scale, and at full
  scale on flight 03 (11a). The full run also showed two limits: on the
  weakly calibrated flight 01 the test is no better than the simple robust
  rule, and its p-values are too optimistic in absolute terms. Stacking hurt
  again at full scale, so it is dropped. Still needed:
  - a better-calibrated null (a background drawn from the search window, or
    the number of independent places learnt from target-absent windows);
  - more flights;
  - an adaptive-window version that searches near the dead-reckoned position
    and grows the window with time since the last fix, where the trials factor
    matters most.

### C9. Registration fixes as free labels for in-flight adaptation. Novelty: **medium**

- **Sources.**
  - [Tune your Place Recognition: Self-Supervised Domain Calibration via Robust SLAM (2022)](https://lacuna.tiptreesystems.com/work/tune-your-place-recognition-self-supervised-domain/version/art_92639dbf3ee14b078bacff05f216b05d).
    Loop closures that survive robust pose-graph optimization label image
    pairs, and the place-recognition network is fine-tuned on them after a
    scouting run.
  - The dense refinement layer of section 4.
- **Connection.** A map-based drone needs neither a scouting run nor revisits.
  Every fix the dense matcher accepts places a photo on the map to within tens
  of metres, during the same flight. Each accepted fix is a free label from
  photo to map cell, and a small adapter can be trained on them as the flight
  goes on.
- **Prior-work check.** The closest are Tune your Place Recognition (offline,
  needs loop closures) and
  [Online Descriptor Enhancement via Self-Labelling Triplets (2020)](https://lacuna.tiptreesystems.com/work/online-descriptor-enhancement-via-self-labelling-triplets/version/art_571f7b5c1e924001abbe60ecbe1480c7)
  (data association, no map). The searches found no in-flight adaptation of
  drone-to-satellite retrieval from the filter's own registration fixes.
- **Test (flight 03).**
  - **Labels.** The filter with look-elsewhere recovery and dense refinement
    on every third photo accepted 47 fixes: median error 15.7 m, none over
    100 m.
  - **Adapter.** A linear map on the query descriptors, trained with InfoNCE
    against every map cell and refitted every 12 photos on the labels so far.
    Each photo is scored only with labels from earlier photos.

  | Retrieval | Median | Within 100 m | Median, photos > 400 m from any label | Within 100 m, same photos |
  |---|---|---|---|---|
  | Zero-shot | 100 m | 49% | 126 m | 35% |
  | Adapter on fix labels | 76 m | 57% | 98 m | 51% |
  | Adapter on true labels, same photos | 75 m | 58% | – | – |

  - **What did not work.** Mean-offset and ridge-regression adapters did
    nothing (99–105 m). The negatives, all the other map cells, are what
    matter.
  - **In the filter** (three seeds, look-elsewhere recovery, no refinement):
    the median after photo 60 went from 44/50/73 m to 42–45/41–42/60–66 m
    (the range is over four adapter settings), and photos more than 500 m off
    went from 0–3% to 0%.
- **Verdict.** Supported at reduced scale, and at full scale on both real
  flights (11a). Label noise is not the limit: fix labels did as well as true
  labels. The next step is a bigger adapter (LoRA
  on the last blocks) on GPU, and an online loop in which the improved filter
  produces more and better fixes.

### C10. Archive-change-aware likelihood. Novelty: **medium**

- **Sources.**
  - [Belief Roadmaps with Uncertain Landmark Evanescence (2025)](https://lacuna.tiptreesystems.com/work/belief-roadmaps-with-uncertain-landmark-evanescence/version/art_7ddd29f8648f4aa78c8a69d4faddeba5)
    plans with landmarks that may have disappeared.
  - Lifelong localization in changing environments, for example
    [A General Framework for Lifelong Localization and Mapping in Changing Environment (2021)](https://lacuna.tiptreesystems.com/work/a-general-framework-for-lifelong-localization-and-mapping/version/art_cad8b0a0261e492d88a0b58fcf795544),
    mostly with LiDAR.
  - The C3 result of section 10a: failures follow map change.
- **Connection.** A drone can carry an older archive flight of its map and
  measure, before take-off, where the map changed between archive and current.
  Where a place keeps changing, a poor match says little, so its likelihood is
  flattened. The weight runs from 1 for the least-changed half of the places
  down to 0.3 for the most-changed.
- **Prior-work check.** Lacuna found change-aware map management for LiDAR and
  ground robots, but nothing that uses archive orthophoto epochs to weight a
  UAV's retrieval likelihood.
- **Premise test (Swiss area, 2018 imagery against the current map).** Change
  between the 2021 archive and the current map, at the true place, correlates
  with per-frame retrieval error: Spearman ρ = +0.42 (p = 8×10⁻¹²). This is the
  fair version of the staleness signal from 10a, and it works. The drone can
  know before take-off where its map is likely stale. It also answers the open
  C3 question from 10b, at reduced scale. In the notebook's smaller smoke run
  (2 km, 60 frames) the correlation was weaker and not significant
  (ρ = +0.21, p = 0.11), against +0.55 for the true change. The full
  configuration repeats the 4 km, 240-frame setting.
- **Using the archive directly does most of the good.**

  | Retrieval | Median error |
  |---|---|
  | Current map | 60 m |
  | Best of both epochs at each place | 49 m |
  | Mean descriptor of both epochs | 45 m |

- **The weight itself added little.** Filter median over four seeds:
  - current map: 30/22/22/24 m → 29/22/22/23 m;
  - best of both epochs: no change.
- **Verdict.** The premise is supported, at full scale too (11a); the
  likelihood weighting is not, or is too small to matter here. In practice: carry the archive epochs and fuse
  their descriptors, and use the change map for route planning (C3), not in
  the likelihood.

### 11a. Full-scale run on Kaggle (2×T4)

The connections notebook ran end to end on Kaggle with two T4 GPUs and no
errors:
- ViT-B/14 at 280 px;
- 4,000 particles, four seeds;
- dense refinement on every second photo;
- UAV-VisLoc flights 03 and 01, every photo on a 40 m grid;
- the Swiss area (4 km, 240 frames, three epochs).

**Data.**

| Dataset | Photos | Map | Camera calibration | Single-frame retrieval median | Within 100 m |
|---|---|---|---|---|---|
| Flight 03 (Taizhou) | 768 over 74 km | 8.9 × 7.2 km, 37,410 crops | 18 of 24 frames aligned, FOV 52.8° | 76 m | 58% |
| Flight 01 (Changjiang) | 817 over 66 km | 2.5 × 8.0 km, 10,944 crops | 8 of 24 frames aligned, FOV 49.3° | 300 m | 29% |
| Swiss (simulated flight) | 240 | 4 × 4 km, 8,649 crops | – | 46 m | 79% |

Flight 01 is the hard case: its calibration is weak and its retrieval is
four times worse than flight 03's. Its results are reported separately.

**C8, calibration.** Share of target-absent windows whose peak passes at
α = 0.05. The raw and PSR thresholds are matched to the test in the 500 m
window.

| Window side | 0.5 km | 1 km | 2 km | 4 km | 8 km |
|---|---|---|---|---|---|
| Flight 03: raw score | 31% | 60% | 87% | 100% | 100% |
| Flight 03: look-elsewhere | 31% | 28% | 30% | 21% | 9% |
| Flight 01: raw score | 30% | 55% | 86% | 99% | 100% |
| Flight 01: look-elsewhere | 30% | 28% | 25% | 19% | 12% |
| Swiss: raw score | 41% | 78% | 100% | 100% | – |
| Swiss: look-elsewhere | 41% | 52% | 58% | 28% | – |

The correction does what recovery needs most: its false-acceptance rate does
not grow with the search area, while raw scores reach 100%. In absolute terms
it is too liberal. At α = 0.05 a false peak should pass about 5% of the time,
and it passes 9–58%. The CPU prototype (17% falling to 1%) looked better.
The likely causes are the whole-map background, which is a poor null for a
window, and the count of independent places. Among peaks that pass, 18% are
wrong on flight 03 and 53% on flight 01.

**C8, ranking.** AUROC for telling right single-frame peaks (within 100 m)
from wrong ones:

| Dataset | Raw | PSR | Entropy | Look-elsewhere |
|---|---|---|---|---|
| Flight 03 | 0.67 | 0.78 | 0.83 | 0.82 |
| Flight 01 | 0.74 | 0.64 | 0.73 | 0.73 |
| Swiss | 0.73 | 0.72 | 0.84 | 0.79 |

At full scale the p-value ranks about as well as the posterior entropy, not
better.

**C8, filter.** Four seeds, no refinement; error after the first 10% of
frames.

| Recovery rule | Flight 03: median | p90 | > 500 m | Flight 01: median | p90 | > 500 m | Swiss: median | > 500 m |
|---|---|---|---|---|---|---|---|---|
| None | 263 m | 795 m | 28% | 219 m | 705 m | 22% | 1962 m | 100% |
| AMCL | 44 m | 1743 m | 21% | 101 m | 1556 m | 29% | 21 m | 0% |
| Robust (1% floor, 10% cap) | 56 m | 1496 m | 18% | 89 m | 849 m | 18% | 19 m | 0% |
| Look-elsewhere, α = 0.05 | **43 m** | **153 m** | **3%** | 89 m | 944 m | 20% | 21 m | 0% |
| Look-elsewhere, α = 0.01 | 53 m | 217 m | 3% | 128 m | 668 m | 16% | 19 m | 0% |
| Stacked ×3, then look-elsewhere | 47 m | 1042 m | 14% | 85 m | 1097 m | 21% | 20 m | 0% |

- **Flight 03:** a clear win. The look-elsewhere rule removes almost all large
  jumps (p90 1743 m → 153 m) at no cost to the median, and injects about a
  third as many particles as AMCL.
- **Flight 01:** it beats AMCL but not the simpler robust rule. With retrieval
  this weak, too many wrong peaks pass.
- **Swiss:** every recovery rule works; there is nothing to fix.
- **Stacking:** worse than the plain test on flight 03 (14% against 3%). Two of
  three runs now say it hurts, so it is dropped.

**C9.** Pass 1 (look-elsewhere recovery plus refinement) accepted 287 fixes on
flight 03 (median error 12.6 m, none over 100 m) and 87 on flight 01
(19.3 m, none over 100 m).

| Retrieval | Flight 03: median | Within 100 m | Far photos: median | Flight 01: median | Within 100 m | Far photos: median |
|---|---|---|---|---|---|---|
| Zero-shot | 76 m | 57% | 1710 m | 314 m | 28% | 592 m |
| Adapter on fix labels | **50 m** | **74%** | 850 m | **168 m** | **41%** | 480 m |
| Adapter on true labels | 51 m | 73% | 1084 m | 163 m | 41% | 541 m |

"Far" photos are more than 400 m from every labelled photo: 24 on flight 03,
so its far-photo numbers are mostly noise, and 217 on flight 01.

| Filter (look-elsewhere recovery, four seeds) | Flight 03: median | p90 | > 500 m | Flight 01: median | p90 | > 500 m |
|---|---|---|---|---|---|---|
| Zero-shot retrieval | 43 m | 153 m | 3% | 89 m | 944 m | 20% |
| Adapted retrieval (fix labels) | **34 m** | **75 m** | **0%** | **67 m** | 869 m | 16% |

C9 is the strongest result of the three. Fix labels are as good as true
labels on both flights, and the adapter improves the filter on both.

**C10.** Swiss area, 2018 imagery against the current map.
- **Premise.** Change between the 2021 archive and the current map at the true
  place correlates with retrieval error: Spearman ρ = +0.28 (p = 1.5×10⁻⁵).
  The true change, which a drone cannot know, gives +0.41.
- **Retrieval.**

  | Map | Median | Within 50 m | Within 100 m |
  |---|---|---|---|
  | Current map | 46 m | 55% | 79% |
  | Best of current and 2021 at each place | 41 m | 62% | 85% |
  | Mean descriptor of current and 2021 | **37 m** | **69%** | **91%** |

- **Filter, with and without the change weight** (four seeds, look-elsewhere
  recovery): current map 21 → 20 m, best of both epochs 18 → 18 m, mean of
  both epochs 17 → 17 m. The weight has no effect; fusing the epochs takes the
  filter from 21 m to 17 m.

**Changes after this run.**
- The notebook's verdicts are stricter:
  - C8 counts as supported only if the look-elsewhere rule also has fewer large
    jumps than the robust rule;
  - its calibration counts only if target-absent windows pass at most 2α;
  - C9 flags far-photo results based on fewer than 50 photos.
  The run above had called C8 on flight 01 and all three calibrations
  "supported".
- **Recommended pipeline from these results:** look-elsewhere recovery at
  α = 0.05, the C9 adapter trained on the filter's own fixes, and map
  descriptors averaged over the archive epochs. The change weight and frame
  stacking are dropped.

### 11b. How the full run compares with the current state of the art

The fairest comparison is
[ContinuLoc (NeurIPS 2026)](https://lacuna.tiptreesystems.com/work/continuloc-continuous-pose-inference-over-neural-fields).
Its "Taizhou03" scene is UAV-VisLoc flight 03, the flight used here.

Its protocol differs from ours in four ways (from the full text, Table 3,
Table 4 and Appendix Table 8):
- **Training on the flight.** It trains its encoder (DINOv2 with adapters and
  SALAD) on 80% of flight 03's own photos, with ground truth. The "cross-area"
  split trains on the first 80% of the trajectory and tests on the last 20%.
- **Single frames.** Every photo is localized on its own, with no motion
  model, over about 150 test photos.
- **Heading and scale.** It estimates heading and scale as well as position.
  Our runs take heading from the drone's yaw (`Phi1`) and altitude from its
  log.
- **Metric.** It reports recall within 100 m, plus the median error over the
  photos that succeed.

| Flight 03 | Labels from flight 03 | Sequence | Within 100 m | Median error |
|---|---|---|---|---|
| ContinuLoc's discrete retrieval baselines (DenseUAV, QDFL, NetVLAD, SALAD, SeLaVPR) | 80% of the flight | no | 29–32% | 72–75 m (successes only) |
| **ContinuLoc**, same-area / cross-area | 80% of the flight | no | **91.3% / 87.3%** | 31 / 36 m (successes only) |
| ContinuLoc + GIM refinement | 80% of the flight | no | **99.3%** | – |
| Ours: zero-shot retrieval (DINOv2 ViT-B, whitened) | none | no | 57% | 76 m (all photos) |
| Ours: retrieval + C9 adapter on the filter's own fixes | none (self-labelled) | no | 74% | 50 m (all photos) |
| Ours: particle filter + look-elsewhere recovery + C9 adapter | none (self-labelled) | yes, simulated VIO | over 90% (p90 is 75 m) | **34 m** (all photos) |
| Ours: pass 1 with dense refinement | none | yes, simulated VIO | – | 20 m; accepted fixes 12.6 m |

What this says:
- **Coarse localization is on par.** Staying within 100 m over the whole
  flight from a cold start, the filter matches ContinuLoc's single-frame recall
  without any ground truth from the flight. It owes this to things ContinuLoc
  does not use: a sequence, VIO, and a known heading. Our VIO is simulated from
  the true track with 2–4% scale bias and gyro drift, which is kinder than a
  real VIO over farmland.
- **Single-frame retrieval is behind but competitive for zero-shot.** 57%
  zero-shot and 74% self-adapted, against 87–91% for an encoder trained on the
  same flight. We beat ContinuLoc's discrete baselines (29–32%), but they
  must also search heading, so part of the gap is that we are given it.
- **Fine accuracy is the gap** (closed by C15 in section 12). ContinuLoc with GIM reaches 99% within 100 m.
  [OrthoTrack (2026)](https://lacuna.tiptreesystems.com/work/orthotrack-continuous-6-dof-uav-trajectory-estimation)
  reports 1.51 m trajectory error on real UAVScenes flights and 0.67 m on
  MovingDrone, and [SkyReg (2026)](https://lacuna.tiptreesystems.com/work/pixel-wise-geo-registration-of-drone-and-satellite)
  21–45 m mean per-pair error. Both are different data and settings:
  OrthoTrack uses an orthophoto plus a surface model at low altitude. Our
  dense fixes are 12.6 m on flight 03 (4.3 m on the Swiss data). The
  refinement layer, not the filter, is what to upgrade: GIM or RoMa matching,
  and PnP against a DSM where one exists.
- **Flight 01 is not at the state of the art.** Its filter median is 67 m and
  16% of its photos are more than 500 m off. ContinuLoc's main paper does not
  report this scene (Changjiang-20), so there is no direct comparison.
- **Other UAV-VisLoc numbers use other protocols.** GeoLIFT (9a) reports
  14.6–16.7% within 100 m and a 2.6–3.3 km median for single frames. It must
  search a much larger area, so its numbers cannot be set beside ours.
- **What is new here.** None of these systems adapts during the flight
  without labels (C9), or gates recovery by significance (C8). Both plug into
  a ContinuLoc-style system: its compatibility landscape is the similarity
  map that C8 tests, and its encoder could take the C9 adapter.

Caveats: one run, one flight with good calibration, simulated VIO, and test
photos that differ from ContinuLoc's 20% split. A like-for-like test would run
our filter on ContinuLoc's test split with a real or replayed VIO.

## 12. Five more connections (C11–C15), every photo of flight 03 within 100 m, and a second flight

Section 11b left two gaps against the state of the art. The recovery gate's
p-values were too optimistic, and fine accuracy was far behind: our dense fixes
were 12.6 m off, and ContinuLoc with GIM refinement put 99.3% of single photos
within 100 m. A seventh round of Lacuna searches (43 calls, search log below)
looked for ideas that address both, or that use what the drone already has
during a flight. Five were tested on CPU. The paper in
[`paper/main.pdf`](paper/main.pdf) has the full method and results.

| | Connection | Source of the idea | Result |
|---|---|---|---|
| C11 | Random-field-theory peak significance (Euler characteristic of excursion sets) | Neuroimaging (Worsley 1996); multi-dimensional look-elsewhere (Vitells and Gross 2011) | **Negative.** Similarity maps are not Gaussian fields. Badly liberal on raw z-scores; after a marginal transform only 1–3% of right peaks pass |
| C12 | Conformal self-calibration of the recovery gate, from the filter's own fixes | Split-conformal inference (Vovk; Angelopoulos and Bates) | **Supported.** False acceptance near nominal at every window size (1.3–8.1% at α = 0.05, against C8's 20% → 2%). In the filter at α = 0.10: median 60 → 54 m, p90 155 → 130 m, photos more than 500 m off 3% → 1% |
| C13 | The filter's own track as labels for the in-flight adapter, with no dense matcher | Robust-back-end-tuned place recognition (Lajoie and Beltrame 2022) | **Supported.** 187 labels (14% wrong) beat 47 fix labels and 47 true labels: retrieval median 66 m against 76 m and 75 m |
| C14 | The adapter's contrastive loss also smooths the landscape the gate tests | ContinuLoc's observation that the loss shapes the compatibility landscape | **Supported.** Right peaks 46% → 52%, AUROC of the gate 0.790 → 0.812, right peaks passing 44% → 51%, gate calibration unchanged |
| C15 | Verified registration and verified recovery, with an acceptance threshold set at known-wrong places, and a photo-to-photo fallback for photos the map cannot verify | The C12 idea (calibrate on known-wrong places) applied to geometric verification; GIM top-5 refinement in ContinuLoc | **Supported.** Every photo within 100 m on both of our stand-ins for ContinuLoc's test sets, single photo and in the filter (below). On flight 04, with the same settings: 100% and 82.4% single photo, 99.9% in the filter |

### C15. Verified registration and verified recovery. Novelty: **low–medium**

Verifying retrieval candidates by local feature matching is standard:
ContinuLoc refines its top five with GIM, and AirLock+ (WACV 2026) registers
with RoMa. What is new here is how acceptance is decided, and that the filter
re-localizes only at verified places.

- **Attitude-aware orthorectification.** Each photo is projected onto flat
  ground with its logged heading, pitch, roll and height, north-up, centred on
  the camera's nadir, at the map's resolution. UAV-VisLoc logs two attitude
  angles (`Omega`, `Kappa`) without saying which is pitch. Camera calibration
  picks the assignment: pitch = `Kappa`, roll = −`Omega` cut the calibration
  residual from 10.5 m to 7.6 m. Each of the other seven
  assignments was worse than ignoring attitude.
- **Registration.** SuperPoint + LightGlue (via `transformers`) on an
  832 × 832 canvas at about 1 m per pixel, then a RANSAC similarity transform.
  EfficientLoFTR found five times fewer inliers and took three times longer on
  CPU.
- **A null-calibrated threshold, per search radius.** 96
  registrations at places 600–1500 m from the truth never gave a valid
  transform with even 8 inliers at ±150 m or ±280 m, so the threshold there is
  the floor of 40 inliers. At ±200 m, 1 of 96 did, with
  22 inliers, so every search wider than ±150 m uses
  44. That window still held part of the true place, as section
  13c shows. Right places give a median of 244. On
  61 held-out photos, 59 registered, with errors against the
  logged GPS of 5.1 m median, 12.0 m at the 90th percentile and
  15.4 m at most.
- **In the filter.**
  - Every photo whose particle spread is below 250 m is registered around the
    estimate. An accepted fix is fused with 8 m standard deviation.
  - When the filter is lost, the top five retrieval peaks are registered in
    turn. A verified one re-seeds half the particles. The cold start is just
    the first lost frame.
  - Each particle also carries the VIO's heading drift and scale error.
    Without that, the simulated gyro drift (about 10° after 400 photos) biased
    the prediction by more than the registration error.
  - Two safeguards came from a failure of the first drift-tracking run. C8-gated
    AMCL runs only when the filter is lost (no fix for 10 photos, or spread
    of 250 m or more). A verified fix far from the estimate (more than
    max(25 m, 3σ)) re-seeds half the particles around it (re-anchoring).
- **Single photos.**
  - The top five retrieval peaks are verified, first with a ±200 m search,
    then with ±280 m for photos the first pass cannot verify. A verified
    result is refined with a ±100 m search.
  - The retrieval adapter is trained on the filter's fixes on training photos,
    so the protocol uses no ground truth.
  - Query descriptors use the calibrated camera and logged attitude, averaged
    over three crop sides (V2). V2 was chosen by five-fold cross-validation on
    those self-labels.
  - We first saw the retrieval problem on the test photos. The choice was
    therefore made again without them, and the same variant won on both
    splits: top-1 within 100 m 72.6% → 77.6% and
    76.1% → 80.5%.
  - **Photo-to-photo fallback.** Photos that no map candidate verifies show
    harvested fields, new buildings or water. They are registered instead to
    the five most similar training photos, taken the same day, and placed
    through the training photo's self-label. Wrong pairs of labelled photos
    (labels at least 1 km apart) reach at most 8 inliers,
    so the threshold is 40. Unlabelled training photos are first labelled the
    same way (label propagation). We added label propagation after seeing the
    last two same-area misses, and say so. A dense DINOv2 patch matcher did
    not work as a fallback: 0 of 20 such photos verified.

**Results on flight 03 (CPU: ViT-S retrieval on an 80 m grid, 2,000
particles, every photo, errors against the raw logged GPS).**

| | Photos | Within 100 m | Within 25 m | Within 10 m | Median | Largest |
|---|---|---|---|---|---|---|
| C15 in the filter, cold start, 4 seeds | all 768 per seed | **100%** | 99.9% | 80.6% | **5.9 m** | 32.8 m |
| ablation: drift tracking, AMCL on every photo without a fix (seed 0) | all 768 | 99.5% | 98.6% | 79.0% | 6.1 m | 448.9 m |
| ablation: no drift tracking (seed 0) | all 768 | 100% | 95.1% | 62.6% | 7.8 m | 65.9 m |
| C15 single photo, same-area, map stage only (V2, cascade) | 154 | 96.8% | 90.3% | 74.7% | 6.1 m | |
| C15 single photo, same-area, + photo-to-photo fallback | 154 | **100%** | 99.4% | 79.2% | **5.7 m** | |
| C15 single photo, cross-area (fallback changes nothing) | 154 | **100%** | 98.1% | 85.7% | **4.5 m** | |

In the filter, verified recovery found the right place on the first photo in
every seed. After that the filter never lost lock, with a fix on about
93% of the photos. Drift tracking alone (seed 0) once followed
an AMCL injection at a wrong peak 435 m away for four photos; the two
safeguards removed that (4 re-anchorings in
4 seeds). Replaying one run's fixes through the filter
alone showed what drift tracking does: median 12.6 →
5.9 m and p90 139.4 → 12.9 m.

### 12a. Against the state of the art on flights 03 and 04

| Flight 03 ("Taizhou03") | Labels from the flight | Sequence | Same-area within 100 m | Median@Success | Cross-area within 100 m | Median@Success |
|---|---|---|---|---|---|---|
| Retrieval baselines (DenseUAV, QDFL, NetVLAD, SALAD, SeLaVPR), from ContinuLoc's paper | 80%, ground truth | no | 28.9–32.2% | 72.0–75.3 m | 22.7–30.2% | 60.8–69.6 m |
| ContinuLoc (NeurIPS 2026) | 80%, ground truth | no | 91.28% | 30.98 m | 87.33% | 36.30 m |
| ContinuLoc + GIM on its top 5 | 80%, ground truth | no | 99.33% | – | 98.00% | – |
| C15, single photo, top 5 verified (map only) | self-labelled | no | 96.8% | 5.7 m | 100% | 4.5 m |
| **C15, single photo, + photo-to-photo fallback** | self-labelled | no | **100%** | **5.7 m** | **100%** | **4.5 m** |
| **C15 in the filter** | none | yes (simulated VIO) | **100%** | **5.7 m** | **100%** | **5.2 m** |

**Verdict.**
- **Recall.** On our stand-ins for both of ContinuLoc's test sets, C15 puts
  every photo within 100 m: as single photos (with the photo-to-photo
  fallback) and in the filter. ContinuLoc with GIM reaches 99.33% (same-area)
  and 98.00% (cross-area).
- **That gap is noise.** On about 150 photos, one photo is 0.7 points.
- **Accuracy was read as the clear gain; that comparison is withdrawn.** The positions
  released with ContinuLoc are off by 14 and 22 m in the median on the two splits
  ([`continuloc_check.md`](continuloc_check.md)), so its medians are not comparable with ours.
  - Single photos: Median@Success of 5.7 m and
    4.5 m.
  - Filter: 5.7 m and 5.2 m.
  - ContinuLoc without GIM: 30.98 m and 36.30 m. It reports no median after
    GIM.
- **No ground truth, modest hardware.** C15 uses no ground truth from the
  flight beyond the 24 calibration photos, and runs on four CPU cores.
- **A second flight (12a-2).** On Taizhou04, run with the flight-03
  settings, C15 beats ContinuLoc with GIM clearly on the same-area split
  (100% against 88.03%; 99.3% in an independent GPU re-run). It ties it on
  cross-area single photos (82.4%, and 79.7% in the re-run, against 81.12%).
  In the filter it keeps every photo of both test sets within 100 m. About a tenth of
  ContinuLoc's released test positions of this flight are more than 100 m off, which may
  have lowered its numbers, so the gain is one over the published numbers only.
- **Flight 03 is a development set (12a-3).** Several parts of C15 were
  added after inspecting its test results. As first frozen, the design
  reaches 94.8% and 97.4% on single photos, below or
  level with ContinuLoc with GIM, and 92.3% in the filter. The
  flight 04 results, run once with the design frozen, are the fair measure.
- **What this does not show.** It does not show that C15 beats ContinuLoc in
  general:
  - the test photos in these tables are not the same (the released ones are scored in
    [`continuloc_check.md`](continuloc_check.md) and C33);
  - we are given heading and attitude, which ContinuLoc must search;
  - the same-area split rewards any method that sees the training photos;
  - on Taizhou04's cross-area split, single photos only tie ContinuLoc with GIM;
  - on ContinuLoc's Zurich and Zuchwil areas (C34) it is the zero-shot system that was run, not C15.

### 12a-2. Second flight: ContinuLoc's Taizhou04 (UAV-VisLoc flight 04)

Flight 04 was run last, with every setting fixed on flight 03. Only the camera
calibration (23 of 24 photos registered) and the wrong-place
null studies were redone. Its null is less clean than flight 03's: wrong places
reached 35 inliers at ±200 m and 80 at ±280 m,
so the thresholds rise to 70 and 160. On held-out
photos, 57 of 61 registered, with a median error of
10.0 m. The test sets are every 5th photo and the last 20%
(148 photos each).

| Flight 04 ("Taizhou04") | Labels from the flight | Sequence | Same-area within 100 m | Median@Success | Cross-area within 100 m | Median@Success |
|---|---|---|---|---|---|---|
| Retrieval baselines, from ContinuLoc's paper | 80%, ground truth | no | 14–20% | – | 12.5–16.8% | – |
| ContinuLoc | 80%, ground truth | no | 83.10% | 48.53 m | 58.04% | 41.65 m |
| ContinuLoc + GIM on its top 5 | 80%, ground truth | no | 88.03% | – | 81.12% | – |
| C15, single photo, top 5 verified (map only) | self-labelled | no | 93.2% | 10.4 m | 80.4% | 10.3 m |
| **C15, single photo, + photo-to-photo fallback** | self-labelled | no | **100%** | **10.4 m** | **82.4%** | **10.2 m** |
| **C15 in the filter (one seed)** | none | yes (simulated VIO) | **100%** | **8.9 m** | **100%** | **8.9 m** |

- **Same-area: a clear win.** Single photos reach 100%,
  against 88.03% for ContinuLoc with GIM. The gap is 12 points, about 18
  photos, well outside sampling noise. The fallback recovered all
  13 photos that the map could not verify.
- **Cross-area, single photo: a tie.** 82.4% against 81.12%
  with GIM, a difference of about two photos. That is 24 points above
  ContinuLoc without GIM (58.04%).
  - Retrieval is the bottleneck here: top-1 puts only 47.3%
    within 100 m.
  - The fallback recovered only 5 of 35
    unverified photos, because the last fifth of the flight overlaps little
    with the training photos.
- **In the filter, nothing is lost.** 99.9% of all 738 photos are
  within 100 m, with a median of 8.9 m. The only miss is photo 0,
  before the first fix. Both stand-in test sets are at 100%.
- **Accuracy.** Median@Success is 10.4 m and
  10.2 m, against 48.53 m and 41.65 m for ContinuLoc without
  GIM. ContinuLoc reports no median after GIM.
- **Independent re-run (Kaggle, 2×T4).** The verification notebook re-ran
  flight 04 from a clean checkout:
  - The filter reproduced: 99.9% within 100 m, median 9.3 m.
  - The leakage test passed again.
  - Single photos moved to 99.3% (same-area) and 79.7% (cross-area).

  GPU arithmetic shifted the automatic steps: 22 calibration photos instead of
  23, and wrong-place maxima of 37 and 76 inliers instead of 35 and 80. The
  thresholds moved from 70 and 160 to 74 and 152, and a few borderline photos
  flipped. The same-area gain is clear in both runs (+11 points, against a
  2-standard-error band of about 6). On cross-area there is no winner: our
  recall falls on both sides of ContinuLoc's 81.12%. The run is in
  `notebooks/runs/`.
- **Other areas (C34, 2026-12-24).** ContinuLoc's other two areas, Zurich and Zuchwil, became public in
  December 2026. The zero-shot system (C25 and C27, image and map only, every length halved for their small
  footprints) was registered and run on all 1,056 entries of the two test sets. Within 50 m, after two passes: Zurich 97.1% and 100%,
  Zuchwil 81.3% and 86.2% (same-, cross-area), against 91.60%, 89.12%, 81.31% and 60.69% for ContinuLoc with GIM, which is
  trained on the same flights. 743 photos are accepted, none of them wrong. The second pass uses the other photos of the flight; with one pass
  the shares are 84.9%, 99.6%, 53.3% and 42.4%, behind ContinuLoc with GIM on three of the four sets. All five
  hypotheses hold ([`prereg_c34.md`](prereg_c34.md)).

### 12a-3. Flight 03 is a development set: the design as first frozen

Four parts of C15 were added after inspecting flight 03 test results:
- the ±280 m second pass and the ±100 m refinement for single photos;
- the V2 query descriptor (its choice was then repeated by cross-validation
  on training photos only);
- the photo-to-photo fallback and its label propagation;
- drift tracking, AMCL only when lost, and re-anchoring in the filter.

The flight 03 numbers above are therefore optimistic. Rerunning the design as
first frozen, before these changes, shows how much they bought:

| Flight 03 | Frozen design | Final design | ContinuLoc + GIM |
|---|---|---|---|
| Single photo, same-area, within 100 m | 94.8% (8 misses) | 100% | 99.33% |
| Single photo, cross-area, within 100 m | 97.4% (4 misses) | 100% | 98.00% |
| Filter, all photos, 4 seeds | 92.3%, median 12.4 m | 100%, median 5.9 m | – |
| Filter, last 20% | 72.4% | 100% | – |

- **The frozen design would not have beaten ContinuLoc with GIM** on flight
  03. It is about seven photos below on same-area and level on cross-area.
  It is still well above ContinuLoc without GIM (91.28% and 87.33%).
- **The filter failures were real.**
  - Seeds 0 and 1 miss only photos 277–279, a wrong retrieval peak.
  - Seeds 2 and 3 stay 100–420 m off for long stretches. Accurate fixes
    existed there (all within 22 m), but the particle cloud had collapsed at
    the wrong place and ignored them. Re-anchoring removes exactly this.
- **The fair test is flight 04.** It was run once, with the final design
  frozen. There the filter keeps 737 of 738 photos within 100 m, and single
  photos reach 100% and 82.4%.

How far to trust this:
- **In our favour:**
  - Heading comes from the logged yaw (with a calibrated offset), and
    orthorectification uses the logged pitch, roll and height. ContinuLoc
    searches heading and scale. Its distance-only recall is what we compare.
  - The filter row also uses a sequence and VIO, and our VIO is simulated.
  - Camera calibration uses 24 photos with known positions.
- **Against us:**
  - ContinuLoc trains on 80% of the flight with ground truth. Our
    single-photo adapter uses self-labels, and the filter uses no labels.
  - We measure against the raw logged GPS. ContinuLoc re-registers its ground
    truth with GIM, which removes GPS, timing and attitude noise. Our held-out
    registrations sit at 5.1 m median against that noisy truth.
- **Neither:**
  - Our test sets are stand-ins of the same size (every 5th photo; the last
    20%), not ContinuLoc's photos.
  - Everything ran on four CPU cores, about 2 s per registration.
  - One run per seed.
- **The same-area split is easy for anything that sees the training
  photos.** Consecutive photos are 95 m apart and each covers about 480 m, so
  every same-area test photo overlaps several training photos. The fallback
  relies on exactly this. The cross-area split and the filter say more about a
  new flight.
- **Not run:**
  - The full-scale GPU configuration of C15. The notebook below is only
    smoke-tested on CPU.
  - A real VIO.
  - A permissively licensed matcher. SuperPoint's weights are for
    non-commercial use.

**Flight 01** (weakly calibrated). Camera calibration registered 12 of 24
photos. On held-out photos, 30 of 66 registered, with a
median error of 13.7 m.
- **Result (one seed).** 96.5% of the 817 photos are within 100 m,
  with a median of 17.7 m and a p90 of 64.7 m.
- **Fixes and failures.** Local registration fixes only 41% of the photos,
  the first at photo 9. The 29 photos beyond 100 m fall in five short
  stretches, and six are more than 500 m off.
- **Against earlier versions.** The best earlier filter had a 67 m median,
  with 16% of photos more than 500 m off.
- **No published comparison.** ContinuLoc does not report this flight.
- **Weaker than flight 03.** The accuracy is three times worse, and only one
  seed was run.

### 12b. Files

- [`paper/main.pdf`](paper/main.pdf) and its sources. The C15 tables and
  figures are generated from [`paper/data/v2_results.json`](paper/data/v2_results.json)
  by `paper/figures/make_v2_tables.py` and `paper/figures/make_v2_figures.py`.
- [`notebooks/uav_c15_verify_kaggle.ipynb`](notebooks/uav_c15_verify_kaggle.ipynb):
  independent verification on Kaggle (2×T4). It re-runs the exact prototype
  scripts from a clean checkout and compares every headline number with the
  paper, with tolerances.
  - `quick` mode (about 1.5–3 h): held-out flight 04 and the leakage test.
  - `full` mode (about 5–8 h): also flight 03, final and frozen designs.
  - The leakage test replaces every photo's GPS position with a wrong one and
    checks that no single-photo decision changes.
- [`notebooks/uav_v2_verified_kaggle_t4x2.ipynb`](notebooks/uav_v2_verified_kaggle_t4x2.ipynb):
  C15 at full scale on Kaggle (2×T4, ViT-B on a 40 m grid, 4,000 particles,
  four seeds, flights 03 and 01), with the null study, the held-out precision,
  the sequential runs, the single-photo protocol and the ContinuLoc table.
  It includes the photo-to-photo fallback with label propagation. It has only
  been smoke-tested on CPU, not run at full scale.
- [`prototypes/`](prototypes/): the CPU scripts behind every C11–C15 number
  (`proto/p_v2.py` for the filter, `proto/p_v2_single.py` and `proto/p_d2d.py`
  for single photos, `proto/p_null.py` for the null studies), with a README
  giving the order of the runs.

---

## 13. C16: a pre-registered improvement to single-photo verification

The request was a better method that does not fit the test set. So C16 was
**pre-registered**: [`prereg_c16.md`](prereg_c16.md) fixed the method, the
rules that set every parameter, the flights, the metrics and the decision rule,
and was committed before any C16 run. Three amendments followed, each with its
reason, all before any development data existed. The evaluation then ran
once, and everything below is reported as it came out.

### 13a. What changed

C15 accepts a registration with at least `max(40, 2 × the largest inlier
count at 96 wrong places)` inliers. C16 keeps everything else and changes
three things:

- **Gate.** The rotation and scale gate is calibrated on registrations of
  training photos near their self-labels (no ground truth). On flight 04 it is
  ±9.4° and 0.974–1.025, against ±15° and
  0.85–1.18 in C15.
- **Threshold.** It comes from a tail model of a null made of **look-alike**
  wrong places: the best retrieval peaks at least r + 600 m from the
  self-label. The budget is 1% per photo.
- **Candidates.** 10 per pass instead of 5.

### 13b. Development (no ground truth, no test photos)

- **Map null.** None of 480 look-alike wrong-place registrations on
  flight 04, and none of 480 on flight 01, passed the gate.
- **Thresholds.** With no tail to fit, the pre-registered fallback set the map
  thresholds at **40**.
- **Fallback (photo-to-photo).** The thresholds are 30 (flight
  04) and 39 (flight 01).

### 13c. A flaw in C15's null, found after freezing

C15's wrong windows start only 400 m beyond the search radius, but a photo
covers 480 m. So 13–29 of each 96 windows still
contained part of the true place.

- **Every pass came from such a window.** All 6 registrations
  that passed C15's null studies (flights 01, 03 and 04) lay in windows
  holding 20–32% of the true footprint.
- **No clear window ever passed.** No window clear of the true place produced
  a single gated inlier.
- **Consequence.** C15's thresholds of 70 and 160 on flight 04 were set by
  partial true matches. These are the numbers that moved in the GPU re-run.
  They made C15 stricter, not less safe.

### 13d. Results (single photos, final, one run)

| flight, split | C15 <100 m | C16 <100 m | C16-only / C15-only | McNemar p | verdict |
|---|---|---|---|---|---|
| 01 same-area (blind) | 74.2% | 74.8% | 1 / 0 | 1 | no detectable difference |
| 01 cross-area (blind) | 56.7% | 60.4% | 6 / 0 | 0.031 | C16 better |
| 04 same-area | 100.0% | 100.0% | 0 / 0 | 1 | no detectable difference |
| 04 cross-area | 82.4% | 89.9% | 11 / 0 | 0.001 | C16 better |

- **Adopted.** Neither system made a false accept. C16 is better on both
  cross-area splits and no different on the same-area splits, so it is
  adopted under the pre-registered rule.
- **Against ContinuLoc with GIM (flight 04, cross-area).** C16 is
  +8.7 points above 81.12%, against a two-standard-error
  margin of 8.2. That is a clear gain by our rule, but by
  less than one photo beyond the margin. Flight 04 was not blind for C16, and
  there has been no independent re-run.
- **Same-area.** Still 100.0%, against 88.03%.
- **Qualifications.**
  - Four comparisons were made without a multiplicity correction. Under a
    Bonferroni correction, the blind flight 01 gain (p = 0.031)
    would not count.
  - C16 makes 1.2–1.9 times as many map registrations.
  - Flight 01 stays hard for both systems: weak camera calibration, and only
    a third to two fifths of its photos verify.

### 13e. What did the work (exploratory, uses ground truth on test photos)

- **The longer candidate list did most of it.** Of the 18 photos only
  C16 placed within 100 m:
  - 14 were accepted at candidate ranks 6–10;
  - 2 were accepted with 40 inliers, below C15's inflated 70;
  - 2 came through the fallback.
- **The gate and the tail model did not matter.** The tighter gate blocked
  one registration in the whole evaluation, a correct one. The tail model was
  never fitted for registrations to the map (only for the photo-to-photo
  fallback, which had 35 and 8 wrong matches to fit).
- **Separation is very large.** Of 5,392 map registrations,
  4,788 did not end within 100 m of the truth. None of these had more
  than 8 inliers; every accepted registration has at least 40.
- **Next step (needs its own pre-registration on a new flight).** Photos C16
  still misses often register at the right place with 9–39 inliers:
  22, 13, 3 and
  8 photos (01 same and cross, 04 same and cross). A
  lower threshold could recover them. We saw this on test photos, so choosing
  it now would be fitting the test set.

### 13f. Files

- **Pre-registration.** [`prereg_c16.md`](prereg_c16.md).
- **Scripts** (in [`prototypes/proto/`](prototypes/proto/)):
  - `c16.py` (acceptance rule);
  - `p_c16_dev.py` (development data);
  - `c16_freeze.py` (rules to parameters);
  - `p_c16_single.py` and `p_c16_d2d.py` (evaluation);
  - `qK.sh` (the run);
  - `c16_compare.py` (pre-registered comparison);
  - `c16_explore.py` and `c15_null_overlap.py` (post-hoc analyses).
- **Outputs.** [`prototypes/proto/c16/`](prototypes/proto/c16/), including
  per-photo results and every registration's log.
- **Paper.** Sections 4.6 and 6.6, Table 8.

## 14. C17: heading search instead of the logged yaw (pre-registered)

Every system up to C16 warps the test photo with its **logged yaw**. That is a
strong help: the search is over position only, while ContinuLoc searches
heading too. Yaw is also the angle most likely to be wrong when GNSS is
jammed, because magnetometers are easily disturbed. C17 asks what the
single-photo results are worth without it. Like C16 it was **pre-registered**:
[`prereg_c17.md`](prereg_c17.md) fixed the design, the rules for every
parameter and the decision rule. It was committed before any C17 record
existed. One amendment followed a two-photo smoke test, before any record.
The evaluation ran once, and everything below is reported as it came out.

### 14a. What changed

The test photo may use its image, logged pitch, roll and height, but not its
yaw. Training photos, their self-labels, the adapter and the filter keep
theirs, in the role of ContinuLoc's posed training images. Everything else is
C16.

- **12 heading hypotheses**, 30° apart, so the nearest is at most 15° off.
- **Retrieval.** Each place scores the best of its 12 hypotheses. The 10 best
  places each contribute their *m* best headings, and the first 10
  (place, heading) pairs are a pass's candidates. The registration budget
  stays C16's.
- **Two-stage verification.**
  - Stage 1 registers at the hypothesis heading, with C16's gate widened by
    τ.
  - The measured rotation corrects the heading.
  - Stage 2 re-registers at the corrected heading within ±100 m, with C16's
    gate unchanged.
  - Both stages must reach the threshold.
- **Thresholds.** C16's tail-model procedure applied to the two-stage null,
  and never looser than C16.

### 14b. Development (no ground truth, no test photos)

- **Tolerance.** Warping 40 photos per flight at their logged heading plus δ,
  the matcher still registers correctly for 87.5% (δ = 0), 82.5% (±15°),
  57.5% (±30°), 30.6% (±45°) and 8.8% (±60°), and never at 90° or more.
  - So τ = 15°.
  - The stage-1 rotation bound is 24.4° on flight 04 and 28.6° on flight 01.
- **Sign of the correction.** It was −1, as the geometry predicts: the median
  ratio of rotation to heading error was −0.97 over 280 registrations.
- **Heading retrieval is weak.** At the photo's own place, the hypothesis
  nearest the true heading ranks first for 43.1% of photos, and is in the top
  3 for 70.0%. That is short of the 95% the rule asks for, so m = 3 by its
  fallback.
- **Map null.** No look-alike wrong place passed stage 1 (0 of 960 per
  flight), so the map thresholds stay at **40**.
- **Fallback thresholds.** 30 on flight 04, and 42 on flight 01, up from 39,
  because wrong photo pairs reached 23 inliers there.

### 14c. Results (single photos, final, one run)

| flight, split | C16 (yaw) <100 m | C17 (no yaw) <100 m | C17-only / C16-only | McNemar p | difference [95% CI] | verdict | false accepts C16 / C17 |
|---|---|---|---|---|---|---|---|
| 04 same-area | 100.0% | 95.3% | 0 / 7 | 0.016 | −4.7 [−8.1, −1.4] | C17 worse | 0 / 0 |
| 04 cross-area | 89.9% | 64.9% | 2 / 39 | <0.001 | −25.0 [−32.4, −17.6] | C17 worse | 0 / 0 |
| 01 same-area | 74.8% | 69.3% | 2 / 11 | 0.022 | −5.5 [−9.8, −1.2] | C17 worse | 0 / 0 |
| 01 cross-area | 60.4% | 37.2% | 4 / 42 | <0.001 | −23.2 [−30.5, −15.9] | C17 worse | 0 / **1** |

- **The hypothesis does not hold.** It needed flight 04 non-inferior (within
  5 points) on both splits with no false accepts. C17 is worse on every split
  of both flights.
- **Accuracy of the photos it places is unchanged.** Median@Success is
  10.9 and 10.1 m on flight 04 (C16: 10.4 and 10.3), and 17.0 and 17.3 m on
  flight 01 (C16: 18.0 and 15.6).
- **Heading is recovered from the image.** For correctly placed photos, the
  median error against the logged yaw is 2.4° and 2.1° on flight 04
  (largest 6.7° and 6.8°), and 2.2° and 6.4° on flight 01 (largest 16.4°).
- **Against ContinuLoc with GIM (flight 04).**
  - Same-area: +7.2 points (two standard errors 6.5), still clearly above.
  - Cross-area: −16.3 points (two standard errors 10.2), clearly below, but
    above ContinuLoc without GIM (58.04%).
- **Cost.** The search makes 1.6–1.8 times as many map registrations on
  flight 04, and 1.0–1.2 times on flight 01, where C16 already uses both
  passes for most photos.

### 14d. The false accept

- **What happened.** Photo 743 of flight 01's cross-area split was accepted
  205 m from the truth, at a heading 172° off. It had exactly the threshold,
  40 inliers, in both stages. C16 placed the same photo within 4 m, with 89
  inliers.
- **How it got there.** C17 had ranked the right place with three headings,
  about 155°, 35° and 5° from the truth. It tried the 155° one first, which
  matched the photo's own surroundings turned almost half a circle, accepted
  it, and never reached the 5° one.
- **Why the calibration missed it.**
  - The null samples look-alike places at least r + 600 m from the label.
    That distance keeps the true place out of the null (the lesson of 13c),
    but it also means a reversed match next to the true place is never
    sampled.
  - A system that knows the yaw never tries such a match.
  - In development, photos warped by 180° near their own label never passed
    the stage-1 gate with more than 6 inliers (25 raw).
- **What it means.** One false accept among 391 accepted photos does not
  measure a rate. But it shows that heading search opens a failure mode the
  calibration does not sample. It also argues against lowering the threshold
  (the next step proposed in 13e) for a system without a heading.

### 14e. Where the photos were lost (exploratory, uses ground truth on test photos)

C17's candidate lists were rebuilt for every test photo and checked against
its registration log (0 mismatches). A candidate is the right place if its
cell centre lies within 200 m of the true nadir.

| flight, split | lost | right place not among the 10 best places | crowded out by other places' headings | tried only at a wrong heading (of which ≥135° off) | failed stage 1 at a near heading | other |
|---|---|---|---|---|---|---|
| 04 same | 7 | 4 | 0 | 3 (2) | 0 | 0 |
| 04 cross | 39 | 24 | 6 | 7 (3) | 2 | 0 |
| 01 same | 11 | 3 | 1 | 3 (0) | 4 | 0 |
| 01 cross | 42 | 9 | 6 | 19 (7) | 7 | 1 (the false accept) |

- **Flight 04 loses in place retrieval.**
  - On the cross-area split, the right place is among C16's 10 candidates for
    86.5% of photos, but among C17's 10 best places for only 68.2%.
  - With up to 3 headings per place, a pass covers 6.4 to 6.8 distinct places
    instead of 10.
  - The matcher is not the limit there. Two lost cross-area photos had 149
    and 190 raw inliers at the right place, rejected only because their
    rotation (45°) exceeded the stage-1 bound.
- **Flight 01 loses mostly in heading retrieval.** The top pair's heading is
  within 15° of the logged one for only 18.3% of cross-area photos, against
  29.7% on flight 04. The matcher matters more here: 4 and 7 photos failed
  stage 1 at a near heading.
- **Both are the look-elsewhere effect of C8, in a new dimension.** The best
  of 12 headings gives every wrong place 12 chances to look right. It also
  lets wrong headings of the right place outrank the true one.

### 14f. What this means

- **The single-photo results depend on the logged yaw.**
- **Without the yaw, the system:**
  - keeps its accuracy on the photos it places;
  - recovers heading to a few degrees;
  - places 5–6 points fewer photos on the same-area splits and 23–25 points
    fewer on the cross-area splits;
  - made one false accept.
- **Next steps (each needs its own pre-registration):**
  - a null for the best-of-12 score, calibrated on known-wrong places;
  - a null of reversed headings near the photo's own label, which needs no
    ground truth;
  - a rotation-invariant retrieval descriptor;
  - a coarse heading prior (a disturbed magnetometer or the sequence), which
    would shrink the search and probably most of the loss. Untested.

### 14g. Check it yourself (Kaggle notebook)

[`notebooks/uav_c17_verify_kaggle.ipynb`](notebooks/uav_c17_verify_kaggle.ipynb)
runs on Kaggle (GPU T4 ×2, internet on).

- **What it does.**
  - Clones this branch and fetches UAV-VisLoc.
  - Re-runs C16 and C17 with the committed frozen parameters: flight 04 in
    `quick` mode, and flight 01 as well in `full` mode.
  - Compares every number in Table 9 and every photo's outcome with the
    committed outputs.
- **Leakage test.** It scrambles every photo's GPS and every test photo's yaw
  in a copy of the CSV, recomputes the query descriptors and re-runs C17.
  Every C17 decision must stay the same.
- **`full` mode** also re-derives the C16 and C17 parameters from fresh
  development data.
- **CPU smoke test.**
  - C16: 24 of 24 table rows match the paper within tolerance, and 148 of
    148 per-photo decisions are identical.
  - Leakage test: passes. The heading descriptors of all 738 photos are
    unchanged with the yaw scrambled.

### 14h. Files

- **Pre-registration.** [`prereg_c17.md`](prereg_c17.md), with its amendment
  and a run log (a container restart interrupted the evaluation, and the
  interrupted steps were re-run from their start; the run is deterministic).
- **Scripts** (in [`prototypes/proto/`](prototypes/proto/)):
  - `c17.py` (hypotheses, peaks, pairs, two-stage check);
  - `q_rot_fl.py` (heading descriptors);
  - `p_c17_dev.py` and `qM.sh` (development data);
  - `c17_freeze.py` (rules to parameters);
  - `p_c17_single.py` and `p_c17_d2d.py` (evaluation);
  - `qN.sh` and `qN_resume.sh` (the run);
  - `c17_compare.py` (pre-registered comparison);
  - `c17_explore.py` (post-hoc loss analysis);
  - `collect_c17.py` (paper macros).
- **Outputs.** [`prototypes/proto/c17/`](prototypes/proto/c17/), including
  per-photo results and every registration's log.
- **Paper.** Sections 4.7 and 6.7, Table 9.

## 15. C18: a null of wrong headings near the label (pre-registered)

Pre-registration: [`prereg_c18.md`](prereg_c18.md), committed before any C18
record was collected.

### 15a. What changed

C17's thresholds come from look-alike places at least r + 600 m from the
label. Its heading search also makes a trial that this null never samples: the
right place at a wrong heading. C18 samples it without ground truth. For each
development photo and each radius, the window is centred at the label plus a
uniform offset in a 200 m disc. Every C17 heading hypothesis at least 90° from
the photo's logged heading (six per photo) runs through the frozen two-stage
check. A pass there cannot be the true alignment (checked in Lean:
`c18_exclusion`, `c18_numbers`). Each threshold becomes
max(C17's threshold, C16's rule on this null), so thresholds can only rise.

### 15b. Development and freezing

| flight | trials | passes | max inliers | thresholds ±200 / ±280 m |
|---|---|---|---|---|
| 04 | 960 | 4 (3 at ±200, 1 at ±280) | 24 | 40 → **48** / 40 |
| 01 | 960 | 0 | — | 40 / 40 (unchanged) |

Every pass was at least 135° off. With fewer than 5 passes pooled, C15's
fallback rule max(40, 2 × max) applies. Flight 01's parameters are identical
to C17's, so its evaluation was a determinism check. The pre-registered
hypothesis (no false accept on any split, non-inferior to C17 on each) was
already known to fail once the thresholds were frozen: photo 743 on flight
01 is accepted at 40 inliers, as in C17.

### 15c. Results (single photos, final, one run)

| flight | split | C17 <100 m | C18 <100 m | changed | only C18 / only C17 | McNemar p | diff [95% CI] | verdict | FA |
|---|---|---|---|---|---|---|---|---|---|
| 04 | same | 95.3 | 94.6 | 2 | 0 / 1 | 1.0 | −0.7 [−2.0, 0.0] | non-inferior | 0 |
| 04 | cross | 64.9 | 64.9 | 0 | 0 / 0 | 1.0 | 0.0 | non-inferior | 0 |
| 01 | same | 69.3 | 69.3 | 0 | 0 / 0 | 1.0 | 0.0 | non-inferior | 0 |
| 01 | cross | 37.2 | 37.2 | 0 | 0 / 0 | 1.0 | 0.0 | non-inferior | 1 (photo 743) |

- Flight 04 same-area, the two changed photos:
  - Photo 387: C17 accepted at ±200 m with 46 inliers. C18 rejected that and
    accepted at ±280 m with 42 inliers, 13.9 m off. Still correct.
  - Photo 517: C17 accepted with 43 inliers at 31.8 m. C18 accepted nothing,
    fell back to the retrieval's top place and lost the fix (162 m).
- Flight 01 reproduced C17 decision for decision on both splits, so the
  pipeline is deterministic.
- Median heading error of accepted photos: 2.4° and 2.1° (flight 04), 2.2° and
  6.4° (flight 01).
- Against C16 (logged yaw), C18 is still worse on every split: −5.4 and −25.0
  points on flight 04, −5.5 and −23.2 on flight 01 (all McNemar p < 0.03).

### 15d. What this means

H fails, as was known at freezing. The null near the label never reached
photo 743's 40 inliers on flight 01, so it could not remove that accept. On
flight 04 it found 4 wrong matches at the true place in 1,920 trials, and the
raised threshold cost one photo. Headings within 90° of the label and wrong
places between 200 m + r and r + 600 m are still not sampled; photo 743's
accept may be of either kind. C17's loss against C16 is in retrieval, which no
threshold can recover. A coarse heading prior and a rotation-invariant
descriptor remain untested (see [`lacuna_next_directions.md`](lacuna_next_directions.md)).

### 15e. Files

- **Pre-registration.** [`prereg_c18.md`](prereg_c18.md), with a run log.
- **Scripts** (in [`prototypes/proto/`](prototypes/proto/)): `p_c18_dev.py`
  and `qO.sh` (development null), `c18_freeze.py` (rules to thresholds),
  `qP.sh` (evaluation with C17's scripts), `c18_compare.py` (pre-registered
  comparison), `collect_c18.py` (paper macros).
- **Outputs.** [`prototypes/proto/c18/`](prototypes/proto/c18/), including
  per-photo results.
- **Paper.** Section on C18 in the method and the results, Table on C18, and
  the Lean appendix.

## 16. C19: a coarse heading prior (pre-registered)

Pre-registration: [`prereg_c19.md`](prereg_c19.md), committed before any C19
record was collected.

### 16a. What changed

C17 searched all 12 headings. C19 simulates a disturbed compass: prior =
logged yaw + mount offset + e, e uniform in [−30°, +30°] (seed 19, per photo).
Only hypotheses within 45° of the prior are scored, at the map stage and in
the fallback. Every C17 parameter, thresholds included, is kept. The window
always keeps the hypothesis nearest the truth and never tries one 90° or more
off (Lean: `prior_window_covers`, `prior_window_bound`, `prior_excludes_far`,
`prior_window_span`).

### 16b. Development check (retrieval only, no ground truth)

| flight | ranking | right pair ranked first | right pair among 10 | right place among 10 |
|---|---|---|---|---|
| 04 | C17 | 18.8% | 40.0% | 68.8% |
| 04 | C19 | 27.5% | 66.2% | 77.5% |
| 01 | C17 | 12.5% | 40.0% | 65.0% |
| 01 | C19 | 23.8% | 70.0% | 76.2% |

### 16c. Results (single photos, final, one run)

| flight | split | C16 | C17 | C19 | C19 vs C17: only C19 / only C17, p, diff [95% CI], verdict | C19 vs C16: only C19 / only C16, p, diff [95% CI], verdict | gap closed | FA |
|---|---|---|---|---|---|---|---|---|
| 04 | same | 100.0 | 95.3 | 98.6 | 5 / 0, 0.062, +3.4 [+0.7, +6.8], non-inferior | 0 / 2, 0.500, −1.4 [−3.4, 0.0], non-inferior | 71% | 0 |
| 04 | cross | 89.9 | 64.9 | 72.3 | 11 / 0, 0.001, +7.4 [+3.4, +12.2], **better** | 3 / 29, <0.001, −17.6 [−24.3, −10.8], **worse** | 30% | 0 |
| 01 | same | 74.8 | 69.3 | 72.4 | 6 / 1, 0.125, +3.1 [0.0, +6.1], non-inferior | 1 / 5, 0.219, −2.5 [−5.5, 0.0], inconclusive | 56% | 0 |
| 01 | cross | 60.4 | 37.2 | 51.2 | 24 / 1, <0.001, +14.0 [+8.5, +19.5], **better** | 6 / 21, 0.006, −9.1 [−15.2, −3.0], **worse** | 61% | 0 |

- **H1 holds**: better than C17 on both cross-area splits, not worse on
  either same-area split.
- **H2 fails**: worse than C16 (logged yaw) on both cross-area splits.
- No false accept on any split. Photo 743 (C17's false accept, 172° off) is
  gone, but the window excludes that heading by construction, so that is not
  evidence.
- No map registration used a hypothesis outside the window.
- Median heading error of accepted photos: 2.5° / 2.2° (flight 04), 2.2° /
  6.4° (flight 01; cross-area only 29% within 5°, cause not analysed).
- Place-only retrieval at rank one, flight 04 cross-area: C19 39.9%, C16
  47.3%. The cross-area loss to the logged yaw sits in retrieval.

### 16d. What this means

A heading within ±30° recovers most of the logged yaw's advantage on
same-area photos and 30–61% on cross-area photos. The cross-area gap to the
logged yaw stays significant. A tighter prior or a stronger retrieval
descriptor are what remain.

## 17. C21: real frame-to-frame odometry in the filter (pre-registered)

Pre-registration: `research/prereg_c21.md`, committed before any run. Outputs:
`research/prototypes/proto/c21/`.

### 17a. What changed

The filter's motion model used simulated VIO (true step plus bias and noise).
C21 measures the step from the photos instead: photo k is registered to photo
k−1 (SuperPoint + LightGlue, both orthorectified with the logged attitude and
height, RANSAC similarity). A step is valid when it passes the photo-to-photo
gate with at least 20 inliers. On a dropout the filter repeats the last valid
step with 30 m extra noise per step. No ground truth is read.

**H:** on each of flights 04, 03 and 01, R@100 with real odometry is at most
5 points below the same filter with simulated VIO (seed 0).

### 17b. Results (one run per flight)

| flight | VO dropout | valid-step error, median / p90 (median step) | open-loop drift | R@100 sim / real | median error sim / real | diff | H |
|---|---|---|---|---|---|---|---|
| 04 | 0.0% | 12.8 / 26.1 m (111 m) | 4.5% | 99.9 / 99.9 | 8.9 / 10.7 m | +0.0 | holds |
| 03 | 0.3% | 5.7 / 10.1 m (95 m) | 3.8% | 100.0 / 99.7 | 6.0 / 6.4 m | −0.3 | holds |
| 01 | 24.1% | 11.8 / 22.8 m (79 m) | 8.2% | 96.5 / 84.5 | 17.7 / 22.5 m | −12.0 | **fails** |

- **H fails** because of flight 01.
- On 04 and 03 real odometry is a working substitute; the median error rises
  by 0.4–1.8 m.
- Map fixes are about the same as with simulated VIO (01: 340 vs 332).
- Post hoc (not pre-registered): on flight 01 the photos beyond 100 m had on
  average 7.9 dropouts in their last ten steps, against 1.4 for the others;
  the longest dropout runs last 14–18 photos.

### 17c. What this means

Where consecutive photos register, the simulated VIO was not hiding a
problem. Where they do not (flight 01; why its photos register less often was not analysed), the filter needs
a real inertial sensor or a better dropout model, and the simulated-VIO result
on that flight is 12 points optimistic.

## 18. C20: sensitivity to pitch and roll errors (pre-registered)

Pre-registration: `research/prereg_c20.md`. Outputs: `research/prototypes/proto/c20/`.

### 18a. What changed

Every test photo of both splits gets pitch and roll errors drawn from
N(0, 2°) per axis (seed 20), used in its query descriptor, its map
registration and its photo-to-photo fallback. Training photos and every C16
parameter are unchanged. 2° is a scenario, not a measured error.

**H:** C20 is non-inferior to C16 on all four splits (flights 04, 01; 5-point
margin). To first order a tilt error δ moves the estimated position by
h·tan δ, a median of about 22 m at flight 04's 540 m.

### 18b. Development curve (no ground truth)

Share of 40 development photos registered within 50 m of their self-label:

| tilt error | 0° | 1° | 2° | 3° | 5° | 8° |
|---|---|---|---|---|---|---|
| flight 04 | 100% | 100% | 100% | 100% | 75% | 0% |
| flight 01 | 77.5% | 70% | 70% | 75% | 75% | 0% |

At 8° the shift alone (540·tan 8° ≈ 76 m) exceeds the 50 m criterion.

### 18c. Results (single photos, one run), C16 / C20

| flight | split | <100 m | <25 m | Median@S (m) | FA | only C20 / only C16, p, diff [95% CI] | verdict |
|---|---|---|---|---|---|---|---|
| 04 | same | 100.0 / 100.0 | 88.5 / 41.2 | 10.4 / 28.2 | 0 / 0 | 0 / 0, 1, +0.0 [+0.0, +0.0] | non-inferior |
| 04 | cross | 89.9 / 87.8 | 83.1 / 42.6 | 10.3 / 26.0 | 0 / 1 | 3 / 6, 0.508, −2.0 [−6.1, +2.0] | inconclusive |
| 01 | same | 74.8 / 74.2 | 54.6 / 33.7 | 18.0 / 26.3 | 0 / 0 | 2 / 3, 1, −0.6 [−3.7, +1.8] | non-inferior |
| 01 | cross | 60.4 / 57.3 | 48.8 / 27.4 | 15.6 / 25.5 | 0 / 0 | 4 / 9, 0.267, −3.0 [−7.3, +1.2] | inconclusive |

- **H fails**: inconclusive on both cross-area splits, and one false accept
  (flight 04 cross-area, photo 733, 108 m, via the fallback).
- Placement within 100 m mostly survives; precision does not: within 25 m
  roughly halves and the median error of placed photos becomes 25–28 m.

### 18d. What this means

Our ~10 m precision assumes GNSS-aided pitch and roll. With an unaided
attitude filter the error is of the order of h·tan(attitude error).
Estimating the tilt from the registration itself (a homography instead of a
similarity) is the untested remedy.

## 19. C22: camera self-calibration from the system's own fixes (pre-registered)

Pre-registration: `research/prereg_c22.md`. Outputs: `research/prototypes/proto/c22/`.

### 19a. What changed

The camera calibration (yaw mount offset, field of view) is estimated
without any position: each photo is placed by retrieval over the whole map
and registration (confident at ≥ 60 inliers). A coarse grid (4 offsets × 8
fields of view, 12 photos) picks a start, then two update rounds on 24 photos
refine it (offset += median rotation; tan(f′/2) = s·tan(f/2), checked in Lean).

- **H1:** on flights 03, 01, 04 the offset is within 3° of the ground-truth
  calibration and the footprint ratio within 2.5%.
- **H2:** on flights 06 and 10 (dropped earlier), ≥ 6 of 24 photos confidently
  self-fixed and ≥ 90% of them within 50 m.

### 19b. Results (one run)

| flight | GT offset / FoV | self offset / FoV | Δoffset | ratio | confident (3 passes, of 24) | ≤ 50 m | verdict |
|---|---|---|---|---|---|---|---|
| 03 | 355.0 / 52.1 | 353.5 / 52.1 | −1.5° | 1.001 | 12 / 14 / 13 | 13 of 13 | agrees |
| 01 | 351.8 / 50.5 | 348.0 / 49.6 | −3.8° | 0.979 | 2 / 3 / 0 | – | fails |
| 04 | 359.2 / 52.4 | 358.7 / 52.2 | −0.6° | 0.996 | 16 / 14 / 15 | 15 of 15 | agrees |
| 06 | – | 0.1 / 21.0 | – | – | 9 / 11 / 11 | 7 of 11 | fails |
| 10 | – | 0.0 / 20.0 | – | – | 0 / 0 / 0 | – | fails |

- **H1 fails** (flight 01), **H2 fails** (both).
- Flight 06: the four far self-fixes are 340–372 m off with 63–134 inliers, in
  one stretch of the flight and at both survey headings. **Corrected
  2026-12-22:** they are not wrong places. In that stretch (photos 06_0099 to
  06_0184) UAV-VisLoc's table is out of step with the photos by six rows, about
  360 m ([`prereg_c26.md`](prereg_c26.md), run log). Against the position six
  rows on, 10 of the 11 self-fixes lie within 50 m and the last at 84 m, so
  flight 06 meets its part of H2; H2 still fails because of flight 10.
- The 60-inlier self-fix test was not calibrated on known-wrong places, unlike
  every other threshold. No self-fix that passed it was a wrong place, but they
  are few.

### 19c. What this means

Self-calibration works where the system works (03, 04). Where retrieval over
the whole map is weak (01, 10) it fails, so the flight selection stands: the
reported flights are those on which retrieval works. Flight 06 had been dropped
partly by accident: a quarter of its published positions are wrong.

## 20. C23: C16 on all eleven flights (pre-registered)

Pre-registration and run log: `research/prereg_c23.md`. What the run printed:
`research/prototypes/proto/c23/`, with the results per photo, which were received
a day later. Both executed notebooks are in `research/notebooks/runs/`.

### 20a. What was tested

C16 unchanged on the eight UAV-VisLoc flights it had never run on. Every
flight is calibrated at 24 ground-truth positions and gets its own self-labels
and development data; one joint freeze, one evaluation. A flight that cannot
be calibrated counts with all its photos as not localized.

- **H1:** at most 2% of the accepted photos of the new flights are false
  accepts (100 m or more off), with a one-sided 95% upper bound of at most 5%.
- **H2:** at least 50% of the same-area photos of all eight flights are within
  100 m.

### 20b. Results (one run)

| flight | status | same < 100 m | cross < 100 m | same < 25 m | same Median@S (m) | false accepts |
|---|---|---|---|---|---|---|
| 02 | evaluated | 51.4% | 38.1% | 43.0% | 13.2 | 0 |
| 05 | calibration failed | – | – | – | – | – |
| 06 | evaluated | 43.5% | 78.3% | 15.9% | 32.8 | 12 |
| 07 | no logged attitude | – | – | – | – | – |
| 08 | calibration failed | – | – | – | – | – |
| 09 | evaluated | 91.5% | 81.2% | 85.6% | 9.0 | 0 |
| 10 | calibration failed | – | – | – | – | – |
| 11 | evaluated | 72.9% | 54.2% | 11.0% | 51.0 | 55 |
| 03 (development) | evaluated, not in H1 or H2 | 98.7% | 100.0% | 98.7% | 5.4 | 0 |

- **H1 fails:** 67 false accepts of 719 accepted photos, 9.3% (upper bound
  11.3%).
- **H2 fails:** 366 of 891 same-area photos within 100 m, 41.1%. Cross-area:
  325 of 893, 36.4%.
- 17 same-area photos of flight 06 have wrong published positions (section
  19b). Ten of them were accepted, and all ten count as false. Without the 17
  photos H1's share is 57 of 709, 8.0%, and H2's 366 of 874, 41.9%. Neither
  verdict changes.

### 20c. Flight 11 (after the fact)

- Flight 11 logs 2574 m, a height above sea level. Two estimates from C26's
  registrations give 739 and 784 m above the ground.
- The calibration absorbs the wrong height in an effective field of view of
  about 17°. The footprint is then right, but the correction for tilt is 3.5
  times too large.
- C26's 36 registrations of this flight are 27 m off in the median and 73 m at
  most. With C16's correction for tilt the same registrations are 51 m off in
  the median and up to 194 m.
- From the logged tilts, 52 of the 236 test photos (95% range 44 to 60) would
  be 100 m or more off even if every photo were registered at its right place.
  C23 counted 55 false accepts there.

**Photo by photo** (`c23_photos.py`, after the results per photo had arrived).
None of the 67 false accepts shows a wrong place:

| cause | false accepts | where | error against the predicted one |
|---|---|---|---|
| height logged above sea level | 57 | all 55 of flight 11, 2 of flight 06 | 17 m apart in the median, 38 m at most |
| wrong published positions | 10 | flight 06, rows 98 to 183 | 13 m apart at most |

- The prediction uses the logged tilt, C23's calibration, and the height above
  ground fitted to C26's photos. No output of C23 enters it.
- The stored results give only the size of an error. The self-labels of flight
  11 give its direction too: all 488 lie within 43 m of the prediction, and
  their own errors reach 210 m.
- The heights come from logged positions, so this explains the errors and does
  not repair them. A false accept stays a false accept.

### 20d. What this means

C16's acceptance test compares a photo with a place on the map, and on these
flights it accepted 719 photos and none at a wrong place. It does not
check the step from the place to the camera's position, and the self-labels
used in development carry the same error, so development does not show it. The
effective field of view of section 19 does not replace a height above the
ground. The height could be taken from the footprint and a known lens; that is
untested and would need its own pre-registration.
