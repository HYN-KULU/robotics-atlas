---
type: paper
title: "QuantiPhy: A Quantitative Benchmark Evaluating Physical Reasoning Abilities of Vision-Language Models"
short: QuantiPhy
authors: [Li Puyin, Tiange Xiang, Ella Mao, Shirley Wei, Xinye Chen, Adnan Masood, Li Fei-Fei, Ehsan Adeli]
year: 2026
venue: CVPR 2026
arxiv: https://arxiv.org/abs/2512.19526
website: https://quantiphy.stanford.edu/
code: https://github.com/Paulineli/QuantiPhy
categories: [datasets-benchmarks]
keywords: [benchmark, quantitative physical reasoning, VLM, kinematic inference, MRA, metric scale estimation, input faithfulness, counterfactual prior, QuantiPhy]
tldr: "A video benchmark (569 videos, 3,355 QA) where a VLM is given one physical quantity in world units (an object's size, velocity or acceleration) and must infer another numerically, scored by Mean Relative Accuracy over four categories (2D/3D × static/dynamic prior). The best of 21 VLMs, ChatGPT-5.1, reaches 53.1 MRA vs 55.6 for humans. Probes suggest models lean on memorized world knowledge: with the prior scaled counterfactually, ChatGPT-5.1 drops from 56.1 to 15.4."
status: to-read
rating:
added: 2026-12-06
reviewed:
cover: figs/fig2-task-types.webp
related:
  - id: code-as-world
    note: Code-as-World trains a VLM on simulator-labelled world-space VQA and reports on QuantiPhy-validation (159 QA) with this paper's MRA metric
---

## Summary

Most VLM physics benchmarks are multiple-choice VQA: "3.1 m" and "31 m" for a 3 m car are equally wrong. **QuantiPhy** asks for numbers instead. Each item is a short video with a fixed camera plus **one prior in world units** for some object (its size $S$, or its velocity $V_t$ / acceleration $A_t$ at a timestamp). The model must output a different kinematic quantity of the same or another object, e.g. "given the ball's diameter is 57.2 mm, what is the orange ball's velocity at 1.00 s in cm/s?"

The task is defined so it is solvable in principle. For translational motion in a plane at constant depth, pixel and world quantities are related by one scale $\gamma$ [world length / pixel]:

$$S^{\text{world}} = \gamma S^{\text{pixel}},\quad V^{\text{world}}_t = \gamma V^{\text{pixel}}_t,\quad A^{\text{world}}_t = \gamma A^{\text{pixel}}_t$$

One prior fixes $\gamma$, and every other quantity follows by rescaling its pixel measurement. For 3D scenes, object–camera distances are given as extra text so the depth-dependent scale can be recovered.

Contributions: the task formulation; the benchmark (Blender simulation, a 4-camera lab MoCap rig, and internet / phone videos, plus SAM-segmented variants); a leaderboard of 21 VLMs plus a human study; and diagnostic probes (scene context, video removal, counterfactual priors, chain-of-thought). The headline finding is that current VLMs act as "approximate guessers" from semantic context rather than "visual measurers".

![QuantiPhy task types](figs/fig2-task-types.webp)
*Paper Fig. 2: the four task categories. Several ground-truth values in this figure don't match the released data (see Claude's Take).*

## Benchmark design

{{viz: viz/benchmark-anatomy.html height=600 caption="Task grid with real validation items, MRA scoring, and split sizes (drawn by Claude, clickable)"}}

