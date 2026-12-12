---
type: paper
title: "Articraft: An Agentic System for Scalable Articulated 3D Asset Generation"
short: Articraft
authors: [Matt Zhou, Ruining Li, Xiaoyang Lyu, Zhaomou Song, Zhening Huang, Chuanxia Zheng, Christian Rupprecht, Andrea Vedaldi, Shangzhe Wu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2605.15187
website: https://articraft3d.github.io/
code: https://github.com/articraftresearch/Articraft
categories: [simulation-real2sim, code-as-representation, datasets-benchmarks]
keywords: [articulated objects, asset generation, coding agent, harness, URDF, CadQuery, data generation, PartNet-Mobility, Isaac Sim]
tldr: "An off-the-shelf LLM writes one Python program per articulated object against a domain SDK (parts, CadQuery-style geometry, joints, self-written geometric tests), inside a tiny harness (one writable file, 5 tools, structured compile/QC feedback, no rendering). It produces Articraft-10K: 10,018 human-kept assets across 245 categories for about $12.4K of API cost. In a 125-student study it is ranked first 42% of the time (GPT-5.5), while plain Codex with the same model ranks second to last; adding the data lifts Particulate's rest-pose gIoU from 0.332 to 0.394."
status: to-read
tier: B
tier_why: "LLM writes articulated objects against an SDK; harness matters more than model, again"
idea: assets-as-code
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-articraft10k.webp
related:
  - id: robocodeverse
    note: "Same asset-as-code idea, but adds a MuJoCo simulator to the loop; uses Articraft-10K as its main baseline library and beats it for policy training (π0.5: 45.4% vs ≤ 11.3%)"
  - id: affordart
    note: "Learned single-image generator of articulated assets plus contact affordances; the feed-forward alternative to an agent writing code"
  - id: infinigen-sim
    note: "Hand-written procedural generators for 18 categories; Articraft lets an LLM write a program per object across 245 categories instead (Articraft Table 1 compares them)"
  - id: simsure
    note: "Checks whether articulated assets actually behave correctly in simulation; Articraft's own checks are geometric only, so the two are complementary"
  - id: robocasa365
    note: "Listed in Articraft's dataset comparison (12 articulated categories, 0.5K assets); RoboCodeVerse later generates fixtures for it"
  - id: x-harness
    note: "Same lesson from robot control: a narrow, task-specific harness around a frontier LLM beats a general coding agent"
---

## Summary

**Problem.** Articulated-object datasets are small: PartNet-Mobility has 2.3K assets in 46 categories. Models trained on them don't generalize to new categories.

**Idea.** Turn "generate an articulated asset" into "write a program that builds it", and let an off-the-shelf coding LLM do it. The authors argue objects are compositional like code: parts, connections, joints, limits, then test and repair.

**Contributions.**

| What | Detail |
|---|---|
| SDK | Python API for parts, low- and high-level geometry (boxes to hinges, wheels, grilles, CadQuery), joints, and self-written geometric tests |
| Harness | One writable `model.py`, 5 tool families, structured compile/QC feedback, no images |
| Articraft-10K | 10,018 curated assets, 245 categories, URDF + source program + full agent trace each |

![Paper Fig. 1: Articraft-10K, a sample of the 245 categories.](figs/fig1-articraft10k.webp)

## Method

**Loop.** The LLM reads docs, edits `model.py`, compiles, reads the structured feedback, and repeats. It stops when it issues no more edits and validation passes. Mean 16.8 turns per asset.

![Paper Fig. 2: workspace (left), the 5 tools (top) and a real 22-turn run for an adjustable bench: runtime error → overlap QC failures → probe → loosened tests → success.](figs/fig2-harness.webp)

**Restricted action space** (Paper Table 2):

| Tool | Edits? | Purpose |
|---|---|---|
| `read_file` | no | Exact text of `model.py` and SDK docs |
| `apply_patch` / `replace` / `write_file` | yes | Edit the one program |
| `find_examples` | no | Retrieve curated geometry / mechanism / test snippets |
| `compile_model` | no | Run, export URDF, run default QC + authored tests |
| `probe_model` | no | Read-only snippet returning JSON measurements |

**Validation has two layers.**

- *Harness defaults:* runtime errors, exactly one root part, floating parts, disconnected geometry islands, unintended 3D overlap at the current pose.
- *Agent-written tests* in `run_tests()`: e.g. a drawer stays within its rails, a sleeve stays on its axle. The agent can also *exempt* specific overlaps (`allow_overlap`) but must pair each with a proof check.

**Feedback is typed,** not raw logs: failures, warnings, notes, plus "response rules" such as "you are in a repair loop; a probe is likely more informative than another tweak".

**What it deliberately avoids:** Blender, rendered images and visual critics. Everything runs on CPU; only the LLM API costs money.

**Image conditioning (optional).** A reference image stays in context every turn. After generation, PBR materials are retrieved and color-matched with the LiteReality pipeline, which also enables articulated room reconstruction from an iPhone RoomPlan scan.

**Dataset curation.** Categories were picked by probing what the agent does well. Then every asset was rated 1–5 by hand on geometry realism, presence of expected motions and physical plausibility; only 4–5 are kept. 91.8% retention overall (10,018 of 10,909).

## Key Results

{{viz: viz/results.html height=760 caption="User study (Fig. 6), Articraft-10K as training data for Particulate (Tables 3, 6), and cost per backend plus the drone-prompt LLM ablation (Tables 4, 5, 7)"}}

**Versus other generators** (user study, 230 prompts from the 46 PartNet-Mobility categories, 5,000 rankings):

| Method | Ranked 1st | In top 3 |
|---|---|---|
| **Articraft (GPT-5.5)** | **42%** | 84% |
| Articraft (GPT-5.4) | 26% | 81% |
| Articulate-Anything | 10% | 49% |
| PhysX-Anything | 10% | not computable |
| Codex (GPT-5.5) | not labeled | not computable |
| URDF-Anything+ | not labeled | not computable |

"Not computable" means some segments of that bar are too small to be labeled in Fig. 6.

![Paper Fig. 5: same prompts across methods. Plain Codex with GPT-5.5 produces boxes; Articraft with the same model produces detailed, articulated objects.](figs/fig5-baselines.webp)

**As training data.** Particulate retrained with Articraft-10K added, on the Lightwheel benchmark:

| Metric | Particulate | + Articraft-10K |
|---|---|---|
| Rest gIoU ↑ | 0.332 | **0.394** |
| Rest mIoU ↑ | 0.576 | **0.607** |
| Articulated gIoU ↑ | 0.305 | **0.361** |
| Articulated PC ↓ | 0.208 | **0.179** |

Per category, 11 of 14 improve on rest gIoU; Blender, Electric Kettle and Sink get worse (Table 6).

**Cost.** $12,387 across 10,880 logged attempts, $1.13 per kept asset. 85.7% of prompt tokens came from cache.

**Robotics and VR.** URDFs load into Isaac Sim, where a Franka driven by plain IK opens drawers and an oven. Masses and damping are assigned by an LLM. These are demos only, with no success rates.

{{video: https://articraft3d.github.io/webpage/simulation/manipulate_drawer.mp4 caption="Project page: a Franka opening a generated drawer in Isaac Sim (scripted IK, not a learned policy)"}}

## What matters: model and effort

On one drone prompt (Table 7, one run per setting):

- **All models get the kinematic structure right**: four folding arms, spinning rotors, tilting camera.
- **Detail is what changes.** GPT-5.5 high: 78 visual elements, $1.37. Claude Opus 4.7 high: 43, $1.97. Gemini 3.1 Pro high: 13, $3.14.
- **Reasoning effort buys detail.** GPT-5.5 low / medium / high gives 39 / 51 / 78 visual elements at $0.60 / $1.08 / $1.37.

The authors call this illustrative, not a ranking.

## Limitations (per the authors)

![Paper Fig. 18: failure cases. They pass the structural checks but look wrong (bottle, skateboard, revolving door), overlap during motion (spray trigger), or are missing interiors (rice cooker, fridge).](figs/fig18-failures.webp)

- **Checks are structural, not semantic.** A malformed bottle shell passes because it is connected and doesn't overlap anything.
- **Some mechanisms are hard to express** in the SDK, e.g. a spray-bottle trigger.
- **Interiors are often skipped**, e.g. hollow appliances.
- **Pose coverage is thin.** Exhaustive pose sampling is too slow, so the agent is nudged to write a few targeted tests.

## Claude's Take

> [!claude] The harness, not the model, is the result
> GPT-5.5 inside Codex, with every tool and web search, ranks second to last. The same GPT-5.5 inside Articraft ranks first 42% of the time. That gap is the paper's real evidence: a small action space, a domain SDK and typed feedback matter more than model choice. [[x-harness]] reaches the same conclusion for robot control.

> [!claude] "Valid" here means geometrically valid, not physically tested
> No physics simulator is in the loop. Checks are overlap, connectivity and agent-written geometry tests, and physical properties for Isaac Sim are assigned afterwards by an LLM. [[robocodeverse]] added a MuJoCo sweep / gravity / gripper test to exactly this kind of loop, and found that Articraft records fine-tune π0.5 to at most 11.3% on held-out kitchen fixtures, vs 45.4% for its own. Some of that gap is targeting kitchen product types rather than physics, but "sim-ready" should be read loosely here.

> [!claude] The dataset is curated toward what the agent can already do
> Categories were chosen by probing what the agent handles well, and every asset was hand-filtered. So 245 categories and 91.8% retention describe the kept distribution, not the agent's success rate on arbitrary objects. That's fine for a dataset, but don't read retention as a quality metric.

> [!claude] Weak evaluation for a generation paper
> The only head-to-head is a preference study by non-expert students, with no physics or kinematics metrics against baselines. The downstream gain (Particulate +0.06 gIoU) is real, but it's one model on one benchmark, and 3 of 14 categories get worse.

> [!question] Missing segment values in the user study
> Fig. 6 doesn't print the small Top-1/Top-2 segments for PhysX-Anything, Codex and URDF-Anything+, so their top-3 totals (and the exact Codex vs URDF-Anything+ ordering) can't be read off. The text says Codex is "second to last".

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- [[robocodeverse]]: adds simulator verification to the same loop; Articraft is its main baseline
- [[simsure]]: behavioral checks for sim-ready assets
- Particulate (Li et al., CVPR 2026): the feed-forward articulation estimator used for the training-data test
- Articulate-Anything (Le et al., ICLR 2025): VLM agent writing URDF code with retrieved part meshes
- LiteReality (Huang et al., NeurIPS 2025): the scene pipeline Articraft plugs into

## TODO

- [ ] Check whether the released traces and Articraft-10K are on HF yet (promised in the paper)
