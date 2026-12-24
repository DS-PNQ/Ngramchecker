# NeurIPS version

`neurips.pdf` is a paper of its own on the zero-shot part of the project (rounds C24 to C34), in the NeurIPS 2026 style:
nine content pages, references, appendix, checklist. The long paper stays as it is.

Build, in this directory:

```bash
python collect.py            # numbers.tex, figures/{counts,calibration,stress}.pdf, from the committed outputs in ../../prototypes/proto
pdflatex neurips && bibtex neurips && pdflatex neurips && pdflatex neurips
```

`figures/overview.pdf` comes from `figures/make_overview.py`, which also needs AerialVL and the token raster. All numbers of the text and the
tables are macros from `../data/` and `numbers.tex`; the published results of other methods and the text of figure captions are typed.

`refs.bib` holds only the works cited here, in one form (preprints as "arXiv preprint", published versions where they exist); the long paper
keeps `../refs.bib`. The line numbers in the margin belong to the submission mode of the style file and disappear with its `final` option.

Names here and in the long paper: one pass = C25 (AerialVL), C26 (UAV-VisLoc), first pass of C28 (XIAN-VisLoc); two passes = C27, C28; height
known = C24; tokens against one vector = C29 and, for the trained descriptors, C31; search margin = C30; registrations made to fail (Section 4.3) = C31, whose macros come from `collect_c31.py` in `../../prototypes/proto/`; comparison with ContinuLoc's released photos and positions = C33 and `collect_continuloc.py`; its Swiss scenes (Section 4.4, Appendix E) = C34 and `collect_c34.py`; all photos of seven UAV-VisLoc flights = C32 (`collect_c32.py`). The check on the search alone (Figure 6, Table 14) was made for this version,
after the fact: `../../prototypes/proto/search_only_fdr.py`, outputs in `../../prototypes/proto/search_only/`.

## Before submission

- Replace `neurips_2026.sty` and `checklist.tex` by those of the year of submission. The style file here comes from a template collection, not
  from neurips.cc, which this machine cannot reach; compare it with the official one.
- Read the current rules on anonymity, code and the use of AI tools. The checklist answers are the authors' statements: check each of them, above
  all 5 (code to be released with the paper), 9 (code of ethics), 12 (three datasets and the old maps without a stated licence) and 16 (AI assistant, Appendix L).
- This repository is not anonymous. Do not link it in the submission; attach an anonymized archive instead.

## Claims and evidence

| claim | evidence | status |
|---|---|---|
| the share of wrong answers can be estimated without labels | Prop. 1 (cited), Table 2, Figure 2 (registered); Figures 6 and 7, Table 16 (after the fact) | supported where 39 to 85% of the registrations are wrong, for three matchers and five old maps; the registered test of the assumption misses its bound (upper end 55.2%, not below 55%), and the search margin exceeds its target by up to 5.5 points at high targets, both reported |
| the rule matters, although Table 1 would be the same without it | Table 2: a minimum of 8 lets 17.5% wrong answers through with SIFT | supported for SIFT; with LightGlue and nearest neighbours a minimum of 8 set by hand is as safe, stated |
| the method works on old maps | Section 4.3, Table 17 | supported for 2008 to 2022; on the infrared maps of 1981 and 1995 most photos stay unanswered, stated |
| the mirror image is wrong almost everywhere | Prop. 2, Figure 3 (the exception) | supported |
| the second pass keeps the test intact | Prop. 3, Lean | supported |
| no training, camera data or labels are needed for most photos | Table 1 | supported with two passes, which use the other photos of the flight; one pass places 47.2% (UAV-VisLoc) to 95.0% (XIAN-VisLoc), and two bars for one pass were missed, reported |
| the subsets are representative | Table 1, Table 13 | supported on UAV-VisLoc: 70.9% of all 4,421 photos against 72.8% of the subset; AerialVL was not run in full |
| few accepted photos are wrong | Section 4.2, Table 13, Figure 5 | 12 of 2,481 on the repaired labels (0.48%, estimated 0.28%); after the fact, four of them are at a wrong place, three over a second camp of the same plan, which the mirror image cannot reveal, stated |
| better than trained methods in an unseen city | Table 4 | supported by the mean distance on all 943 photos (C31, H6); another kind of answer and a second pass that uses the other photos of the flight, stated |
| level with or better than ContinuLoc where it was trained | Tables 3 and 14 | supported for two passes on the Swiss scenes (C34): better on three test sets, level on one, against published numbers and with a second pass that uses the other photos of the flight; one pass is behind ContinuLoc with GIM on three of the four; the unit of length was halved, chosen on labelled training photos |
| the layout of the tokens matters | Tables 5 and 6 | supported against a pooled descriptor of the same network and, on two datasets, against Game4Loc and MegaLoc, all told the footprint width; without the width the tokens fall behind a centred MegaLoc that knows it on UAV-VisLoc, stated |
| labels of 92 photos are wrong | Section 4.6, Appendix I, Figure 8 | supported |