**The four categories (how to read Code-as-World's columns).** The category code is dimensionality × *type of prior*:

| Code | Meaning | Share of full-set QA (Fig. 3) | Validation QA (CSV) |
|---|---|---|---|
| **2S** | 2D, static prior (a size is given) | 14.9% | 32 |
| **2D** | 2D, dynamic prior (a velocity or acceleration is given) | 32.3% | 37 |
| **3S** | 3D (depth varies; depths given), static prior | 19.6% | 42 |
| **3D** | 3D, dynamic prior | 33.2% | 47 |

- "Static/Dynamic" describes the **prior**, not the question. The released evaluator builds the category from the first letter of `inference_type` (prior type) and the second character of `video_type` (2 or 3). So a "2D" item can ask for a *size* given a walking speed. In the validation CSV, the most common type is DS (dynamic prior → static target, 66 of 158 rows).
- "2D" means the moving object, the reference object and every queried object stay at **exactly** the same camera distance (Appendix B.2), so a single $\gamma$ is exact. "3D" items come mostly from Blender and the lab, and they come with metric object–camera distances. Internet videos are 2D-only because they have no calibrated depth.
- A finer four-letter `video_type` code adds the prior kind (S/V/A), single vs multiple objects (S/M) and background (plain X / simple S / complex C), giving 36 cells with 4–51 clips each.

**Data sources** (Appendix Table 4, 569 videos): 300 Blender, 112 lab-captured, 72 internet (42 from open platforms, 30 shot by the authors on phones), and 85 SAM-segmented composites. Videos are 2–3 s; Blender frame rates range from 24 to 120 fps. The Blender clips mix physics-driven rigid bodies with **keyframed** animation that "does not necessarily obey real-world physical laws". The prompt therefore tells the model to trust the given prior over its own assumptions about gravity.

![Benchmark construction](figs/fig4-construction.webp)
*Paper Fig. 4: collection → annotation (pixel ruler for internet video, scene file for Blender, metric depth for lab) → prior/question triplets → 2D or 3D*

**Metric: Mean Relative Accuracy (MRA)**, borrowed from VSI-Bench:

$$\text{MRA} = \frac{1}{10}\sum_{\theta\in C}\mathbb{1}\!\left(\frac{|\hat y - y|}{|y|} < 1-\theta\right),\quad C=\{0.1,0.2,\dots,0.9,0.95\}$$

So <5% error earns 1.0, 10% error 0.8, 40% error 0.5, and ≥90% error 0. The per-category score is the mean over questions, and the overall score is the **unweighted** mean of the four category scores. Each question is retried up to 5 times until a number can be parsed. The released `evaluator.py` scores unparseable or zero answers as 0 and reports them as `invalid_percentage`.

**Splits** (this matters for Code-as-World):

| Split | QA | Videos | Notes |
|---|---|---|---|
| Paper benchmark | 3,355 | 569 | Table 1 numbers |
| Official test set (HF `PaulineLi/QuantiPhy`) | 3,289 | 568 | Ground truth withheld; NeurIPS 2026 competition track |
| **Validation** (HF `PaulineLi/QuantiPhy-validation`) | **159** (CSV now has 158 after an erratum) | **24** | ~4% of the benchmark, with ground truth; "for debugging, tuning, ablations"; what Code-as-World reports on |
| Analysis subset (Sec. 5.2–5.3) | 161 | – | 2D-only; used for all the probes in Table 2 |

![QuantiPhy statistics](figs/fig3-statistics.webp)
*Paper Fig. 3: videos (top) and QA pairs (bottom) by category and source*

## Key Results

{{viz: viz/results.html height=680 caption="Full-set vs validation leaderboard, and the faithfulness probes (redrawn by Claude from paper Tables 1–2 and the project-page leaderboard; hoverable, with table views)"}}

| Full set, MRA (%) | 2S | 2D | 3S | 3D | Avg |
|---|---|---|---|---|---|
| ChatGPT-5.1 (best overall) | 46.3 | 56.2 | 51.5 | 58.3 | **53.1** |
| Gemini-2.5 Pro | 44.8 | 57.5 | 42.4 | 53.7 | 49.6 |
| Gemini-2.5 Flash | 40.3 | 53.2 | 43.6 | 57.4 | 48.6 |
| Qwen3-VL-Instruct-32B (best open-weight) | 35.8 | 51.6 | 43.2 | 53.4 | 46.0 |
| InternVL-3.5-30B | 36.7 | 45.4 | 38.6 | 42.0 | 40.7 |
| Claude Sonnet 4.5 | 19.6 | 23.0 | 19.6 | 29.1 | 22.8 |
| Human baseline | 50.0 | 59.1 | 55.2 | 57.9 | 55.6 |

*Paper Table 1 (21 models in total; full list in the viz).*

- **Scaling** helps within families: Qwen3-VL 2B / 8B / 32B score 29.0 / 38.8 / 46.0, and InternVL-3.5 2B / 8B / 30B score 25.0 / 35.4 / 40.7. The paper says the gains are largest on the dynamic categories.
- **2S is the lowest column for most strong models** (ChatGPT-5.1, Gemini-2.5 Flash, Grok 4.1, Qwen3-VL-32B, InternVL-3.5-30B; Gemini-2.5 Pro's lowest is 3S). Given a size prior, they score worse than when given a velocity or acceleration prior.
- **On the validation split the numbers move a lot.** Per the project-page leaderboard, ChatGPT-5.1 drops from 53.1 to 48.4 and Qwen3-VL-32B from 46.0 to 40.2. 18 of 21 models average lower, mainly because validation 2D is much harder (17 of 21 models lose ≥10 points there).

## What the probes show

All on the 161-item 2D analysis subset (Table 2), Video+Prior → alternative:

| Model | Video + Prior | Prior only | Counterfactual | CoT |
|---|---|---|---|---|
| Gemini-2.5 Pro | 60.9 | 46.1 | 29.9 | 49.8 |
| ChatGPT-5.1 | 56.1 | 39.0 | 15.4 | 27.7 |
| Qwen3-VL-32B | 50.1 | 37.2 | 34.0 | 23.1 |
| ChatGPT-5 | 34.2 | 50.8 | 29.6 | 53.7 |

- **Prior only (video removed).** Scores stay high enough that "many VLMs behave less like visual measurers and more like powerful guessers conditioned on textual hints." For the strongest models, though, the drop is 13–17 points, not nothing.
- **Counterfactual priors.** The prior is multiplied by $\alpha\in\{0.001,\dots,700\}$, and the correct answer scales by $\alpha$. Most models lose ~80% of their MRA, and the strongest loses ~70%. The appendix case study shows why. Given a 5670 m car, ChatGPT-5.1 notices the value is implausible, abandons the pixels and falls back on "a typical car's width-to-length ratio". In a Blender clip with ~1 m/s² falling acceleration, it answers 9.8 m/s² and 9.8 × 1.5 = 14.7 m/s.
- **Chain-of-thought** (pixel source → scale → pixel target → world target) helps only 3 of 21 models. Errors in the intermediate pixel measurements propagate.
- **Scene context** (Fig. 5): background complexity has a mild effect, and complex real backgrounds even help, plausibly through extra scale cues. Multi-object scenes score higher than single-object ones.

## Limitations (per the authors)

- Translation only: no rotation. Rigid objects only (loosely defined: birds and walking people count if their center of mass is trackable).
- Fixed camera in every clip, which is simpler than real-world viewpoints.
- Isolated movements rather than complex multi-object interactions.
- Internet ground truth comes from manual pixel rulers and approximate references (lane width, credit card, $g$), so it is "inherently less precise" than the simulation and lab labels.
- The human baseline has a modest sample, and humans and VLMs receive different inputs (humans scrub at whole-second resolution and can't measure pixels).

## Claude's Take

> [!claude] A good task definition: the answer is actually determined by the input
> The best idea here is making every item **well-posed** given the video plus one prior. The $\gamma$ argument means an ideal agent with pixel access gets ~100 MRA, so a low score is a measurement failure, not missing information. That separates "can't perceive scale" from "doesn't know typical sizes", which MCQ benchmarks can't do. The counterfactual-prior probe is the sharpest consequence: a faithful measurer is invariant to scaling the prior, while a model that looks up "typical car size" is not. This is a clean diagnostic I'd reuse for any model claimed to do metric reasoning. One caveat: $\alpha$ goes up to 700× (a 5.67 m car becoming ~4 km). Some of the collapse may reflect reasonable distrust of absurd input rather than inability to rescale, and the paper doesn't break the result down by $\alpha$.

> [!claude] The validation split is small and highly correlated, so read Code-as-World's numbers with error bars in mind
> QuantiPhy-validation is **159 questions from 24 videos** (now 158 rows). Single videos contribute up to 13 questions, and per category there are only 32–47 questions. The overall score is an unweighted mean of four such means. So a fraction of a point (Code-as-World-VL-9B 55.4 vs Gemini-3.1 Flash 54.8) is well within noise. Also:
> - validation and full-set numbers differ substantially for the same model (ChatGPT-5.1 48.4 vs 53.1), so validation scores can't be compared against the paper's Table 1;
> - the human baseline on the validation tab is **identical** to the full-set one (55.6, same per-category numbers), i.e. copied over, not re-measured. It also came from participants who saw 18 videos each;
> - validation is the split with public labels and is explicitly meant for tuning, so reporting a headline result on it, especially at a checkpoint whose selection isn't explained, is optimistic by construction.

> [!claude] MRA is lenient and asymmetric, and the paper's description is internally inconsistent
> With $C=\{0.1,\dots,0.95\}$, an answer off by 40% still earns 0.5, so "~50 MRA" corresponds roughly to typical relative errors of ~40%, not "half right". Because the error is relative to $y$, **under**-estimates are capped (answering $y/2$ earns 0.4) while **over**-estimates aren't (answering $2y$ earns 0). The main text and the code use $\{0.1,\dots,0.9,0.95\}$, but Appendix A.2 states VSI-Bench's stricter $\{0.5,0.55,\dots,0.95\}$, under which the same 40% error earns 0.2. I checked `evaluator.py`: it uses the lenient set, so the reported numbers are on that scale. Comparisons to VSI-Bench-style MRA elsewhere are not like-for-like.

> [!claude] Sloppy bookkeeping in places; trust the data files over the paper's figures
> Several numbers don't line up. Fig. 2's ground-truth labels repeat suspiciously (81.17 three times, 4.5 three times), and the released CSV has different answers for the same questions (sculpture height 1.97 m, wooden steps 1.56 m vs 4.5 in the figure). The Blender video count is 300 in Table 4 vs 312 in Appendix C.1.3. The text says lab videos are 3D-only, while Table 4 lists three 2D captured clips. The QA count is 3,355 in the paper vs 3,289 + 159 in the release. The human-study appendix says average human performance "is not higher than model performance", which contradicts Table 1 (55.6 vs 53.1). None of this undermines the main finding. But Fig. 2 shouldn't be used as a reference for ground truth, and the leaderboard numbers should be taken from the released evaluator.

## Connection to My Research

> [!question] A QuantiPhy-style "prior-faithfulness" test for my perception stack
> For 6-DoF insertion I care about millimetre-level metric estimates (hole position, peg-hole clearance, approach velocity), not semantic plausibility. If I use a VLM or VLA anywhere for metric reasoning (e.g. estimating clearance from a wrist camera given a known peg diameter), does it pass the counterfactual test: if I tell it the peg is 2× larger, does its clearance estimate scale by 2? This is cheap to build from my own sim scenes with known geometry, and it would show whether a component is measuring or recalling.

> [!question] MRA is the wrong metric at insertion tolerances
> MRA gives full credit only below 5% relative error and still pays 0.5 at 40%. For a 10 mm peg with 0.5 mm clearance, a 5% position error is already a jam. If I benchmark metric perception for insertion, I'd need absolute-error thresholds in mm/deg tied to the task's clearance, not relative error. Could one evaluation report both, so it stays comparable to this literature?

> [!question] Is "given one prior, infer the rest" a useful formulation for in-context calibration?
> QuantiPhy's structure, one known quantity fixing the scale for everything else, is exactly what a robot does with a known fiducial or a known part dimension. Could a policy or perception model for insertion be conditioned on a single known dimension (e.g. CAD peg diameter) to fix monocular scale, instead of relying on depth sensors that are noisy at close range on shiny parts? QuantiPhy's 3D results (with depths given) suggest current VLMs can't do this reliably yet.

## Discussion Log

<!-- After each discussion with Claude, append conclusions here with the date -->

- **2026-12-06**: Initial write-up.

## My Notes

## Related Work to Read

- **Numerical spatial benchmarks**: VSI-Bench (Thinking in Space; origin of MRA); Cambrian-S / VSI-Super
- **Qualitative physical-reasoning benchmarks**: PhysBench; CLEVRER; PHYRE; Physion++; ContPhy; STAR
- **Models trained for this benchmark**: [[code-as-world]] (simulator-verified world-space VQA + GRPO)
- **Physics in video generation**: VideoPhy-2; "How Far is Video Generation from World Model"

## TODO

- [ ] Run the released `evaluator.py` on the validation CSV with bootstrap over videos (not questions) to get confidence intervals for the Code-as-World vs Gemini-3.1 Flash gap
- [ ] Check whether the 159-QA validation split is disjoint from the 3,289-QA test set (the counts suggest the paper's 3,355 isn't simply their sum)
