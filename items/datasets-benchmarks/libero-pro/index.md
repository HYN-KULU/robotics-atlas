---
type: paper
title: "LIBERO-PRO: Towards Robust and Fair Evaluation of Vision-Language-Action Models Beyond Memorization"
short: LIBERO-PRO
authors: [Xueyang Zhou, Yangming Xu, Guiyao Tie, Yongchao Chen, Guowen Zhang, Duanfeng Chu, Pan Zhou, Lichao Sun]
year: 2025
venue: arXiv
arxiv: https://arxiv.org/abs/2510.03827
website: https://zxy-mllab.github.io/LIBERO-PRO-Webpage/
code: https://github.com/Zxy-MLlab/LIBERO-PRO
categories: [datasets-benchmarks]
keywords: [benchmark, LIBERO, LIBERO-Pro, VLA, robustness evaluation, generalization, memorization, distribution shift, simulation benchmark]
tldr: "A plug-in re-evaluation of LIBERO's four suites under five perturbations (object attributes, initial positions, instruction paraphrases, new tasks in the same scene, environments). Six VLAs that score 87–98% on LIBERO keep most of their success under paraphrases and appearance changes but drop to ~0% when objects swap places or the task changes (π0.5: 20.8% position, 0.75% task). Agentic methods in this library (PEAR, ASPIRE, RAX) now use it as their main generalization test."
status: to-read
tier: A
tier_why: "Shows LIBERO scores are mostly memorization; you need this to read every LIBERO number in the library"
idea: benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig6-overview.webp
related:
  - id: libero
    note: The benchmark being re-evaluated; LIBERO-PRO reuses its four suites, scenes and checkpoints
  - id: pear
    note: Reports all four single perturbations for a demo-free RL-trained VLM (task 57.4 vs π0.5 0.75; position 57.5)
  - id: rax
    note: Reports per-suite position perturbation, 84.4 with ≤5 adaptation episodes (76.0 without) vs π0.5 20.8 and VPP2 42.3
  - id: aspire
    note: Its main benchmark; a coding agent developed on the perturbed split reaches 72% macro (Opus 4.6) and ~99% (Opus 5.5)
  - id: vpp2
    note: Reports position / task / overall 42.3 / 47.8 / 45.0 vs π0.5 20.8 / 1.3 / 11.0, with baselines copied from other papers
  - id: fast-rua
    note: Uses 1,240 GPT-6 Astra trajectories on LIBERO-PRO as SFT data, then evaluates on LIBERO, so LIBERO-PRO is training data there
---

## Summary

[[libero]] has become the default VLA benchmark, and most models now report over 90%. The authors argue those numbers mostly measure **memorization**.

LIBERO evaluates on the same instruction, objects, background and goal as training. Only the initial object positions vary slightly ("visually imperceptible" per the authors).

### Failure modes on standard LIBERO checkpoints (Sec. 2)

- **Wrong object.** Replace the salad dressing with alphabet soup and the policy grasps the soup.
- **Missing object.** Remove the object and the policy "grasps the air" where it usually is.
- **Ignored instruction.** With "fdsgfdsgsd" or "xxx" as the instruction, the trajectory barely changes.
- **Memorized locations.** Moving the target along X or Y collapses OpenVLA and π0 beyond about 0.2 units. π0.5 holds out to about 0.4 (Fig. 4).
- **No composition.** "Pick up the bowl and place it on the stove" and "turn on the stove" each succeed. The combined instruction fails.

### What LIBERO-PRO adds

- A task is $\mathcal T=(l, e, G)$, with environment $e=(W,\mathcal O,R_0)$.
- One perturbation per component.
- Object, position, semantic and environment perturbations can be combined. Task perturbations cannot.
- Released as BDDL and init files that plug into the existing LIBERO evaluation code.
- A leaderboard of six VLAs.

![LIBERO-PRO overview](figs/fig6-overview.webp)
*Paper Fig. 6: an original task and its five perturbations for each of the four suites*

## Benchmark design

{{viz: viz/anatomy.html height=430 caption="The five perturbations with the paper's example for every suite, and the six-model leaderboard as a heatmap (drawn by Claude from paper Fig. 6/7 and the README leaderboard; hoverable, with table view)"}}

### The five perturbations

| Perturbation | What changes | Example (LIBERO-Object, Fig. 6) |
|---|---|---|
| Object attribute | colour, texture, scale of objects ($\mathcal O$) | "Replace ood tomato sauce." |
| Initial position | object placements ($R_0$); the examples swap two objects | "Exchange the position of tomato sauce and basket." |
| Semantic | paraphrased instruction ($l$) | "Pick tomato sauce and put it in basket ." |
| Task | a different target object or goal in the same scene ($G$) | "Change the tomato sauce to the bbq sauce." |
| Environment | background, table, lighting ($W$) | "Replace env to “living room table”." |

### Protocol

