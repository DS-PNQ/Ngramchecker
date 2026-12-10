# Standard structure and writing process for an ML / CV research paper (CVPR, ICCV, ECCV, NeurIPS, ICLR)

Context: these notes are for auditing a long (~32-page) paper on UAV visual geo-localization with many pre-registered experiment rounds (C8...C19), including negative results.

Method note: direct page fetches were blocked in this session (neurips.cc, iclr.cc, cvpr.thecvf.com, arxiv.org and university hosts did not resolve), so every finding below comes from search-engine extracts of the named pages, not from reading the full pages. Wording marked as a quote comes from those extracts. Re-check the official 2026 pages directly before relying on exact rule text.

## 1. What each section should contain, and common mistakes

### Takeaway
Across the guides the shape is the same. The abstract and introduction state a specific problem, why it matters, what is new, and a short list of concrete, checkable contributions, each pointing forward to its evidence, all within the first page or two. Related work positions the paper. The method gives enough detail to reproduce the work. Experiments are organized around the claims, with error bars or significance at least for the main claims. A separate limitations section scopes how far the results generalize. The most common mistakes are delaying the point, using vague contributions, overclaiming, and leaving captions or figures that do not stand alone.

### Cited Findings
**Abstract and introduction**
- NeurIPS checklist (Claims item): the main claims in the abstract and introduction must accurately reflect the paper's contributions and scope. They should be "clearly stated in the abstract and introduction, along with any important assumptions and limitations", and claims should match how far the results can be expected to generalize. This wording is from the 2024 checklist; later papers reproduce it — [NeurIPS Paper Checklist Guidelines](https://neurips.cc/public/guides/PaperChecklist)
- Peyton Jones: write the contributions list first, because it drives the whole paper. Contributions should be *refutable*, for example a measured result rather than "it is really cool". Every claim in the introduction should carry a forward reference to the evidence in the body (analysis, theorem, measurement, case study). His seven suggestions: don't wait, write; identify your key idea; tell a story; nail your contributions; related work later; put your readers first; listen to your readers — [Peyton Jones, How to write a great research paper (MSR PDF)](https://microsoft.com/en-us/research/wp-content/uploads/2015/02/simon-peyton-jones_paper.pdf); [MSR resource page](https://www.microsoft.com/en-us/research/academic-program/write-great-research-paper/)
- Widom: a referee often decides to accept or reject by the end of the Introduction. Her notes use the "Stanford InfoLab five-point structure" for introductions (commonly summarized as: the problem, why it is interesting and important, why it is hard, why it has not been solved before, and the key components and results of the proposed approach). One copy says a clear, new, important technical contribution should be stated by the end of page 3. Note: the search extracts confirmed that the five-point structure exists but did not reproduce the list, so the list here is the commonly cited version and is unverified — [Widom, Tips for Writing Technical Papers](https://cs.stanford.edu/people/widom/paper-writing.html)
- Ernst: a common error is diving into the technical approach without first framing the problem and giving motivation and background — [Ernst, How to write a technical paper](https://homes.cs.washington.edu/~mernst/advice/write-technical-paper.html)
- Freeman: the biggest risk is assuming the reviewer will grasp the paper's point without being told, so make it clear up front. "Good writing is mostly rewriting." He dislikes "future work" sections — [Freeman, How to write a good CVPR submission (2014)](https://www.cs.ryerson.ca/~wangcs/resources/How-to-write-a-good-CVPR-submission.pdf); [Freeman, How to write a good research paper (later version)](https://deviparikh.com/citizenofcvpr/static/slides/freeman_how_to_write_papers.pdf)
- Jia-Bin Huang: readers should not have to wait until page 5 to learn what the paper is about. Put a teaser ("WHAT") figure on page 1 showing input, output and key findings. His introduction template uses 3 figures and 5 questions: problem and importance, then the teaser, existing approaches and their shortcomings, a concise novelty statement, and forward references to sections — [Huang, "How to write a paper that looks like a good one?" thread](https://threadreaderapp.com/thread/1437443017510621185.html); [Huang threads index](https://threadreaderapp.com/user/jbhuang0604); [Huang, How to Write a Clear Paper (slides)](https://www.slideshare.net/slideshow/how-to-write-a-clear-paper/111862908)
- Nanda: the paper's core is a short, rigorous, evidence-based narrative with a takeaway readers care about. Readers retain only a few specific, concrete claims, and "you cannot reliably communicate much more." He also breaks down an example abstract sentence by sentence — [Nanda, Highly Opinionated Advice on How to Write ML Papers (2025)](https://www.alignmentforum.org/posts/eJGptPbbFPZGLpjsp/highly-opinionated-advice-on-how-to-write-ml-papers); [EA Forum cross-post](https://forum.effectivealtruism.org/posts/E5qW6SKgpFpSfD5Pp/highly-opinionated-advice-on-how-to-write-ml-papers)
- Steinhardt: avoid vague, defensible filler such as "much recent interest"; he calls it bad writing — [Steinhardt, Advice for Authors](https://jsteinhardt.stat.berkeley.edu/blog/advice-for-authors)

**Related work**
- Peyton Jones: put related work *later* (after the contributions are clear), so it does not stand between the reader and the idea — [Peyton Jones slides](https://course.khoury.northeastern.edu/cs7976f18/Materials/Peyton-Jones%20Slides.pdf)
- Widom: related work can be a subsection at the end of the Introduction or its own Section 2 or 3, depending on the paper — [Widom](https://cs.stanford.edu/people/widom/paper-writing.html)
- Nanda: say clearly what is and is not novel, especially in the introduction and related work, and cite generously — [Nanda](https://www.alignmentforum.org/posts/eJGptPbbFPZGLpjsp/highly-opinionated-advice-on-how-to-write-ml-papers)
- ICLR reviewers ask whether the approach is "well motivated, including being well-placed in the literature" — [ICLR 2026 Reviewer Guide](https://iclr.cc/Conferences/2026/ReviewerGuide)

**Method**
- NeurIPS clarity criterion: "a superbly written paper provides enough information for an expert reader to reproduce its results" — [NeurIPS 2025 Reviewer Guidelines](https://neurips.cc/Conferences/2025/ReviewerGuidelines)
- Lipton & Steinhardt, "mathiness": mathematics that obscures or impresses rather than clarifies, for example by mixing technical and non-technical concepts — [Lipton & Steinhardt, Troubling Trends in ML Scholarship (arXiv 1807.03341)](https://arxiv.org/abs/1807.03341v2); [ACM Queue version](https://queue.acm.org/detail.cfm?id=3328534)
- Huang: use an overview figure that summarizes the whole pipeline. Avoid JPEG for figures (compression artifacts); use PNG or PDF — [Huang slides](https://www.slideshare.net/slideshow/how-to-write-a-clear-paper/111862908)

**Experiments**
- NeurIPS checklist (statistical significance): answering "yes" is appropriate when results have error bars, confidence intervals or significance tests "at least for the experiments that support the main claims". Authors should state what variability the error bars capture (seeds, splits, etc.). "No" is acceptable with a justification, such as compute cost (2021 wording) — [NeurIPS 2021 checklist](https://neurips.cc/Conferences/2021/PaperInformation/PaperChecklist); [NeurIPS checklist guidelines](https://neurips.cc/public/guides/PaperChecklist)
- Lipton & Steinhardt, "failure to identify the sources of empirical gains": for example, crediting architectural changes for a gain that actually comes from hyperparameter tuning. Ablations should isolate the source of each gain — [Lipton & Steinhardt](https://arxiv.org/abs/1807.03341v2)
- Nanda: experiments are the main evidence in ML; red-team them aggressively, because that protects against elegant but false narratives — [Nanda](https://www.alignmentforum.org/posts/eJGptPbbFPZGLpjsp/highly-opinionated-advice-on-how-to-write-ml-papers)
- CVPR 2025 reviewer guidelines: a method that does not beat state-of-the-art accuracy on an existing benchmark "is not grounds for rejection by itself" — [CVPR 2025 Reviewer Guidelines](https://cvpr.thecvf.com/Conferences/2025/ReviewerGuidelines)
- Freeman (2018) and Huang: captions should be self-contained and say what the reader should notice — [Freeman slides](https://deviparikh.com/citizenofcvpr/static/slides/freeman_how_to_write_papers.pdf); [Huang thread](https://threadreaderapp.com/thread/1437443017510621185.html)

**Limitations and conclusion**
- NeurIPS checklist: authors are "encouraged to create a separate 'Limitations' section". They should reflect on the scope of their claims, for example if the approach was tested on only a few datasets or with a few runs — [NeurIPS Paper Checklist Guidelines](https://neurips.cc/public/guides/PaperChecklist)
- NeurIPS checklist (2024 wording) asks whether the paper discusses the limitations of the work. The claim that reviewers are told "not to penalize honest limitations" was found only in a third-party summary, not confirmed in official text — [third-party checklist summary](https://cdn.jsdelivr.net/npm/claude-code-skills@0.5.0/data/skills/ml-paper-writing/references/checklists.md); [NeurIPS checklist](https://neurips.cc/public/guides/PaperChecklist)
- Freeman: dislikes "future work" sections, so a conclusion should restate what was shown, not list wishes — [Freeman 2014](https://www.cs.ryerson.ca/~wangcs/resources/How-to-write-a-good-CVPR-submission.pdf)

### Inferences
- For the UAV paper: the abstract and introduction should state the strongest *supported* result plus the scope (which flights or datasets, whether GPS/yaw priors are used). The contribution list should be refutable bullets, each with a forward reference to a table or section. If the headline is that several pre-registered ideas did *not* help, that is itself a legitimate contribution: NeurIPS says originality can be "novel insights by evaluating existing methods", and CVPR says not beating SOTA is not by itself grounds for rejection.
- A ~32-page document cannot be a single conference submission in its current form. Pages 1–8/9 must carry the whole argument; everything else is supplementary material that reviewers are not required to read (see Section 4).
- Each negative result should name the hypothesis, the pre-registered endpoint, the observed effect with its uncertainty, and a hedged interpretation. This follows Lipton & Steinhardt's line between explanation and speculation.

### Gaps
- Full text of Durand's "Notes on writing" could not be retrieved; only its existence is confirmed — [Durand homepage](https://people.csail.mit.edu/fredo/index.html)
- Widom's exact five-point list was not visible in the search extracts.

## 2. Aligning claims with evidence (claim–evidence mapping, avoiding overclaiming, hedging)

### Takeaway
The consensus method is to (a) write explicit, refutable claims, (b) map each claim to a specific piece of evidence in the body (forward references), (c) match the strength of the wording to the strength of the evidence, and (d) keep speculation clearly separate from explanation. Reviewer forms check this directly ("Does the paper support the claims?", NeurIPS "Quality", NeurIPS checklist Claims item).

### Cited Findings
- Peyton Jones: check every introduction claim against the body, using forward references to the supporting evidence — [Peyton Jones PDF](https://microsoft.com/en-us/research/wp-content/uploads/2015/02/simon-peyton-jones_paper.pdf)
- Nanda: match how strongly a claim is stated to the strength of its evidence. Stronger claims make more interesting papers but need higher standards of evidence, so resist overclaiming. He distinguishes claim types (existence proofs, systematic claims, hedged claims) — [Nanda](https://www.alignmentforum.org/posts/eJGptPbbFPZGLpjsp/highly-opinionated-advice-on-how-to-write-ml-papers)
- Lipton & Steinhardt (ICML 2018 Debates; CACM/Queue 2019) list four troubling trends: (1) failing to distinguish explanation from speculation; (2) failing to identify the sources of empirical gains; (3) mathiness; (4) misuse of language (suggestive terms of art with colloquial connotations, overloaded technical terms). They stress that showing one pattern "doesn't make a paper bad" and include their own work as examples — [arXiv 1807.03341](https://arxiv.org/abs/1807.03341v2); [ACM Queue](https://queue.acm.org/detail.cfm?id=3328534)
- NeurIPS checklist: claims should reflect how far results can be expected to generalize, with assumptions and limitations stated alongside them — [NeurIPS checklist](https://neurips.cc/public/guides/PaperChecklist)
- ICLR reviewer guide asks "Does the paper support the claims?", meaning whether theoretical or empirical results are correct and scientifically rigorous (wording seen in the 2022 guide and the newer guidelines page) — [ICLR 2022 Reviewer Guide](https://iclr.cc/Conferences/2022/ReviewerGuide); [ICLR 2027 Reviewer Guidelines](https://www.iclr.cc/Conferences/2027/ReviewerGuidelines)
- NeurIPS 2026 Quality: is the submission technically sound, and are claims well supported by theory or experiments? — [NeurIPS 2026 Reviewer Guidelines](https://neurips.cc/Conferences/2026/ReviewerGuidelines)

### Inferences
- A practical audit tool: a table with columns *claim (verbatim, with location) → evidence (table/figure/section) → strength (pre-registered confirmatory / exploratory / anecdotal) → wording check*. Any claim with no evidence row is deleted or hedged. Any result that is exploratory or post hoc, for example outside the pre-registered C-round endpoints, should be labelled as such.
- Watch for language misuse, such as "robust", "solves", "SOTA" or "generalizes" when only a few flights were tested, and for gains credited to a module when an ablation does not isolate it. Both match Lipton & Steinhardt patterns.

### Gaps
- No official venue document defines a formal claim–evidence matrix; the matrix above is a synthesis of the guides.

## 3. Recommended writing and revision workflow

### Takeaway
Experienced authors recommend writing early (writing as part of the research), starting from the key idea and contribution list, then iterating abstract → outline → introduction → full draft, with figures (especially the teaser and overview) planned early. Get feedback at each stage from readers who have not seen the work, and red-team the evidence. Then review the paper as a reviewer would, against the venue checklist.

### Cited Findings
- Peyton Jones: "Don't wait: write"; writing is a main way of *doing* research, not just reporting it. Identify the key idea; nail the contributions first; "listen to your readers" by getting feedback from fresh readers (each reader can only read the paper for the first time once) — [Peyton Jones PDF](https://microsoft.com/en-us/research/wp-content/uploads/2015/02/simon-peyton-jones_paper.pdf)
- Nanda: write iteratively (abstract, then bullet-point outline, then introduction, then full draft) and get feedback at each stage. Red-team the experiments — [Nanda](https://www.alignmentforum.org/posts/eJGptPbbFPZGLpjsp/highly-opinionated-advice-on-how-to-write-ml-papers)
- Freeman: start writing early; "good writing is mostly rewriting" — [Freeman 2014](https://www.cs.ryerson.ca/~wangcs/resources/How-to-write-a-good-CVPR-submission.pdf)
- Huang: plan the introduction around 3 figures (teaser "WHAT" figure first). Put figures and tables at the top of pages; give captions and paragraphs bold titles so the structure can be skimmed — [Huang thread](https://threadreaderapp.com/thread/1437443017510621185.html)
- Steinhardt wrote his advice after reading many ICML papers and noticing the same feedback recurring, which effectively makes it a reviewer-perspective checklist — [Steinhardt](https://jsteinhardt.stat.berkeley.edu/blog/advice-for-authors)
- Farquhar's "How to Write ML Papers" and Foerster's "How to ML Paper" guide are further practitioner guides that cite Steinhardt — [Foerster, How to ML Paper](https://docs.google.com/document/d/16R1E2ExKUCP5SlXWHr-KzbVDx9DBUclra-EbU8IB-iE/mobilebasic); [Farquhar PDF mirror](https://phomarkon.github.io/assets/pipeline/pdfs/how-to-write-ml-papers-farquhar.pdf)
- NeurIPS requires the paper checklist. A NeurIPS'24 experiment found that an LLM checklist assistant helped some authors revise, though the effects could not be causally attributed — [Usefulness of LLMs as an Author Checklist Assistant (arXiv 2411.03417)](https://arxiv.org/html/2411.03417v2)

### Inferences
- Reviewer-perspective self-review = answer the ICLR four questions and the NeurIPS Quality/Clarity/Significance/Originality questions about your own draft, then go through the NeurIPS checklist (claims, limitations, error bars, reproducibility) item by item.

### Gaps
- No source quantified how much internal review improves acceptance; the advice is experiential.

## 4. Organizing many sequential experiment rounds (C8…C19): main text vs appendix, page limits

### Takeaway
Venue rules force the argument into 8 (CVPR) or 9 (NeurIPS/ICLR) pages. The appendix or supplement is unlimited but explicitly optional for reviewers. The main text should therefore be organized by *claims or research questions*, not chronologically by round, and the full round-by-round log belongs in a structured appendix.

### Cited Findings
- CVPR 2026: 8 pages including figures and tables; extra pages may contain only references. The supplement is a separate PDF, and putting supplementary content in the main PDF can lead to rejection. Camera-ready extra pages: sources conflict (+1 vs +2, unverified) — [CVPR 2026 Author Guidelines (translated mirror)](https://cvpr-thecvf-com.translate.goog/Conferences/2026/AuthorGuidelines?_x_tr_sl=en&_x_tr_tl=es&_x_tr_hl=es&_x_tr_pto=tc); [CVPR 2026 LaTeX author guide](https://de.overleaf.com/latex/templates/cvpr-2026-submission-template/rdtrwgypxxzb.pdf); [author-kit supplementary notes (third-party)](https://deepwiki.com/cvpr-org/author-kit/2.2.3-supplementary-material)
- CVPR 2025 reviewer FAQ: the supplement is for "details of derivations and results that do not fit within the paper"; reviewers consult it "only if you think it is helpful" — [CVPR 2025 Reviewer Guidelines](https://cvpr.thecvf.com/Conferences/2025/ReviewerGuidelines)
- ICLR 2026: main text ≤ 9 pages at submission, 10 for rebuttal and camera-ready, strictly enforced. References excluded; the appendix can be any length, but reviewers are not required to read it — [ICLR 2026 Author Guide](https://iclr.cc/Conferences/2026/AuthorGuide)
- NeurIPS 2026: 9 content pages (10 camera-ready), with references, appendix and checklist not counted. This comes from a third-party submission guide, not verified against the official call for papers — [serre-ai NeurIPS 2026 submission guide (third-party)](https://github.com/serre-ai/research/blob/main/docs/submission-guides/neurips-2026.md)
- CVPR rebuttal is limited to one page (third-party summary) — [author-kit submission guidelines (third-party)](https://deepwiki.com/cvpr-org/author-kit/5-submission-guidelines)

### Inferences
- Suggested layout for the UAV paper:
  - **Main text:** problem and setting, then method, then a *summary table of all pre-registered rounds* (round, hypothesis, pre-registered primary endpoint, result with CI, verdict: confirmed / null / harmful), then 2–3 in-depth analyses supporting the main claims, then limitations.
  - **Appendix:** one subsection per round C8…C19 with a fixed template (pre-registration link or commit hash, frozen parameters, development protocol, evaluation, outcome, deviations), plus extra figures and derivations.
- Organizing the main text by question ("Does heading search help?", "Does a coarse prior help?") rather than by round number keeps it readable. The round IDs become labels in the summary table.
- Negative results stay in the main text when they bear on a claim, compressed into the summary table. Lipton & Steinhardt's "sources of empirical gains" point argues for keeping them visible, because they show what does *not* drive performance.

### Gaps
- No official 2026 guidance was found on presenting pre-registered experiment series or negative results at these venues. Workshops such as "I Can't Believe It's Not Better" exist but were not researched here.

## 5. What reviewer guidelines say they check (CVPR, NeurIPS, ICLR)

### Takeaway
All three venues check (i) a clearly stated problem and contribution, (ii) motivation and placement relative to prior work, (iii) whether the claims are supported (soundness, rigor, reproducibility), and (iv) significance. NeurIPS and CVPR both say novelty is not the only value and that missing SOTA is not, by itself, a reason to reject.

### Cited Findings
- **ICLR (2020–2026):** reviewers answer four key questions: "1. What is the specific question and/or problem tackled by the paper? 2. Is the approach well motivated, including being well-placed in the literature?" plus (from earlier guides) 3. Does the paper support the claims? 4. What is the significance of the work? Questions 3–4 were confirmed in the 2022 and newer guide wording but not in the 2026 extract — [ICLR 2026 Reviewer Guide](https://iclr.cc/Conferences/2026/ReviewerGuide); [ICLR 2023 Reviewer Guide](https://iclr.cc/Conferences/2023/ReviewerGuide); [ICLR 2022 Reviewer Guide](https://iclr.cc/Conferences/2022/ReviewerGuide)
- **ICLR 2025:** LLMs are allowed as a general-purpose assistive tool (for reviewers). The 2027 guide warns that LMs make it easy to generate exhaustive reviews — [ICLR 2025 Reviewer Guide](https://www.iclr.cc/Conferences/2025/ReviewerGuide); [ICLR 2027 Reviewer Guidelines](https://www.iclr.cc/Conferences/2027/ReviewerGuidelines)
- **NeurIPS 2026 criteria:** Quality (technically sound, claims supported); Clarity ("measured in relation to an ML audience"); Significance (impact on an important use case or the broader community; "novel ideas that are simple to apply in practice may be especially valuable"); Originality ("does not necessarily require introducing an entirely new method… novel insights by evaluating existing methods… is also equally valuable"; is it clear how the work differs from prior contributions, with citations?) — [NeurIPS 2026 Reviewer Guidelines](https://neurips.cc/Conferences/2026/ReviewerGuidelines)
- **NeurIPS 2025 Clarity:** "Does it adequately inform the reader? … enough information for an expert reader to reproduce its results" — [NeurIPS 2025 Reviewer Guidelines](https://neurips.cc/Conferences/2025/ReviewerGuidelines)
- **NeurIPS:** ACs and reviewers refer to the mandatory paper checklist (claims, limitations, error bars, reproducibility, etc.). One third-party guide says omitting it can lead to desk rejection — [NeurIPS 2025 AC Guidelines](https://nips.cc/Conferences/2025/AC-Guidelines); [NeurIPS checklist](https://neurips.cc/public/guides/PaperChecklist); [serre-ai guide](https://github.com/serre-ai/research/blob/main/docs/submission-guides/neurips-2026.md)
- **CVPR 2025:** not exceeding SOTA "is not grounds for rejection by itself"; the supplement is optional for reviewers — [CVPR 2025 Reviewer Guidelines](https://cvpr.thecvf.com/Conferences/2025/ReviewerGuidelines)
- **CVPR 2026:** a review claim that the work "has been done before" MUST cite specific references and explain how closely they relate. Short reviews are "enigmatic and so unhelpful". The training material warns against the "novelty fallacy" (equating novelty with quality) and asks reviewers to balance novelty with significance — [CVPR 2026 Reviewer Guidelines](https://cvpr.thecvf.com/Conferences/2026/ReviewerGuidelines); [CVPR 2026 Reviewer Training Material](https://cvpr.thecvf.com/Conferences/2026/ReviewerTrainingMaterial)
- **CVPR 2016 (older):** it is "Not OK" to treat arXiv as the standard for state of the art, because arXiv is not reviewed — [CVPR 2016 Reviewer Guidelines](https://cvpr2016.thecvf.com/submission/main_conference/reviewer_guidelines)
- CVPR 2019 PCs' "How to write good reviews" deck is a further reference (not read here) — [How to Review for CVPR (2019 PCs)](https://www.cs.ryerson.ca/~wangcs/resources/How-to-Review-for-CVPR.pdf)

### Inferences
- A paper built on pre-registered, honestly reported negative results fits the NeurIPS originality language ("insights by evaluating existing methods") and the CVPR "SOTA not required" stance. It still has to pass Quality (claims supported, error bars) and Clarity (reproducible, readable in 8–9 pages).
- ICCV/ECCV were not searched separately. They are run by the same CVF/ECVA community and typically use CVPR-like 8-page rules (assumption, not verified for 2025/2026).

### Gaps
- Full official 2026 texts (NeurIPS checklist 2026 version, ICLR 2026 questions 3–4, CVPR 2026 camera-ready page count, ICCV 2025 / ECCV 2026 rules) were not verified because the official sites could not be fetched from this session; neurips.cc, iclr.cc, cvpr.thecvf.com and arxiv.org would need to be allowed in network settings to verify them.
