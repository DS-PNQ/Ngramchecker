# Formatting conventions for figures, tables and LaTeX in ML/CV papers, and venue requirements (CVPR 2026, NeurIPS 2026, ICLR 2026)

Research date: 2026-12-10. Method note: direct web fetching was blocked in this session (cvpr.thecvf.com, neurips.cc, iclr.cc, overleaf.com, plos.org, pmc.ncbi.nlm.nih.gov all failed DNS). Venue rules therefore come from (a) the official author kits cloned from GitHub and read in full (CVPR `cvpr-org/author-kit`, tag `CVPR2026-v1(latex)` diffed against HEAD = CVPR 2027; ICLR `ICLR/Master-Template/iclr2026`), (b) a third-party GitHub mirror of the official `neurips_2026.tex` (content matches the official wording quoted in search snippets), and (c) web-search snippets of the official pages. Anything taken only from search snippets is marked "(search snippet)".

Sources used repeatedly:
- CVPR kit: https://github.com/cvpr-org/author-kit (files `sec/1_intro.tex`, `sec/2_formatting.tex`, `sec/X_suppl.tex`, `cvpr.sty`, `main.tex`); 2026 tag: https://github.com/cvpr-org/author-kit/releases/tag/CVPR2026-v1(latex)
- ICLR 2026 kit: https://github.com/ICLR/Master-Template/tree/master/iclr2026 (`iclr2026_conference.tex`)
- NeurIPS 2026 template (mirror of official): https://github.com/mikubaka88/CCFA-Skills/tree/main/ccf-latex-templates/NeurIPS (`neurips_2026.tex`, `neurips_2026.sty`, `checklist.tex`)

---

## 1. Table conventions (booktabs, caption placement, units, digits, bold best, decimal alignment, width, font size)

### Takeaway
All three venues' templates require or strongly recommend booktabs-style tables with no vertical (or double) rules, the table caption above the table, and the figure caption below. Decimal alignment with siunitx `S` columns and bold-for-best are community conventions; bold inside `S` columns needs extra setup (`\robustify\bfseries` or the current siunitx mechanism).

