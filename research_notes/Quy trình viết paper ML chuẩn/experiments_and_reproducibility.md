# Experiments and Reproducibility: Reporting Standards for ML/CV Papers (as of Dec 2026)

Access note: neurips.cc and arxiv.org could not be fetched in this session (blocked by the network sandbox). The NeurIPS checklist text below is quoted from a checklist reproduced verbatim in an arXiv paper posted in Nov 2026 (arXiv 2611.09614), read through the Lacuna full-text tool. ICLR/CVPR/ICML details come from search-result snippets of the official pages, not full page reads. Treat venue-year specifics as "verify on the official page before submission".

## 1. What the NeurIPS Paper Checklist requires; ICLR, CVPR, ICML analogues

### Takeaway
The current NeurIPS checklist has 16 items. Each is answered [Yes]/[No]/[N/A] with a justification, usually pointing to sections. Item 7 (statistical significance) is the most relevant to this audit. It requires error bars, CIs or tests for at least the main claims, plus a statement of the source of variability, the computation method, the assumptions, and whether SD or SE is shown. [No] is acceptable on code release (item 5) but "will not be perceived well" on claims (item 1) and reproducibility (item 4). ICLR uses optional but recommended reproducibility and ethics statements and requires LLM disclosure. CVPR relies on a reproducibility checklist and an LLM FAQ. ICML weighs reproducibility and code in decisions and requires an impact statement.

