# UAV localization without GPS: papers, datasets, and new connections

Research date: 2026-12-03. Primary tool: the Lacuna Research MCP installed in this
project (`.mcp.json`). I made 218 MCP tool calls in four rounds, then ran web
searches to check novelty outside Lacuna's ML-focused corpus. The search log and
caveats are at the end.

## Summary

- **The field has split into six approaches.** The best recent systems combine
  several of them rather than relying on any single one (see the landscape section).
- **The classic benchmarks are saturated.** University-1652 and SUES-200 now
  show 96–99% Recall@1. The best Recall@1 on DenseUAV, which looks like real
  low-altitude city flight, is 52.4%. Report results on UAV-VisLoc, GTA-UAV
  (cross-area), DenseUAV, AnyVisLoc, OffNadirLoc, and a night (thermal) set.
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
| [DenseUAV](https://lacuna.tiptreesystems.com/benchmark/denseuav) (2022/23) | **52.4** (GeoFuse), 38.7 (original MSBA) | 2026 | Wide open: dense, low-altitude, real flights |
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
| **UAV-VisLoc** | 2024 | Real multi-rotor and fixed-wing flights, 11 locations in China, orthorectified satellite maps, per-image latitude/longitude, altitude, and heading | Main real-flight benchmark for absolute localization; sequential flights | [paper](https://lacuna.tiptreesystems.com/work/uav-visloc-a-large-scale-dataset-for-uav/version/art_3481df018c6e4aeaac693aa16c1dba5e) · [github.com/IntelliSensing/UAV-VisLoc](https://github.com/intellisensing/UAV-VisLoc) |
| **GTA-UAV** (Game4Loc) | 2024 | Synthetic (GTA V), about 81 km² of continuous area, varying altitude and camera attitude, partial-overlap ground truth | Cross-area generalization; partial-overlap training; pretraining | [paper](https://lacuna.tiptreesystems.com/work/game4loc-a-uav-geo-localization-benchmark-from-game/version/art_600abe2fb72a43edbf1e7e5092aaa91c) · [github.com/Yux1angJi/GTA-UAV](https://github.com/Yux1angJi/GTA-UAV) |
| **DenseUAV** | 2022/23 | Low-altitude urban, 14 universities; train 6,768 UAV / 13,536 satellite images; gallery 9,099 / 18,198 | Dense self-positioning; best score 52%, so far from solved | [paper](https://lacuna.tiptreesystems.com/work/vision-based-uav-localization-system-in-denial-environments/version/art_ccf32cc1b0c841a2bafdbe43accb170a) · [github.com/Dmmm1997/DenseUAV](https://github.com/Dmmm1997/DenseUAV); the mirrors disagree on whether downloads are open or by request |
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
