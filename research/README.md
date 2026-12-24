# Research workspace: Lacuna Research MCP

This project has the [Lacuna Research MCP](https://github.com/tiptreesystems/lacuna-research-mcp)
installed. It searches a map of more than 2.29M machine-learning papers,
research directions, benchmarks, datasets, and generated research proposals.

## What is installed

| File | Purpose |
|---|---|
| `.mcp.json` | Registers the `lacuna-research` server (stdio, `uvx lacuna-research-mcp`) for Claude Code in this project |
| `.claude/settings.json` | Enables that server without a prompt (`enabledMcpjsonServers`) |
| `.claude/skills/lacuna-prior-work/` | Upstream skill: check prior work for an idea |
| `.claude/skills/lacuna-code-to-paper/` | Upstream skill: trace a repository, dataset, or model back to its papers |
| `scripts/lacuna_call.py` | Batch client that starts the same server over stdio and saves each tool result as JSON |

Requirements:
- [uv](https://docs.astral.sh/uv/) (provides `uvx`) and Python 3.11 or newer.
- Network access to `lacuna.tiptreesystems.com`. In a Claude Code cloud
  environment, add that host to the environment's allowed hosts.

Start a new Claude Code session in this folder. The tools then appear as
`mcp__lacuna-research__*`, for example `search_lacuna`, `get_paper`, and
`get_benchmark_results`. To check the setup:

```bash
claude mcp get lacuna-research
```

## Running batch queries without an agent

```bash
uv run --no-project --with "mcp>=2.3,<3" python scripts/lacuna_call.py --list-tools
```

```bash
uv run --no-project --with "mcp>=2.3,<3" python scripts/lacuna_call.py research/queries/round1.json out/round1
```

Each entry in a call file has the form
`{"name": "<label>", "tool": "<mcp tool>", "args": {...}}`, and each result is
saved as `out/<label>.json`. The client passes the full environment to the
server. That matters behind an HTTPS proxy, because the MCP SDK's default
environment drops `HTTPS_PROXY` and `SSL_CERT_FILE`.

## Reports

- [`uav-gnss-denied-localization.md`](uav-gnss-denied-localization.md): UAV
  localization without GPS. Covers the six approaches, benchmark saturation,
  datasets, a recommended system design, and five new cross-paper connections
  with prior-work checks. The call lists for its 218 MCP calls are in
  `queries/`.
  Section 9 adds the December 2026 update: recent papers, a DenseUAV correction,
  and connections C6 and C7.
  Section 11 tests connections C8–C10. Section 12 tests C11–C15 and compares
  the resulting system with the state of the art on UAV-VisLoc flight 03.
  Sections 13–20 cover the pre-registered rounds C16–C23.
- [`lacuna_zero_shot_datasets.md`](lacuna_zero_shot_datasets.md) (Vietnamese):
  the zero-shot rounds C24–C34 on AirLock+, AerialVL, UAV-VisLoc, XIAN-VisLoc and ContinuLoc's Swiss scenes. Lists the
  papers behind them, the errors found in the paper and the code, the datasets
  that can be downloaded, and the results.
- [`lacuna_next_directions.md`](lacuna_next_directions.md) (Vietnamese): an
  earlier search for next steps, with a note on what has been done since.
- `prereg_c16.md` to `prereg_c32.md`: the pre-registrations. Each was committed
  before its first run and ends with a run log. C23 (C16 on all eleven flights of
  UAV-VisLoc) was evaluated on 2026-12-22; both of its hypotheses fail. Its
  results per photo came later: none of its false accepts is a wrong place (end of `prereg_c23.md`).
- [`prototypes/README.md`](prototypes/README.md): every script behind the CPU
  results, in the order of the runs.
- [`paper/neurips/neurips.pdf`](paper/neurips/neurips.pdf): the zero-shot part as a paper of nine pages in the NeurIPS style, with appendix and checklist
- [`paper/main.pdf`](paper/main.pdf): the paper written from these experiments
  (LaTeX sources in `paper/`). Rebuild it with
  `pdflatex main && bibtex main && pdflatex main && pdflatex main` in `paper/`.
  The C15 tables, numbers and figures are generated from `paper/data/v2_results.json`
  by `paper/figures/make_v2_tables.py` and `paper/figures/make_v2_figures.py`.

## Notebooks

- [`notebooks/uav_gnss_denied_localization_kaggle_t4x2.ipynb`](notebooks/uav_gnss_denied_localization_kaggle_t4x2.ipynb):
  Kaggle notebook for **GPU T4 ×2** with Internet on. Allow 30–40 minutes.
  - **Data.** Downloads two epochs of free swisstopo orthophotos, so the map is
    about six years stale.
  - **Flight.** Simulates a UAV flight with drifting VIO.
  - **Retrieval.** Embeds the map with DINOv2 on both GPUs.
  - **Filtering and refinement.** Runs a cold-start particle filter with
    entropy tempering and recovery, then dense DINOv2 refinement.
  - **C3 check.** Tests whether map-only scores (localizability, and change
    between two archive map flights) predict where localization fails.
  - **Fine-tuning (optional).** Fine-tunes with DDP via
    `torch.distributed.run --nproc_per_node 2`, then re-evaluates.
  - **Real flight (UAV-VisLoc).** Fetches one flight of the UAV-VisLoc dataset
    (flight 03 by default, 3.4 GB) straight from the authors' Google Drive zip,
    calibrates the unknown camera from the photos, and runs the same pipeline on
    real drone images. To use another flight, set `VL["source"] = "full"` and
    `VL["flight"]`; only that flight's files are downloaded. If you attach the
    dataset as a Kaggle Dataset, it is found under `/kaggle/input` instead.

  How to run it:
  1. On Kaggle, use *File → Import notebook*.
  2. Set Accelerator to *GPU T4 x2*.
  3. Turn on Internet.
  4. Choose *Run all*.

  Without a GPU it switches to a small CPU configuration (`UAVLOC_FAST=1` forces
  this mode).
- [`notebooks/uav_new_connections_kaggle_t4x2.ipynb`](notebooks/uav_new_connections_kaggle_t4x2.ipynb):
  tests connections C8–C10 (report section 11). It needs the same Kaggle
  settings. Allow 45–75 minutes; most of it is downloading UAV-VisLoc flights 03
  and 01 (5.3 GB) and embedding their maps.
  - **Data.** UAV-VisLoc flights 03 and 01 (real photos; set `CFG["flights"]`
    for others), plus the Swiss area with three epochs: current map, 2018
    drone imagery, and 2021 archive.
  - **C8.** Recovery gated by a look-elsewhere-corrected significance test.
    The notebook checks calibration on map windows that do not contain the
    drone, then compares six recovery rules over several seeds.
  - **C9.** An adapter trained during the flight on the filter's own
    dense-matching fixes, checked against the same adapter on true labels and
    at places the drone has not labelled.
  - **C10.** A likelihood weighted by change between archive and current map,
    compared with simply searching both epochs.
  - **Verdicts.** The last cell prints a table of verdicts filled in from the
    run.
- [`notebooks/uav_v2_verified_kaggle_t4x2.ipynb`](notebooks/uav_v2_verified_kaggle_t4x2.ipynb):
  connection C15 (report section 12), verified registration and verified
  recovery, at full scale. It needs the same Kaggle settings.
  - **Data.** UAV-VisLoc flights 03 and 01.
  - **Calibration.** Calibrates the camera and the attitude axes from a few
    photos with known positions.
  - **Null study.** Measures what a registration at a known-wrong place
    scores, for each search radius, and sets the acceptance thresholds from it.
  - **Held-out precision.** Registers held-out photos.
  - **Filter.** Runs the cold-start filter with verified recovery over four
    seeds.
  - **Single photos.** Runs ContinuLoc's single-photo protocol (same-area and
    cross-area splits, top five candidates verified).
  - **Comparison.** Prints the comparison with ContinuLoc.

  Registration uses SuperPoint + LightGlue from `transformers`. The SuperPoint
  weights are licensed for non-commercial use only.
- Five notebooks re-run the CPU scripts of the paper on Kaggle and compare every
  headline number with the committed results. They need the same Kaggle settings.
  - [`notebooks/uav_c15_verify_kaggle.ipynb`](notebooks/uav_c15_verify_kaggle.ipynb):
    C15, with a leakage test.
  - [`notebooks/uav_c17_verify_kaggle.ipynb`](notebooks/uav_c17_verify_kaggle.ipynb):
    C16 and C17, with a leakage test.
  - [`notebooks/uav_full_c15_c22_kaggle.ipynb`](notebooks/uav_full_c15_c22_kaggle.ipynb):
    C15 to C22 (3.4 hours), and C23 on all eleven flights.
  - [`notebooks/uav_c23_kaggle.ipynb`](notebooks/uav_c23_kaggle.ipynb): the same notebook set to
    C23 alone (C16 on all eleven flights); resumes from the output of an earlier session. It has been
    run in two sessions, and both executed notebooks are in [`notebooks/runs/`](notebooks/runs/).
  - [`notebooks/uav_zero_shot_c24_c30_kaggle.ipynb`](notebooks/uav_zero_shot_c24_c30_kaggle.ipynb):
    the zero-shot rounds C24 to C30.
- [`continuloc_check.md`](continuloc_check.md): check of ContinuLoc's public release (code, splits, corrected
  positions) against what we had written about it. Corrects three statements of ours, scores stored answers on its test
  photos, and shows a sign error in its corrected positions of UAV-VisLoc flights 03 and 04.
  [`prereg_c33.md`](prereg_c33.md): C24 on all of its test photos. No worse than ContinuLoc on any split; the answers confirm the
  sign error photo by photo.
  [`prereg_c34.md`](prereg_c34.md): the two-pass zero-shot system on its Swiss scenes, Zurich and Zuchwil. Better than ContinuLoc with GIM on three of four
  test sets and level on the fourth; with one pass behind it on three. 743 of 1,056 photos accepted, none wrong.
- [`notebooks/uav_c32_full_kaggle.ipynb`](notebooks/uav_c32_full_kaggle.ipynb): C32, a new
  pre-registered experiment on all 4,421 photos of seven UAV-VisLoc flights. Run once, in 4.4
  hours; the executed notebook is in [`notebooks/runs/`](notebooks/runs/).