### Cited Findings
- booktabs manual (Simon Fear's essay): two guidelines for formal tables: never use vertical rules; never use double rules. Fear says he has never found a good argument for breaking them. — [booktabs manual (CTAN mirror)](https://ctan.math.washington.edu/tex-archive/macros/latex/contrib/booktabs/booktabs.pdf); [booktabs.dtx](https://mirrors.mit.edu/CTAN/macros/latex/contrib/booktabs/booktabs.dtx)
- Use `\toprule`/`\midrule`/`\bottomrule` (and `\cmidrule` for grouped headers) instead of `\hline`. Higham gives a worked before/after. — [Higham, "Better LaTeX Tables with Booktabs"](https://nhigham.com/2019/11/19/better-latex-tables-with-booktabs/)
- NeurIPS 2026 template: "publication-quality tables *do not contain vertical rules*. We strongly suggest the use of the booktabs package". The template loads `\usepackage{booktabs}`. Tables must be "centered, neat, clean, and legible". The table number and caption come before the table. The sample captions say: "Explain what the table shows and add a key take-away message to the caption." — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- CVPR kit: "Table captions should be above tables, while figure captions should be below figures." Captions are 9-point Roman. "Short captions should be centered." The kit's example table uses `\begin{tabular}{@{}lc@{}}` with `\toprule/\midrule/\bottomrule`, and puts `\caption` and `\label` before the tabular. — [CVPR kit sec/2_formatting.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/2_formatting.tex)
- ICLR 2026: "The table number and title always appear before the table." The table title is lower case except for the first word and proper nouns. "Do not use hand-drawn tables." Note that the ICLR sample table itself still uses `\hline` and no booktabs. — [iclr2026_conference.tex](https://github.com/ICLR/Master-Template/blob/master/iclr2026/iclr2026_conference.tex)
- siunitx `S` column with `table-format=` gives decimal alignment. Non-numeric header cells in `S` columns must be wrapped in braces `{...}`. — [siunitx manual](https://ctan.math.washington.edu/tex-archive/macros/latex/contrib/siunitx/siunitx.pdf); [gist on bold in S columns](https://gist.github.com/moi90/fe88ca891bcdc069044255425fea3078)
- Bold numbers in `S` columns misalign unless handled. The usual fix is `\usepackage{etoolbox}` + `\robustify\bfseries` (and `\robustify\itshape`), combined with a detect option. The siunitx v3 changelog (2021) removed `detect-weight` from the option list, so the syntax depends on the version. Test it against the installed version. — [latex.org forum](https://latex.org/forum/viewtopic.php?p=83102); [TeX Live commit note siunitx 2021](https://tug.org/pipermail/tex-live-commits/2021-May/017961.html); [gist](https://gist.github.com/moi90/fe88ca891bcdc069044255425fea3078)
- `table-format` is the main control for alignment. For example, `table-format=2.1(1)` reserves digits for a value ± uncertainty. — [johngodlee, siunitx table-format](https://johngodlee.github.io/posts/2021-08-01-sitable/)
- NeurIPS: reference font may be reduced to `\small` (9 pt). Otherwise "do not change font sizes", and modifying margins, font sizes or page dimensions is not permitted (template + search snippet of CfP). — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- CVPR: overlength papers, "includ[ing] papers where margins and formatting are deemed to have been significantly altered", are not reviewed. — [CVPR kit sec/1_intro.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/1_intro.tex)

### Inferences
- Audit rules for tables:
  1. No `|` in column specs and no `\hline`; use booktabs rules.
  2. `\caption` before `tabular` for tables, after `\includegraphics` for figures.
  3. Every caption states what is shown, the metric and its direction (↑/↓), the units, and the takeaway.
  4. Put units in headers, e.g. "Error (m)", not in each cell.
  5. Use the same number of decimals within a column. Report no more significant digits than the measurement noise or seed variance supports.
  6. Bold the best value (and optionally underline the second best) consistently, and say so in the caption.
  7. Use `S` columns, or at least right/decimal alignment, for numbers.
  8. For overfull tables, prefer `\small`/`\footnotesize` with `\setlength{\tabcolsep}{..}` over `\resizebox` to `\linewidth`. Resizing shrinks text unevenly between tables and can go below caption size. This is a common community recommendation, but the venue sources found here do not state it, so treat it as an inference.
- The longtable package is fine in appendices. In two-column CVPR format it only works in single-column contexts. longtable puts its caption inside the environment, so keep `\caption` in the head (`\endfirsthead`) so it stays "above".
- Tables full of data-generated macros risk inconsistent rounding. Do the rounding in the generator and keep a fixed number of decimals per column.

### Gaps
- No official 2026 venue text specifies minimum font size in tables, significant-digit rules, or bold-for-best. These are community conventions only.
- Exact current siunitx v3 syntax for bold detection was not verified against the manual text (fetch blocked).

---

## 2. Figure conventions (vector graphics, font size, colorblind safety, axis labels, captions, referencing)

### Takeaway
Venue kits require legible figures whose fonts match the body text, captions below figures, and no reliance on color alone (CVPR explicitly mentions red-green deficiency). Use vector PDF with embedded (non-Type 3) fonts, CVD-safe palettes (Okabe-Ito for categories, viridis/cividis for continuous values, never jet), and self-contained captions that state the takeaway.

### Cited Findings
- CVPR kit: "Resize fonts in figures to match the font in the body text, and choose line widths that render effectively in print... must not assume that they can zoom in to see tiny details." Use `\includegraphics[width=0.8\linewidth]{file.pdf}` (width as a multiple of `\linewidth`). Use `\centering`, not the `center` environment, because `center` adds unwanted whitespace. — [CVPR kit sec/2_formatting.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/2_formatting.tex)
- CVPR kit (Color): "a significant subset of reviewers and readers may have a color vision deficiency; red-green blindness is the most frequent kind. Hence, avoid relying only on color as the discriminative feature in plots (such as red vs green lines), but add a second discriminative feature." — [CVPR kit sec/2_formatting.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/2_formatting.tex)
- CVPR kit: callouts in figures should be 9-pt Helvetica (sans). Captions are 9-pt Roman, so math in captions matches. — [CVPR kit sec/2_formatting.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/2_formatting.tex)
- CVPR kit (Nov 2026 commit "Suppress included figures' PDF metadata for anonymity"): included PDF figures can leak author names or file paths through their PDF metadata into the output. The style now suppresses this. — [author-kit commit / README history](https://github.com/cvpr-org/author-kit)
- NeurIPS 2026: "The figure number and caption always appear after the figure." Figure captions are lower case except the first word and proper nouns. Color is allowed, but captions and text should make sense printed in black and white. The sample caption says "Explain what the figure shows and add a key take-away message to the caption." — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- ICLR 2026: "All artwork must be neat, clean, and legible... The figure number and caption always appear after the figure... Make sure the figure caption does not get separated from the figure... best for the figure captions and the paper body to make sense if the paper is printed either in black/white or in color." — [iclr2026_conference.tex](https://github.com/ICLR/Master-Template/blob/master/iclr2026/iclr2026_conference.tex)
- Rougier, Droettboom & Bourne (2014), "Ten Simple Rules for Better Figures", PLoS Comput Biol 10(9):e1003833. Rules 1-3 confirmed by search: know your audience; identify your message; adapt the figure to the support medium. The remaining rules (from memory of the paper, not re-verified in this session): captions are not optional; do not trust the defaults; use color effectively; do not mislead the reader; avoid chartjunk; message trumps beauty; get the right tool. — [PMC4161295](https://pmc.ncbi.nlm.nih.gov/articles/PMC4161295); [slide summary of rules 1-3](https://nhat-le.github.io/files/Peer_lecture_120817.pdf); [rougier/ten-rules repo](https://awesome.ecosyste.ms/projects/github.com%2Frougier%2Ften-rules)
- Okabe-Ito 8-color palette is the standard CVD-safe categorical palette (Wong 2011, Nature Methods). It is R's default `palette.colors()`. — [arXiv 2303.04918 (R palettes)](https://arxiv.org/pdf/2303.04918.pdf); [NCEAS colorblind-safe guide](https://nceas.ucsb.edu/sites/default/files/2022-06/Colorblind%20Safe%20Color%20Schemes.pdf)
- Use perceptually uniform colormaps (viridis, matplotlib's default) instead of jet. Jet's rainbow hues do not map monotonically to value, and its bright central band is hard for red-green CVD readers. Cividis is optimized for both normal and CVD vision. — [cividis paper, PMC6070163](https://pmc.ncbi.nlm.nih.gov/articles/PMC6070163); [bioRxiv colormap study](https://www.biorxiv.org/content/10.1101/2020.09.22.308593v1.full.pdf); [Nature feature on colour](https://media.nature.com/original/magazine-assets/d41586-021-02696-z/d41586-021-02696-z.pdf)
- matplotlib: set `rcParams['pdf.fonttype'] = 42` (and `ps.fonttype = 42`) to emit TrueType (Type 42) instead of Type 3 fonts. Verify the result with `pdffonts`. — [jdhao matplotlib notes](https://jdhao.github.io/2018/01/18/mpl-plotting-notes-201801); [gist](https://gist.github.com/vbajpai/3fb5b2db77022ebf1715); [matplotlib fonts docs](https://matplotlib.org/stable/users/explain/text/fonts.html)

### Inferences
- Audit rules for figures:
  1. Prefer vector PDF for plots. Use PNG/JPG only for photos and qualitative images, at adequate resolution.
  2. Set figure size in the plotting script to the final printed width (e.g. 3.25 in for a CVPR column, 5.5 in for the NeurIPS/ICLR text width) with 8-10 pt fonts. Then include it at `width=\linewidth` so it is not rescaled. Rescaling a large figure down shrinks the fonts.
  3. Label every axis with quantity and unit, e.g. "Localization error (m)".
  4. Use a legend or direct labels, plus marker or line-style redundancy alongside color.
  5. Check the figure in grayscale.
  6. Every figure and table must be referenced in the text (`\cref`) before or near where it appears. Unreferenced floats are a common reviewer complaint, and CVPR's guidance on numbered equations follows the same "readers must be able to refer to it" logic.
  7. Captions should be self-contained: what is plotted, dataset/split, metric direction, and the takeaway.

### Gaps
- Could not fetch the Rougier paper (PMC blocked). Rules 4-10 above are from memory and should be checked before quoting.
- No venue specifies a minimum dpi for raster images in 2026 kits.

---

## 3. LaTeX pitfalls (boxes, ties, \citet/\citep, units, dashes, abbreviations, capitalization, floats, references, hyperref, \eqref)

### Takeaway
Most mechanical errors can be found from the `.log` file (overfull/underfull boxes, undefined/multiply-defined labels, missing citations) and with chktex (missing ties before `\ref`/`\cite`, spacing after abbreviations, wrong dashes). The kits add venue rules: number all displayed equations (CVPR), use `\cref` (CVPR), use `\citet` for textual and `\citep` for parenthetical citations (ICLR/NeurIPS natbib), use the `\eg`/`\etal` macros (CVPR), and follow venue-specific heading capitalization.

### Cited Findings
- Tie convention: `Figure~\ref{x}`, `see~\cite{a}`. A reference is tied to the preceding word with a non-breaking space so the two never split across a line. — [badness linter rule source](https://docs.rs/crate/badness/0.13.0/source/src/linter/rules/missing_nonbreaking_space.rs); [TeXiFy-IDEA spacing docs](https://hannah-sten.github.io/TeXiFy-IDEA/spacing.html)
- chktex flags a missing `~` before references ("Non-breaking space (`~') should have been used") and commands terminated with a space (`\LaTeX ` eats the space; use `\LaTeX\ ` or `{}`). Warning numbers differ between versions. Warnings can be suppressed per line or file and configured in `chktexrc`. — [ChkTeX manual](https://ctan.ceremade.dauphine.fr/support/chktex/ChkTeX.pdf); [ChkTeX home](https://www.nongnu.org/chktex); [texhax thread on chktex usefulness](https://tug.org/pipermail/texhax/2017-April/022649.html)
- `\@` only changes the space factor after punctuation. A capital letter before a period suppresses the sentence-ending space unless `\@` is placed before the period (`NASA\@.`). After a lowercase abbreviation, use `\ ` or `~` (`e.g.\ `). — [latexrefman list (etc.\@)](https://tug.org/pipermail/latexrefman/2021q1/000668.html); [LaTeX help ltx-432](https://www.stat.cmu.edu/~brian/latex/latex/ltx-432.html)
- CVPR kit: "The space after \eg, meaning 'for example', should not be a sentence-ending space... The provided `\eg` macro takes care of this." `\etal` handles double periods at sentence end. Use "et al." only for 3+ authors ("Alpher \etal~\cite{Alpher03}" is wrong if that paper has two authors). The kit defines `\eg \Eg \ie \Ie \etc \vs \etal` (italic, with `\onedot`). — [CVPR kit sec/1_intro.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/1_intro.tex); [cvpr.sty](https://github.com/cvpr-org/author-kit/blob/main/cvpr.sty)
- CVPR kit: number all sections and displayed equations, because readers must be able to refer to any equation. Use `\cref{...}` (and `\Cref` at sentence start) for figures, tables, equations and sections. Multiple targets are allowed: `\cref{fig:a,fig:b}`. — [CVPR kit sec/1_intro.tex, sec/2_formatting.tex](https://github.com/cvpr-org/author-kit)
- CVPR kit: in math, multi-letter identifiers should be `\mathit{conf}_a`, not `conf_a`, which typesets as a product of letters (TeXbook p.165). — [CVPR kit sec/1_intro.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/1_intro.tex)
- CVPR kit: hyperref is "strongly recommended", loaded as `\usepackage[pagebackref,breaklinks,colorlinks,allcolors=cvprblue]{hyperref}`. Additional packages go in the preamble *before* hyperref. If hyperref is toggled, delete `*.aux`. — [CVPR kit main.tex](https://github.com/cvpr-org/author-kit/blob/main/main.tex)
- ICLR 2026 / NeurIPS: citations use natbib author-year. Use `\citet{}` when the authors are part of the sentence ("See \citet{Hinton06}") and `\citep{}` otherwise. References are alphabetical, and any consistent style is acceptable. — [iclr2026_conference.tex](https://github.com/ICLR/Master-Template/blob/master/iclr2026/iclr2026_conference.tex); [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- CVPR: numbered citations in square brackets in 9-pt Times; multiple citations in numerical order (handled by the template's `ieeenat_fullname.bst` + natbib). — [CVPR kit sec/2_formatting.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/2_formatting.tex)
- NeurIPS: "display math in bare TeX commands will not create correct line numbers for submission". Use LaTeX environments, not `$$...$$`. — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- Heading capitalization differs by venue:
  - CVPR: "Initially capitalize only the first word of section titles and first-, second-, and third-order headings". Title in title case.
  - ICLR: headings in small caps. Figure and table captions lower case except the first word and proper nouns.
  - NeurIPS: same caption rule as ICLR.
  — [CVPR kit](https://github.com/cvpr-org/author-kit/blob/main/sec/2_formatting.tex); [ICLR 2026 tex](https://github.com/ICLR/Master-Template/blob/master/iclr2026/iclr2026_conference.tex)
- CVPR: avoid footnotes, or use them sparingly. — [CVPR kit sec/2_formatting.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/2_formatting.tex)

### Inferences
- Log-based audit (run `latexmk -pdf` and then grep the `.log`):
  - `Overfull \hbox`: fix anything over about 1pt. Common causes are long URLs/`\texttt`, wide tables and unbreakable math.
  - `Underfull \hbox (badness 10000)`: often comes from `\\` in paragraphs.
  - `LaTeX Warning: Reference .* undefined`, `Citation .* undefined`, `Label .* multiply defined`, `There were undefined references`, `Rerun to get cross-references right`.
  - `Float too large`, and `h float specifier changed to ht`.
- Dashes:
  - hyphen `-` for compounds ("state-of-the-art method").
  - en-dash `--` for ranges ("pages 3--5", "2019--2026").
  - em-dash `---` for parenthetical breaks. The CVPR kit itself uses `---` unspaced and `---` with spaces in different places; just be consistent.
  - Use `$-$` or `\textminus` for negative numbers in text and tables.
- Units: use siunitx `\SI{3.2}{\metre}` / `\qty{3.2}{\metre}` (v3) or at least `3.2~m` with a tie. Never put a unit in italic math (`$3.2 m$` is wrong).
- Prefer `\eqref{eq:x}` (amsmath, adds parentheses) or `\cref{eq:x}` consistently. Do not mix "Eq. 3", "Equation (3)" and "(3)".
- Load `cleveref` after `hyperref` (well-known load-order requirement; not verified from a fetched source in this session).
- `\citet` vs `\citep` misuse is the most common natbib error. With numeric styles (CVPR), `\citet` gives "Alpher et al. [3]". Do not write "[3] showed".
- Float placement: use `[t]` or `[tb]` (all kits' examples use `[t]`). Avoid `[h]` alone and `\vspace` hacks. In two-column CVPR, use `figure*`/`table*` for full width; these can only go at the top of a page.

### Gaps
- chktex and lacheck are not installed in this environment (`pdffonts` is), so they could not be run here. Install them with `apt install chktex lacheck`.
- No fetched TeX.SE canonical answer on `\eqref` vs `\cref` or cleveref load order.

---

## 4. Venue requirements (CVPR 2026, NeurIPS 2026, ICLR 2026)

### Takeaway
- CVPR 2026: 8 pages excluding references, two-column `cvpr.sty` in `[review]` mode with ruler, strict anonymity (no identifying links, no acknowledgments), supplementary can be appended to the same PDF via `\maketitlesupplementary`, and a mandatory Compute Reporting Form.
- NeurIPS 2026: 9 content pages, and references, acknowledgments, checklist and appendices do not count. Use `neurips_2026.sty` unmodified; the default option is anonymous with line numbers. The checklist is mandatory, appendices go in the same PDF, and the PDF must have only Type 1 / embedded TrueType fonts.
- ICLR 2026: 9 pages at submission (10 at rebuttal/camera-ready), unlimited references; ethics and reproducibility statements are optional and do not count. Double-blind with desk rejection for identity leaks, and significant LLM use must be disclosed.

### Cited Findings
CVPR 2026
- "Papers, excluding the references section, must be no longer than eight pages... no limit on the length of the references section... Overlength papers will simply not be reviewed", including papers with altered margins or formatting. — [CVPR kit sec/1_intro.tex @ CVPR2026 tag](https://github.com/cvpr-org/author-kit/releases/tag/CVPR2026-v1(latex))
- Layout: two-column, text area 6 7/8 × 8 7/8 in, columns 3 1/4 in, 10-pt Times main text, fully justified, no extra blank lines between paragraphs. The review version has page numbers and a ruler (line numbers); the camera-ready has neither. `\usepackage[review]{cvpr}` is for review and `\usepackage{cvpr}` for camera-ready. — [CVPR kit sec/2_formatting.tex, main.tex](https://github.com/cvpr-org/author-kit)
- The 2026 kit still asked for the Paper ID in the review copy; the 2027 kit removed the Paper ID "to reduce the risk of leaking IDs". The diff between the CVPR2026 tag and HEAD is only that and one example sentence. — [author-kit git history](https://github.com/cvpr-org/author-kit)
- Blind review: cite your own prior work in the third person ("as Smith and Jones show in [7]"), never "our previous work [Anonymous]". Do not name restricted, institution-specific tools in an identifying way. No acknowledgments in the review copy. Parallel submissions or tech reports must be anonymized and supplied as supplementary material, and the paper must stand on its own. Do not mention your own challenge participation. — [CVPR kit sec/1_intro.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/1_intro.tex)
- Official CVPR 2026 page (search snippet): supplementary must not identify the authors, so anonymize demo videos and attached papers. Acknowledgments must not identify (co-workers, grant IDs). Links to websites that identify authors are prohibited, with rejection without review. External links that expand content (webpages, images, videos) are not allowed in the paper, supplementary or rebuttal. — [CVPR 2026 Author Guidelines](https://cvpr.thecvf.com/Conferences/2026/AuthorGuidelines)
- Compute Reporting Form is mandatory for CVPR 2026, due with supplementary materials, and does not affect acceptance (search snippet). — [CVPR 2026 Compute Reporting](https://cvpr.thecvf.com/Conferences/2026/ComputeReporting)
- CVPR 2026 AC guide (search snippet): stricter author LLM-usage policies; ACs flag papers with significant undisclosed LLM use. — [CVPR 2026 AC Guides](https://cvpr.thecvf.com/Conferences/2026/ACGuides)
- Supplementary: the kit's `X_suppl.tex` compiles the supplementary after the main paper (`\clearpage\setcounter{page}{1}\maketitlesupplementary`) so cross-references work. Split pages off for upload if required. — [CVPR kit sec/X_suppl.tex](https://github.com/cvpr-org/author-kit/blob/main/sec/X_suppl.tex)

NeurIPS 2026
- "Papers may only be up to nine pages long, including figures. Papers that exceed the page limit will not be reviewed... Additional pages containing acknowledgments, references, checklist, and optional technical appendices do not count as content pages." — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- Reviewer guidelines (search snippet) tolerate up to 5 lines over the limit. Main content runs from Introduction through Conclusion/Discussion/Limitations/Future Work. — [NeurIPS 2026 E&D extended reviewer guidelines](https://neurips.cc/Conferences/2026/EvaluationsDatasetsExtendedReviewerGuidelines)
- Style options: default = main track, double-blind, line numbers. Track options: `main`, `position`, `eandd`, `creativeai`, `sglblindworkshop`, `dblblindworkshop`. Add `final` after acceptance only. `preprint` gives a non-anonymized arXiv version ("do not say which conference it was submitted to"). `nonatbib` handles package clashes. Do not refer to the line numbers in the text. — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- Self-citation of unpublished work: use "A. Anonymous" and include the anonymized copy in the supplementary. Acknowledgments go in the `ack` environment, which is auto-hidden in the submission. — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- Appendices go in the same PDF after `\appendix`. "do not upload a separate PDF file for the appendix". A ZIP is allowed for videos and code. Appendices have no page limit, but "The paper must be able to stand alone without the appendix; ... adding critical experiments that support the main claims to an appendix is inappropriate." The checklist (`\input{checklist.tex}`) follows. Position papers need no checklist (search snippet). — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex); [NeurIPS 2026 Call for Position Papers](https://neurips.cc/Conferences/2026/CallForPositionPapers)
- PDF: US Letter paper; "Your PDF file must only contain Type 1 or Embedded TrueType fonts"; check with `pdffonts`; use `amsfonts`, not `bbold` (bitmap). Files with Type 3 or non-embedded fonts will be sent back. — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- Anonymous code: use an anonymization service (e.g. anonymous GitHub) for double-blind submissions (search snippet of E&D FAQ). — [NeurIPS 2026 E&D FAQ](https://neurips.cc/Conferences/2026/EvaluationsDatasetsFAQ)
- Microsoft Word is not accepted; only `neurips_2026.sty` (search snippet). — [NeurIPS 2026 Main Track Handbook](https://neurips.cc/Conferences/2026/MainTrackHandbook)

ICLR 2026
- "strict upper limit of 9 pages for the main text of the initial submission, with unlimited additional pages for citations. This limit will be expanded to 10 pages for rebuttal/camera ready." Text block 5.5 × 9 in, 10-pt Times, paragraphs separated by half a line with no indent. Insert `\iclrfinalcopy` for camera-ready. "Tweaking the style files may be grounds for rejection." — [iclr2026_conference.tex](https://github.com/ICLR/Master-Template/blob/master/iclr2026/iclr2026_conference.tex)
- Author guide (search snippet): main text over the limit leads to desk rejection. The ethics statement (≤1 page) and reproducibility statement are optional and do not count. Revealing author identity in the main text or supplementary leads to desk rejection. Your own arXiv papers can be cited in the third person. Supplementary is due with the paper. — [ICLR 2026 Author Guide](https://www.iclr.cc/Conferences/2026/AuthorGuide)
- LLM policy: if LLMs played a significant role in ideation or writing, add a separate LLM-usage section (it can go in the appendix and does not count). Undisclosed extensive LLM use leads to desk rejection. — [ICLR 2026 Author Guide](https://www.iclr.cc/Conferences/2026/AuthorGuide); [ICLR blog: LLM policies 2026](https://blog.iclr.cc/?p=1046); [ICLR 2026 response to LLM-generated papers](https://blog.iclr.cc/2025/11/19/iclr-2026-response-to-llm-generated-papers-and-reviews/)
- The template bundles `math_commands.tex` (Goodfellow et al. notation; optional). Acknowledgments are an unnumbered third-level heading at the end. US Letter. — [iclr2026_conference.tex](https://github.com/ICLR/Master-Template/blob/master/iclr2026/iclr2026_conference.tex)

### Inferences
- A ~32-page `article`-class paper is not submittable as-is to any of these venues. It must be moved into the venue's style file, with the main text cut to 8 (CVPR) or 9 (NeurIPS/ICLR) pages and the rest moved to appendix or supplementary.
  - NeurIPS and ICLR allow the appendix in the same PDF.
  - CVPR's kit appends the supplementary after the main paper with `\maketitlesupplementary`, but upload practice may require splitting. Verify on the 2026 page.
- Anonymity audit:
  - grep for "our previous", GitHub/Kaggle/personal URLs, institution names, grant numbers and the `\thanks`/acknowledgments section.
  - Check the PDF metadata (`pdfinfo paper.pdf` for Author/Title/Creator) and the metadata of included figure PDFs.
  - Check that `hyperref` `pdfauthor` is unset.
  - Use anonymous repositories for code.
- NeurIPS's rule that critical evidence must not live only in the appendix also serves as a self-check for the other venues.

### Gaps
- Could not fetch the official CVPR 2026 page: supplementary size limit, supplementary deadline, rebuttal length and the exact author-side LLM disclosure rule are unverified. The CVPR 2027 page reportedly requires an LLM Usage Statement; do not assume this for 2026.
- The NeurIPS 2026 template was read from a third-party mirror. The text matches official snippets ("nine pages", "Additional pages containing acknowledgments, references, checklist..."), but the file hash was not verified against neurips.cc.
- No 2026 info found on the NeurIPS supplementary ZIP size limit (100 MB in past years is unverified).

---

## 5. Tools for automated checks

### Takeaway
A practical pipeline:
1. `latexmk -pdf` and grep the `.log` for warnings.
2. `chktex` (typographic lint: ties, spaces, dashes).
3. `lacheck` (an older, complementary lint).
4. `pdffonts` (no Type 3, all `emb yes`).
5. `pdfinfo` (page count and metadata, for anonymity).
6. A spell checker (aspell/hunspell in TeX mode, or codespell).

`pdffonts` is installed here; chktex and lacheck are not.

### Cited Findings
- `pdffonts` lists every font with type, emb, sub. NeurIPS requires only Type 1 or embedded TrueType and names `pdffonts` explicitly. — [neurips_2026.tex (mirror)](https://github.com/mikubaka88/CCFA-Skills/blob/main/ccf-latex-templates/NeurIPS/neurips_2026.tex)
- Publisher preflight checks reject Type 3 fonts. These usually come from figures (matplotlib's default `pdf.fonttype=3`). Fix with `pdf.fonttype: 42`. — [UCSD camera-ready fonts primer](https://sysnet.ucsd.edu/~voelker/primer/final-fonts.html); [matplotlib fonts docs](https://matplotlib.org/stable/users/explain/text/fonts.html)
- Type 42 embedding has had bugs; always verify with `pdffonts` rather than assuming it worked. — [matplotlib issue #18191](https://github.com/matplotlib/matplotlib/issues/18191)
- ChkTeX: a LaTeX semantic checker for missing ties, commands terminated with a space, wrong dash types, intersentence spacing and similar. Configurable via `chktexrc`, with per-line suppression via `% chktex N`. — [ChkTeX home](https://www.nongnu.org/chktex); [ChkTeX manual](https://ctan.ceremade.dauphine.fr/support/chktex/ChkTeX.pdf); [chktex man page](https://dyn.manpages.debian.org/bullseye/chktex/chktex.1.en.html)
- Users report chktex has many false positives (math, macros); triage its output rather than fixing it blindly. — [texhax thread](https://tug.org/pipermail/texhax/2017-April/022649.html)

### Inferences
- Suggested commands:
  - `pdffonts paper.pdf | awk 'NR>2 && ($0 ~ /Type 3/ || $(NF-4)=="no")'`: should print nothing. Column positions vary, so eyeball the output too.
  - `pdfinfo paper.pdf`: check Pages and that Author/Creator do not leak identity.
  - `grep -nE "Overfull|Underfull|undefined|multiply defined|Rerun" paper.log`
  - `chktex -q -n1 -n8 main.tex` (tune the suppressed warnings).
  - `grep -nE " \\\\(ref|cref|cite|eqref)\{" *.tex`: finds a plain space before references (should be `~`; `\cref` and `\citep` in parentheses are often fine without it).
  - `grep -n "\\\\hline\|{|" *.tex`: finds vertical rules and `\hline`.
  - `grep -nE "e\.g\. |i\.e\. |et al\. [a-z]" *.tex`: finds missing `\ ` after abbreviations.
  - `aspell --mode=tex check` or `codespell`.
- For data-generated macros, add a check that every `\newcommand` value used in the text is defined (undefined control sequence errors) and that no number appears twice with different rounding.

### Gaps
- Could not run chktex or lacheck here (not installed). lacheck documentation was not retrieved.
- No source found comparing hunspell, aspell and LanguageTool for LaTeX in 2026.