| Setting | Value | Source |
|---|---|---|
| Episodes | 50 per task, "consistent with the original LIBERO protocol" | Sec. 5.1 |
| OpenVLA checkpoints | Four official per-suite checkpoints | Sec. 5.1 |
| π0 / π0.5 checkpoints | One official checkpoint each | Sec. 5.1 |
| Perturbation bounds | $\text{dist}_k\le\delta_k$, yet $d_{TV}>\epsilon$; no numeric values given | Sec. 4.2 |
| Position sweep | Separate X and Y offsets of 0.1–0.5, LIBERO-Object | README |

**Known issue** (README): replacing the environment can make objects on the table "move randomly". Only `main_table` is reported to work reliably.

![Position sweep](figs/fig4-position-sweep.webp)
*Paper Fig. 4: success vs X/Y displacement of the alphabet soup (LIBERO-Object) for OpenVLA, π0 and π0.5*

## Key Results

| Model | LIBERO | Obj | Pos | Sem | Task | Env | LIBERO-PRO total |
|---|---|---|---|---|---|---|---|
| OpenVLA | 93.0 | 93.0 | **0** | 97.25 | **0** | 68.0 | 52 |
| π0 | 94.1 | 90.5 | **0** | 90.5 | **0** | 38.75 | 44 |
| π0.5 | 96.9 | 96.0 | 20.75 | 95.75 | 0.75 | 52.75 | 53 |
| MolmoAct | 86.8 | 76.0 | 1.5 | 85.75 | 1.5 | – | 41 |
| NORA | 87.9 | 70.5 | 0 | 86.25 | 0 | – | 40 |
| X-VLA | 98.0 | 79.0 | 0.75 | 96.75 | 6.75 | – | 46 |

*README leaderboard (= paper Fig. 7), converted to %. Per-dimension columns are my averages over the four suites. "Total" is the README's, over all evaluated cells. "–" = environment perturbation not evaluated.*

### Position and task break everything

- Every model is at 0–7% under task perturbation.
- Only π0.5 keeps some success under position perturbation (20.75%).
- The text calls out π0.5's 0.38 on LIBERO-Goal under position change as the one "subtle capability difference" standard LIBERO hides.

### Environment hurts unevenly

- OpenVLA keeps 85–98% on three suites but scores 0.00 on LIBERO-Object.
- π0 drops to 27–60% on every suite.

### Paraphrases cost little

- Every model and suite stays at ≥74% under semantic perturbation.
- This fits the paper's claim that policies ignore language: a policy that ignores the instruction passes paraphrases for free.
- So the Sem column can't tell robust language grounding from no grounding.

## Who reports LIBERO-PRO in this library

{{viz: viz/library.html height=530 caption="Every position- and task-perturbation number in the library, with per-suite values where available (compiled by Claude from the LIBERO-PRO leaderboard and the notes of VPP2, PEAR, ASPIRE and RAX; hoverable, with table views)"}}

| Item | What it reports | Protocol notes | Comparable? |
|---|---|---|---|
| [[pear]] | Task 57.4, position 57.5, semantic 73.3, object 60.2 (mean 62.1). π0.5: 0.75 / 20.8 / 95.8 / 96.0 (mean 53.3) | No demos, RL on unperturbed LIBERO; 2,000 episodes per type; π0.5 copied from LIBERO-PRO | Yes; π0.5 values match the leaderboard. The "mean of 4" excludes environment |
| [[vpp2]] | Position 42.3, task 47.8, overall 45.0. π0.5: 20.8 / 1.3 / 11.0; also π0, MolmoAct, X-VLA, AtomVLA | "Overall" = mean of position and task; 100 episodes per suite × perturbation; baselines copied from Harness VLA and others | Position yes. π0.5 task (1.3) differs from the leaderboard (0.75) |
| [[rax]] | Position only, per suite: RAX 76.0 (no adaptation) / 84.4 (≤5 episodes on the perturbed layout); VPP2 42.3; ASPIRE 63.2; π0.5 20.8 | 50 perturbed states per task | RAX's ASPIRE number mixes ASPIRE's Spatial/Object/Goal with a zero-shot Long score (see [[aspire]]) |
| [[aspire]] | Macro over Object/Goal/Spatial × Position/Task: 72% (Opus 4.6) vs CaP-Agent0 18%; ~99% (Opus 5.5); Long zero-shot 30.5% | Programs **debugged on perturbed seeds 51–65**, evaluated on seeds 1–50 of the same perturbed tasks | Not with zero-shot numbers |
| [[fast-rua]] | No LIBERO-PRO evaluation | 1,240 GPT-6 Astra LIBERO-PRO trajectories are SFT data | n/a; Fast-RUA's LIBERO numbers come after training on perturbed LIBERO |

### Task perturbation: the clean cross-item comparison

| Method | Task perturbation |
|---|---|
| Imitation VLAs (leaderboard) | 0–7% |
| VPP2 | 47.8 |
| PEAR | 57.4 |

