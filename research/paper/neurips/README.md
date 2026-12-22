# NeurIPS version

`neurips.pdf` is a paper of its own on the zero-shot part of the project (rounds C24 to C30 of `../main.tex`), in the NeurIPS 2026 style:
nine content pages, references, appendix, checklist. The long paper stays as it is.

Build, in this directory:

```bash
python collect.py            # numbers.tex, figures/counts.pdf, figures/calibration.pdf, from the committed outputs in ../../prototypes/proto
pdflatex neurips && bibtex neurips && pdflatex neurips && pdflatex neurips
```

`figures/overview.pdf` comes from `figures/make_overview.py`, which also needs AerialVL and the token raster. All numbers of the text and the
tables are macros from `../data/` and `numbers.tex`; the published results of other methods and the text of figure captions are typed.

`refs.bib` holds only the works cited here, in one form (preprints as "arXiv preprint", published versions where they exist); the long paper
keeps `../refs.bib`. The line numbers in the margin belong to the submission mode of the style file and disappear with its `final` option.

Names here and in the long paper: one pass = C25 (AerialVL), C26 (UAV-VisLoc), first pass of C28 (XIAN-VisLoc); two passes = C27, C28; height
known = C24; tokens against one vector = C29; search margin = C30. The check on the search alone (Figure 4, Table 10) was made for this version,
after the fact: `../../prototypes/proto/search_only_fdr.py`, outputs in `../../prototypes/proto/search_only/`.

## Before submission

- Replace `neurips_2026.sty` and `checklist.tex` by those of the year of submission. The style file here comes from a template collection, not
  from neurips.cc, which this machine cannot reach; compare it with the official one.
- Read the current rules on anonymity, code and the use of AI tools. The checklist answers are the authors' statements: check each of them, above
  all 5 (code to be released with the paper), 9 (code of ethics), 12 (two datasets without a stated licence) and 16 (AI assistant, Appendix J).
- This repository is not anonymous. Do not link it in the submission; attach an anonymized archive instead.

## Claims and evidence

| claim | evidence | status |
|---|---|---|
| the share of wrong answers can be estimated without labels | Prop. 1 (cited), Table 1, Figure 4, Table 10 | supported on three datasets; needs an assumption, which is stated; the score as statistic is not safe on UAV-VisLoc, reported |
| the mirror image is wrong almost everywhere | Prop. 2, Figure 2 (the exception) | supported |
| the second pass keeps the test intact | Prop. 3, Lean | supported |
| no training, camera data or labels are needed for most photos | Table 1 | supported with two passes, which use the other photos of the flight; one pass places 47.2% (UAV-VisLoc) to 95.0% (XIAN-VisLoc), and two bars for one pass were missed, reported |
| better than trained methods in an unseen city | Table 3 | supported by the mean distance; 200 of 943 photos and another kind of answer, stated |
| the layout of the tokens matters | Table 4 | supported against a pooled descriptor of the same network; no trained place-recognition descriptor tested, stated |
| labels of 86 photos are wrong | Section 4.6, Appendix G, Figure 5 | supported |