### Cited Findings
**NeurIPS checklist (verbatim guidelines, as reproduced in a Nov 2026 paper)**: [arXiv 2611.09614 via Lacuna](https://lacuna.tiptreesystems.com/work/know-what-you-need-efficient-activation-checkpointing)
- **Format:** each item has a Question, an Answer ([Yes]/[No]/[N/A]) and a Justification. In the source paper, Justifications point to sections or appendices. The checklist itself says to answer [No] honestly where it applies (for example, the paper answers [No] on item 7 because it has "single training runs").
- **1 Claims:** the abstract and intro must state the claims, "including the contributions made in the paper and important assumptions and limitations". The claims "should match theoretical and experimental results, and reflect how much the results can be expected to generalize to other settings". Aspirational goals are fine if they are clearly marked as not attained.
- **2 Limitations:** a separate "Limitations" section is encouraged. It should cover strong assumptions and robustness to violations, and the scope of claims ("e.g., if the approach was only tested on a few datasets or with a few runs"). It should also cover factors that influence performance (the example given is image resolution and lighting), computational efficiency and scaling, and privacy and fairness. "Reviewers will be specifically instructed to not penalize honesty concerning limitations."
- **3 Theory assumptions and proofs:** "the full set of assumptions and a complete (and correct) proof". Theorems, formulas and proofs should be "numbered and cross-referenced". Assumptions should be "clearly stated or referenced in the statement of any theorems". Proofs may sit in the supplement, but then "a short proof sketch to provide intuition" is encouraged. "Any informal proof provided in the core of the paper should be complemented by formal proofs provided in appendix." Lemmas a proof relies on should be "properly referenced".
- **4 Experimental result reproducibility:** the paper must disclose all information needed to reproduce the main results, "regardless of whether the code and data are provided or not". NeurIPS "does not require releasing code" but "does require all submissions to provide some reasonable avenue for reproducibility".
- **5 Open access to data and code:** "[No] is an acceptable answer. Papers cannot be rejected simply for not including code, unless this is central to the contribution." Instructions should give the "exact command and environment" and data access and preparation steps (raw, preprocessed, intermediate, generated). The paper should provide "scripts to reproduce all experimental results for the new proposed method and baselines". If only a subset is reproducible, it should "state which ones are omitted from the script and why". Assets must be anonymized at submission.
- **6 Experimental setting/details:** data splits, hyperparameters, "how they were chosen", optimizer. The main paper must have enough detail to make sense of the results; the full details can go in an appendix, the code or the supplement.
- **7 Experiment statistical significance:** answer [Yes] "if the results are accompanied by error bars, confidence intervals, or statistical significance tests, at least for the experiments that support the main claims". The paper must state "the factors of variability that the error bars are capturing (… train/test split, initialization, random drawing of some parameter, or overall run …)" and the method of calculation ("closed form formula, call to a library function, bootstrap, etc."). It must give the assumptions ("e.g., Normally distributed errors") and say "whether the error bar is the standard deviation or the standard error of the mean". "It is OK to report 1-sigma error bars, but one should state it… preferably report a 2-sigma error bar than state that they have a 96% CI, if the hypothesis of Normality of errors is not verified" (sic, "96%"). For asymmetric distributions, do not show symmetric bars that go out of range "(e.g., negative error rates)". The text must explain how error bars were computed and reference the figures and tables that show them.
- **8 Compute resources:** the type of worker (CPU/GPU, cluster or cloud), memory and storage, compute per run and total. The paper should also say "whether the full research project required more compute than the experiments reported (e.g., preliminary or failed experiments…)".
- **9 Code of Ethics:** the work must conform to the NeurIPS Code of Ethics. Any deviation must be explained.
- **10 Broader impacts:** positive and negative impacts, plus mitigations. A generic algorithm does not need to discuss far-fetched misuse, but "if there is a direct path to any negative applications, the authors should point it out" (e.g., surveillance).
- **11 Safeguards:** for high-risk released models or scraped datasets.
- **12 Licenses for existing assets:** cite the original paper, state "which version of the asset is used", a URL, and the license name "(e.g., CC-BY 4.0)". For scraped data, give the source's copyright and terms of service. For re-packaged data, give both the original and the derived license.
- **13 New assets:** documentation through "structured templates" (training, license, limitations), consent, and anonymization at submission.
- **14 and 15 Human subjects and IRB:** participant instructions and compensation (at least minimum wage), risks, and IRB approval or equivalent.
- **16 Declaration of LLM usage:** describe LLM use "if it is an important, original, or non-standard component of the core methods". Use only for "writing, editing, or formatting purposes" that does not affect methodology, rigor or originality does not need to be declared. The item refers to the LLM policy in the NeurIPS handbook.
- In the 2025 NeurIPS LLM policy, authors remain fully responsible for all content, including references. Unverified LLM-generated references can count as a violation. The 2026 checklists of some papers point to neurips.cc/Conferences/2026/LLM. — [NeurIPS 2025 LLM policy (search snippet)](https://neurips.cc/Conferences/2025/LLM)

**ICLR (2026):**
- The ethics and reproducibility statements are optional but recommended. The ethics statement goes at the end of the main text (up to one page). The reproducibility statement should point to the sections, appendices and supplements that support reproducibility rather than restate the methods. — [ICLR 2026 Author Guide](https://www.iclr.cc/Conferences/2026/AuthorGuide)
- A separate LLM-usage section is required when an LLM played a significant role in ideation or writing. It can go in the appendix and does not count toward the page limit. Not disclosing significant use can lead to desk rejection. An LLM-produced falsehood, plagiarism or misrepresentation counts as a Code of Ethics violation by the authors. — [ICLR 2026 Author Guide](https://www.iclr.cc/Conferences/2026/AuthorGuide); [ICLR LLM policy blog](https://blog.iclr.cc/?p=1046); [ICLR LLM FAQ](https://iclr.cc/FAQ/LLM)

**CVPR (2026):**
- The main paper is 8 pages including figures and tables. Review is double-blind. The author guidelines point to an LLM-usage FAQ, which I could not read. Area chairs (ACs) are told to flag papers with "significant LLM usage not disclosed". Reviewers are barred from feeding submissions into LLMs, and violators may be barred from submitting for two years. The 2026 reviewer policy adds language on prompt injection. — [CVPR 2026 Author Guidelines](https://cvpr.thecvf.com/Conferences/2026/AuthorGuidelines); [CVPR 2026 Reviewer Guidelines](https://cvpr.thecvf.com/Conferences/2026/ReviewerGuidelines); [CVPR 2026 AC Guides](https://cvpr.thecvf.com/Conferences/2026/ACGuides)
- Reviewers are told to view reproducibility, data contribution, ethical data use, societal impact and limitations discussions positively. — [CVPR 2026 Reviewer Training Material](https://cvpr.thecvf.com/Conferences/2026/ReviewerTrainingMaterial)
- In 2025, CVPR's "Suggested Practices" pointed to a Reproducibility Checklist that reviewers also use, and strongly encouraged voluntary code submission. I found no 2026-specific version. — [CVPR 2025 Author Suggested Practices](https://cvpr.thecvf.com/Conferences/2025/AuthorSuggestedPractices)

**ICML (2026):**
- The main paper is 8 pages, with unlimited pages for references, the impact statement and appendices. "Reproducibility of results and easy availability of code will be taken into account in the decision-making process." — [ICML 2026 Call for Papers](https://icml.cc/Conferences/2026/CallForPapers); [ICML 2026 Author Instructions](https://icml.cc/Conferences/2026/AuthorInstructions)
- ICML 2026 uses a two-policy framework for LLM use in reviewing: Policy A prohibits it, Policy B is permissive. — [ICML 2026 LLM Policy](https://icml.cc/Conferences/2026/LLM-Policy); [ICML blog](https://blog.icml.cc/?p=1091)

### Inferences
- For a paper with a few test flights, item 7 is satisfied only if each main claim has a CI or test and the unit of resampling is stated. For example: "bootstrap over query frames within flight; flights not resampled because n=3". Item 2 should say outright that so few flights limit generalization ("only tested on a few datasets").
- Item 5 explicitly expects scripts for baselines too. If baseline numbers are copied rather than re-run, the paper should say so and explain why.
- Item 8 asks for compute on failed and preliminary runs. A pre-registered paper with several abandoned variants should report that compute.

### Gaps
- I could not open the official 2026 NeurIPS checklist page to confirm the item count and wording for 2026. The quoted text comes from a Nov 2026 paper and matches the 2025 structure (16 items, LLM item last).
- I could not retrieve the CVPR 2026 author LLM FAQ text, the full ICML 2026 generative-AI author policy, or a 2026 CVPR reproducibility checklist. ICLR 2027, CVPR 2027 and ICML 2027 pages exist but cover the next cycle.

## 2. Best practices for statistical reporting in ML

### Takeaway
Report uncertainty for every headline number, and say what source of variance it covers. Choose the test from the data structure: McNemar or exact binomial for paired per-sample binary outcomes with a single run, bootstrap or permutation for complex metrics, Wilcoxon or Friedman for several datasets. Use enough runs. Favor CIs, effect sizes and robust aggregates over bare p-values. Correct for multiple comparisons when there are several tests.

### Cited Findings
- **Dietterich (1998, Neural Computation):** for algorithms "that can be executed only once", McNemar's test is the only test with acceptable type I error. When 10 runs are possible, the 5×2cv test is recommended. Some widely used tests (e.g., resampled t-tests) have high type I error "and should never be used". — [Dietterich 1998 PDF](https://web.engr.oregonstate.edu/~tgd/publications/dietterich-approximate-statistical-tests-nc1998.pdf)
- **Demšar (2006, JMLR 7):** use the Wilcoxon signed-ranks test to compare two classifiers over several datasets, and Friedman with post-hoc tests for more than two. — [Demšar 2006](https://jmlr2020.csail.mit.edu/papers/volume7/demsar06a/demsar06a.pdf). Benavoli et al. (2017, MLJ) criticize null-hypothesis testing for this and argue for Bayesian alternatives. — [Benavoli et al. 2017](https://link.springer.com/10.1007/s10994-016-5612-6)
- **Dror et al. (ACL 2018), "Hitchhiker's Guide":** a decision tree picks the test by asking whether the test statistic's distribution is known and whether the data are small. For small or non-normal data, use sampling-based tests (bootstrap, permutation). McNemar, sign and Wilcoxon are sampling-free non-parametric options. In an audit of ACL 2017, only 35% of experimental papers reported significance, and one-third of those did not name the test. The paper warns against using "significant" to mean "large", and notes that non-i.i.d. (dependent) observations can inflate significance. — [Dror et al. 2018 (Lacuna)](https://lacuna.tiptreesystems.com/work/the-hitchhikers-guide-to-testing-statistical-significance-6yww/version/art_1eb54b0655034e0a830a1fc6fca9d342); follow-up on several datasets and replicability analysis: [Dror et al. 2021](https://lacuna.tiptreesystems.com/work/replicability-analysis-for-natural-language-processing/version/art_cd03239b6f3840e8a03a610ff9626b28)
- **Bouthillier et al. (MLSys 2021):** data sampling is the dominant source of benchmark variance, more than weight initialization. Randomizing more sources of variation per run gives a cheap estimator close to the ideal one, at a 51× reduction in compute. About 29 runs, varying splits and seeds, suffice to detect a meaningful improvement at a 5% false-positive rate. They propose reporting P(A>B) with a threshold of γ=0.75. — [arXiv 2103.03098 (Lacuna)](https://lacuna.tiptreesystems.com/work/art_018f74e16067b25db99c7ce8384e5065)
- **Henderson et al. (AAAI 2018), "Deep RL that Matters":** two sets of 5 seeds of the same algorithm gave a "significant" difference (p=0.0016). Implementation details and reward scaling can matter more than the algorithm. They recommend reporting all hyperparameters, releasing code, using many seeds (the summary says 10-20) with significance tests, and bootstrap 95% CIs. — [arXiv 1709.06560 (Lacuna)](https://lacuna.tiptreesystems.com/work/art_6c24f86c9b144f25d84c592388c91942)
- **Agarwal et al. (NeurIPS 2021), "rliable":** with few runs, report stratified bootstrap CIs, performance profiles (score distributions) and the interquartile mean (IQM). The sample median is biased in the few-run regime. Changes in evaluation protocol (e.g., max vs. final score) can flip rankings. Re-analysis with 95% CIs showed many SOTA claims overlap. Library: github.com/google-research/rliable. — [arXiv 2108.13264 (Lacuna)](https://lacuna.tiptreesystems.com/work/art_caf80b878e2a5eba5c5bc9a6f6fd13d4)
- **NeurIPS checklist item 7** (see Q1) is the venue-level requirement: state the source of variability, the method, the assumptions, and SD vs. SE, and do not show symmetric bars on bounded metrics. — [arXiv 2611.09614 checklist](https://lacuna.tiptreesystems.com/work/know-what-you-need-efficient-activation-checkpointing)
- **Non-inferiority reporting (clinical standard, borrowed):** the CONSORT 2010 extension for non-inferiority and equivalence trials (Piaggio et al., JAMA 2012; 308(24):2594-604) is the reference reporting standard. Equivalence means the effect lies within −Δ and +Δ. A secondary source says two-sided CIs are appropriate in most non-inferiority trials, and that a one-sided 5% test corresponds to a 90% two-sided CI. — [JAMA 2012](https://jamanetwork.com/journals/jama/fullarticle/1487502); [PMC review](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC3554513/)

### Inferences
- The audited paper uses McNemar for paired per-frame success with a single deterministic run. This fits Dietterich's "executed only once" case. But per-frame outcomes along one flight are serially correlated, which is the dependence problem Dror et al. flag. McNemar then overstates significance, so a block or cluster bootstrap over trajectory segments, or a per-flight analysis, should accompany it.
- Bootstrap CIs should name the resampling unit (frame, segment, flight) and whether the bootstrap is stratified by flight, as in rliable. With 3 flights, between-flight variance cannot be estimated, and the paper should say so.
- For non-inferiority claims, the paper should state the margin Δ and the reason for it before looking at the data (pre-registration covers this). It should report the CI bound against Δ and say whether that is one-sided α=0.05 or two-sided 95%, following CONSORT practice.
- With several endpoints, metrics or flights tested, the paper should name a primary endpoint or apply a correction such as Holm. I found no ML venue rule that mandates a specific correction. This is general statistical practice that Dror et al. 2021 discuss for several datasets.

### Gaps
- I did not retrieve a primary source on multiple-comparison correction specific to ML (e.g., Holm/Bonferroni guidance) beyond the Demšar post-hoc tests and the Dror et al. 2021 replicability analysis.
- I did not verify the exact CONSORT 2012 checklist wording on the margin and CI items.

## 3. Pre-registration in ML and reporting negative results and deviations

### Takeaway
NeurIPS ran pre-registration workshops in 2020 and 2021 (organizers: Bertinetto, Henriques, Albanie, Paganini, Varol). Proceedings are in PMLR vol. 148. Papers were reviewed on their protocol before any results existed. Negative results are increasingly argued to belong in main tracks. They should come with high-quality code, rigorous experiments and an analysis of why the method failed.

### Cited Findings
- The NeurIPS 2020 workshop "The pre-registration experiment: an alternative publication model for machine learning research" was held on 11 Dec 2020. In this model a paper is "submitted for peer-review without any experimental results, describing instead an experimental protocol to be followed after the paper is accepted". A second edition ran at NeurIPS 2021 (13 Dec). — [NeurIPS 2020 workshop](https://neurips.cc/virtual/2020/public/workshop_16158.html); [NeurIPS 2021 workshop](https://neurips.cc/virtual/2021/workshop/21885)
- Proceedings: PMLR Volume 148, "NeurIPS 2020 Workshop on Pre-registration in Machine Learning", dated 8 July 2021. The preface is by Bertinetto, Henriques, Albanie, Paganini and Varol. — [PMLR v148 preface](https://proceedings.mlr.press/v148/bertinetto21a.html); [PMLR v148](https://proceedings.mlr.press/v148/)
- **Karl et al., "Position: Embracing Negative Results in Machine Learning" (ICML 2024):** distinguishes Novel-Method Negative Results from Existing-Method Negative Results (failed replications, failures of SOTA in some setting). Proposed review criteria for negative results are codebase quality, experimental rigor, and a depth-of-analysis "post-mortem" explaining why the method failed. Action points include two-phase review, where methodology is judged before results. — [Lacuna](https://lacuna.tiptreesystems.com/work/position-embracing-negative-results-in-machine-learning/version/art_3c369357ebda40a28177f8a8df469ec2); [OpenReview](https://openreview.net/forum?id=3RXAiU7sss)
- The NeurIPS checklist asks authors to disclose compute for "preliminary or failed experiments that didn't make it into the paper" (item 8). It also says reviewers will not penalize honesty about limitations (item 2). — [arXiv 2611.09614 checklist](https://lacuna.tiptreesystems.com/work/know-what-you-need-efficient-activation-checkpointing)

### Inferences
- A paper that self-pre-registers through timestamped git commits is not the formal workshop model, which uses peer-reviewed protocols, so the paper should say this was self-registration. To make the timestamp auditable, cite the commit hash or tag and its date, and preferably an external timestamp (e.g., an OSF or Zenodo DOI).
- Deviations should be listed in a table: planned, actual, reason, and effect on conclusions, the way clinical and psychology registered reports do. I found no ML-specific template, so this is borrowed practice.
- Negative results should be reported with the same CIs as positive ones, and framed as "no evidence of improvement at margin Δ" rather than "no effect".

### Gaps
- I found no ML venue standard template for reporting pre-registration deviations. Clinical sources (SPIRIT/CONSORT) and psychology Registered Reports sources were not fetched.
- I could not access individual PMLR v148 papers to extract their deviation-reporting conventions.

## 4. Fair reporting of baselines and SOTA comparisons

### Takeaway
Comparisons are fair only under the same protocol: the same backbone, training budget and tuning effort, with tuning never done on the test set. Numbers copied from other papers are often not comparable (different protocol, ground truth or metric definition) and must be labelled. Ablations must attribute gains to the proposed component.

### Cited Findings
- **Musgrave et al. (ECCV 2020), "A Metric Learning Reality Check":** many reported gains came from unfair comparisons, such as newer backbones and optimizers against untuned older baselines, and from tuning on the test set. Under a level playing field (the same backbone, Bayesian HPO with cross-validation on training classes only, the same augmentation and optimizer), 2006 losses roughly matched 2019 ones. On CUB200, Contrastive scored 26.53 MAP@R vs. Multi-Similarity's 24.70. The authors argue that Recall@1 is noisy and propose MAP@R. — [arXiv 2003.08505 (Lacuna)](https://lacuna.tiptreesystems.com/work/art_222fa867d89e329069ae4acac898f2f7)
- **Lipton & Steinhardt (2018), "Troubling Trends in ML Scholarship":** names four patterns: speculation presented as explanation, failure to identify the sources of empirical gains (missing ablations, gains that really come from tuning), "mathiness" (spurious theorems), and misuse of language. They recommend asking "why did it work", and using error analysis, ablations and robustness checks. — [arXiv 1807.03341 (Lacuna)](https://lacuna.tiptreesystems.com/work/art_fa4f979a191a6f83cc9a389bcf8b06ae)
- **Agarwal et al. (2021):** changes in evaluation protocol (e.g., max vs. final score) can flip rankings, so results from older papers with different protocols are not comparable. — [arXiv 2108.13264](https://lacuna.tiptreesystems.com/work/art_caf80b878e2a5eba5c5bc9a6f6fd13d4)
- **Henderson et al. (2018):** different codebases implementing "the same" algorithm gave very different results. — [arXiv 1709.06560](https://lacuna.tiptreesystems.com/work/art_6c24f86c9b144f25d84c592388c91942)
- **NeurIPS checklist item 5:** provide scripts for the proposed method "and baselines". — [arXiv 2611.09614 checklist](https://lacuna.tiptreesystems.com/work/know-what-you-need-efficient-activation-checkpointing)

### Inferences
- For UAV geo-localization comparisons against published SOTA (e.g., on UAV-VisLoc), the results table should mark each row as one of: re-run under our protocol; copied from paper X under its protocol; or a different ground truth, split, metric threshold or prior. Rows with different ground truth should not be ranked in the same column without a caveat, or they should go in a separate block.
- Claims of "beating SOTA" should hold only against same-protocol rows, with CIs.

### Gaps
- I found no venue rule that explicitly prohibits copied baseline numbers. The guidance comes from methodology papers, not policy.

## 5. Formal proofs and machine-checked math in ML papers

### Takeaway
Venue rules (NeurIPS item 3) require complete assumptions and proofs, numbered and cross-referenced, with sketches in the main text when proofs are in the appendix. No venue mandates machine-checked proofs. Recent papers that ship Lean 4 proofs follow an informal convention: a theorem-to-Lean-declaration table, the pinned toolchain and Mathlib commit, an axiom check, no `sorry`, and notes on where the formal statements differ from the paper's.

### Cited Findings
- The NeurIPS item 3 requirements are listed in Q1. — [arXiv 2611.09614 checklist](https://lacuna.tiptreesystems.com/work/know-what-you-need-efficient-activation-checkpointing)
- One 2026 paper maps each result to the Lean declaration that proves it and notes where the formal statements differ from the text. Its build checks that "only the three standard axioms of Lean and Mathlib occur" and that there is no `sorry`. It gives the toolchain version and the Mathlib commit. — [arXiv 2610.09206](https://arxiv.org/pdf/2610.09206) (search snippet)
- Another paper formalized two central theorems, chosen because Mathlib covered their dependencies, and put a clickable Lean logo in the margin beside the formalized statements. — [arXiv 2609.13057](https://arxiv.org/pdf/2609.13057) (search snippet)
- Paper2Lean reports formalizing 20 papers automatically with sorry-free builds. Compiling does not show that the formal statements match the paper's claims, so faithfulness is a separate question. — [arXiv 2611.26272](https://arxiv.org/pdf/2611.26272) (search snippet)
- Lipton & Steinhardt warn against "mathiness": theorems that look impressive but do not support the main claims. — [arXiv 1807.03341](https://lacuna.tiptreesystems.com/work/art_fa4f979a191a6f83cc9a389bcf8b06ae)

### Inferences
- The audited paper should say exactly which statements are Lean-checked and which are only argued on paper. It should flag any idealization in the formal version (e.g., real numbers vs. floats, exact vs. estimated quantities), and make clear that the Lean checks cover the math, not the empirical claims.

### Gaps
- The Lean examples come from search snippets of arXiv papers that I could not fetch directly. I found no venue policy on machine-checked proofs.