This is the library's cleanest evidence that demo-free or prediction-based methods generalise to new goals in a familiar scene.

### Position perturbation, in order

| Method | Position | Protocol |
|---|---|---|
| π0.5 | 20.8 | Zero-shot |
| VPP2 | 42.3 | Zero-shot |
| PEAR | 57.5 | Zero-shot |
| RAX | 76.0 | Zero-shot program |
| ASPIRE | 77 | Own protocol (developed on perturbed seeds) |
| RAX | 84.4 | ≤5 adaptation episodes |

## Limitations (per the authors)

The paper has no limitations section. Its stated scope:

- Three models are analysed in the text (OpenVLA, π0, π0.5).
- The leaderboard adds MolmoAct, NORA and X-VLA, without environment results.
- Environment perturbation has a known simulator bug (objects drifting), acknowledged in the README.
- Task perturbations are excluded from combinations "to avoid infeasible combinations".

## Claude's Take

> [!claude] Position and task perturbations test different things
> **Position** swaps keep the trained instruction and goal and only move objects. A policy that grounds the instruction should handle that, so 0% is real evidence of memorised trajectories.
>
> **Task** perturbations ask for a goal never demonstrated in that scene. For an imitation policy trained on 40 tasks, that is zero-shot task generalisation, and 0% is expected.
>
> I'd read LIBERO-PRO as two benchmarks:
> - a robustness test (Obj / Pos / Sem / Env)
> - a novel-goal test (Task), which is where the library's agents shine (PEAR 57.4, VPP2 47.8)

> [!claude] "LIBERO-PRO total" is a misleading single number
> The total averages cells where paraphrase and object changes are near the original score and position/task are near zero. OpenVLA's 52% means "fine on half, zero on the other half", not "half as good".
>
> - Models without environment results average 16 cells; the others average 20.
> - PEAR averages 4 perturbations.
> - VPP2's "Overall" averages position and task.
> - ASPIRE uses a macro over 3 suites × 2 perturbations.
>
> Quote per-perturbation numbers.

> [!claude] For agents, the benchmark leaks unless the protocol says otherwise
> Standard LIBERO-PRO is a zero-shot evaluation of a policy trained on unperturbed LIBERO. In the library:
> - ASPIRE debugs its programs on perturbed seeds of the same tasks.
> - RAX's 84.4 allows ≤5 exploration episodes on the perturbed layout.
> - Fast-RUA trains on LIBERO-PRO trajectories.
>
> These are legitimate agent protocols, but not the one VLAs were scored under. RAX's 76.0 without adaptation and PEAR's numbers are the closest to zero-shot.

> [!claude] Sloppy bookkeeping across paper, README and website
> - **OpenVLA's LIBERO average** is 93.0 in Figs. 1 and 7. The website's per-suite "Ori" column gives 0.98 / 0.98 / 0.93 / 0.99 (≈97, my average).
> - **π0** is 94.1 in the figures, 0.92 / 0.97 / 0.82 / 0.98 on the website, and 0.90 for Spatial in the README's motivation table.
> - **Fig. 7 mixes units.** Some cells are fractions (π0.5 Object Env "0.73", Spatial Task "0.01"), others percentages ("46.0"). The README confirms 73% and 1%.
> - **The task formula** $\mathcal T^{(T)}=(l,e,G^{(T)})$ keeps the instruction $l$ unchanged, while the examples change it.
> - **Copied baselines diverge**: π0.5 task is 0.75 in PEAR and the README, 1.3 in VPP2.
>
> None of this changes the headline. Use the README leaderboard as the reference.

> [!question] What are the position-perturbation units, and is Fig. 4's 2D map measured or interpolated?
> The text says success collapses "once the displacement exceeds 0.2 units" without naming the unit (presumably metres in the LIBERO table frame).
>
> The README only ships separate X-axis and Y-axis offsets (0.1–0.5), yet Fig. 4 shows a full 2D contour map.
>
> Also unclear: whether the leaderboard's "Pos" column uses the object swap of Fig. 6 or these offsets.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Base benchmark**: [[libero]]
- **Other LIBERO robustness variants**: LIBERO-Plus (used in [[pear]]); LIBERO-OOD / Temporal Ratio (Mishra et al., used in [[vpp2]]); Harness VLA
- **Methods evaluated here in the library**: [[pear]], [[aspire]], [[rax]], [[vpp2]]
- **VLA generalisation probes cited by the paper**: "From intention to execution" (Fang et al. 2025); "Exploring the limits of VLA manipulations in cross-task generalization" (Zhou et al. 2025)

## TODO

- [ ] Check in the released BDDL files whether the leaderboard's position perturbation is the object swap (Fig. 6) or the X/Y offsets (Fig. 4), and how many distinct perturbed layouts each task gets
- [ ] Find the source of VPP2's π0.5 task value (1.3) and π0 position value (0.5), which differ from the LIBERO-PRO leaderboard
