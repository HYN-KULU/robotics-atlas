---
type: paper
title: "Dream What I Can: Sparse Visual Planning for Long-Horizon Robot Manipulation"
short: DreamCan
authors: [Chongkai Gao, Wenlong Huang, Haonan Chen, Lin Shao, Yilun Du, Jiajun Wu, Ruohan Zhang, Li Fei-Fei]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.24981
website: https://dreamcan.github.io/
code: https://github.com/HeegerGao/DreamCan
categories: [world-action-model]
keywords: [video generation, visual planning, subgoal discovery, goal-conditioned policy, hierarchical policy, offline RL, reachability, dynamic programming, test-time compute, LIBERO]
tldr: "A LoRA-tuned Wan2.2-5B video model plans a short sequence of sparse subgoal images, and a 0.1B goal-conditioned policy executes them. The subgoals are discovered without labels: a reachability value (action-free goal-conditioned offline RL) and a task-progress value score every frame, and dynamic programming picks K frames that trade the two off. With the same policy, these subgoals beat language, dense-video and uniform-subgoal plans everywhere (LIBERO-Long 91.2% vs 82.4–84.0%; real bimanual tasks 40–65% vs ≤ 25%)."
status: to-read
tier: B
tier_why: "Video subgoals discovered by reachability from action-free video"
idea: world-action-models
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: galatea
    note: Same "video model as planner" stance, but GALATEA grounds dense generated video with a sim-trained tracker; DreamCan instead generates only sparse, reachability-checked subgoals
  - id: dex4d
    note: Also executes generated video plans (Wan2.6 → object point tracks) with a task-agnostic goal-conditioned policy; dense tracks vs sparse subgoal images
  - id: vpp
    note: Video-prediction policy that uses the video model's representation directly; DreamCan keeps planner and policy fully decoupled (they share only images)
  - id: vpp2
    note: Coupled world-action model; DreamCan argues for decoupling and sparse temporal granularity instead
  - id: ctrl-world
    note: Another use of video world models for manipulation (action-conditioned policy evaluation rather than planning)
  - id: libero
    note: LIBERO-Long is the main simulated benchmark (91.2% with a 0.1B policy)
---

## Summary

**Problem.** Video models know a lot about how manipulation unfolds, but "a plausible visual future is not necessarily one a robot can realize." Dense generated videos drift and hallucinate over long horizons, and a single goal image leaves too much for the controller.

**Idea.** Plan in *sparse* subgoal images, and pick them so each one is both:

| Property | Question it answers | How it's estimated (from action-free video) |
|---|---|---|
| **Reachability** $R(s_i, s_j)$ | Can the controller get from here to there reliably? | Goal-conditioned offline RL (expectile value learning) on frozen RADIO features |
| **Task utility** $U(s_j)$ | Does this state make progress on the instruction? | LoRA-tuned RoboMeter progress model, or a VLM + SAM masks |

A dynamic program picks K frames per demo that balance the two. These annotated sequences then fine-tune **Wan2.2-TI2V-5B** into a planner, and a small **0.1B** goal-conditioned flow-matching policy executes the plan. The name echoes SayCan: utility ≈ "say", reachability ≈ "can", but without a predefined skill vocabulary.

**Main results.** Same policy, only the plan changes:

- LIBERO-Long: 91.2% vs 82.4–84.0% (uniform / dense video).
- PushT: 86% vs 70–72%.
- Real bimanual YAM tasks: 40 / 65 / 55% vs at most 25% for any baseline.

## Method

![Overview](figs/fig1-overview.webp)
*Paper Fig. 1: sparse subgoal discovery (top left), hierarchical execution (bottom left), headline results (right).*

**Why not the obvious plan formats** (paper Fig. 2, on Push-T):

- **Language** doesn't say where to make contact or which way to push.
- **Dense video** accumulates errors: tracking IoU of the executed vs planned frames decays from 0.99 to 0.00 along the plan.
- **Uniform subgoals** can be "too hard" or "too easy", and they land inside detours of suboptimal demos.

![Why not language, dense video, or uniform subgoals](figs/fig2-planning-representations.webp)
*Paper Fig. 2: failure modes of the three alternative plan representations on Push-T.*

### 1. Subgoal selection by DP

For a demo $s_0..s_T$, choose $0 = t_0 < t_1 < \dots < t_K \le T$ (gap ≥ δ) minimizing

$$\sum_{k=1}^{K}\big[w_r\,c_R(t_{k-1},t_k) + w_s\,\Omega_k(t_{k-1},t_k)\big] - w_g\,U(s_{t_K})$$

- $c_R = -\log \mathrm{clip}(R)$ penalizes hard hops.
- $\Omega_k$ is a spacing prior around an even split of the remaining frames.
- Utility only enters at the endpoint, because consecutive utility gains telescope.
- Exact backward recursion, $O(KL^2)$. The final frame $s_T$ is appended as the last target.

{{viz: viz/subgoal-dp.html height=680 caption="Illustrative · not paper data: the paper's DP objective on a toy demo with a dropped object. Change the weights and compare against uniform subgoals."}}

![Subgoal annotation on box folding](figs/fig3-subgoal-annotation.webp)
*Paper Fig. 3: reachability, utility and DP cost curves for Box Folding (four subgoals shown; the task uses twelve).*

### 2. Planner: Wan2.2 → sparse subgoal sequence

- **One latent per subgoal.** Each subgoal image is repeated 4× before the causal VAE (temporal compression 4), so every subgoal gets its own latent slot.
- **Fine-tuning.** LoRA on the DiT; VAE and text encoder frozen. Conditioning frames are sampled throughout the trajectory, so the planner can replan from any state.
- **Prefix conditioning for search.** With p = 0.7 the planner is trained on a random clean prefix of already-fixed subgoals. At test time it can then keep some subgoals and regenerate only the tail, which is what enables "anchored" search.

### 3. Policy: 0.1B goal-conditioned flow-matching Transformer

- Inputs: observation, proprioception, language, and several future subgoals (not just the next one), all in the same frozen RADIO feature space.
- **Planner and policy share no gradients or features.** The only interface is the subgoal images, so either side can be swapped out.
- Closed-loop replanning takes 1.03 s per planning step on an RTX 5090.

## Key Results

{{viz: viz/results.html height=590 caption="Paper Tables II–V: planner representations with a fixed policy, comparison with large VLAs/WAMs, real-world YAM results, Language Table planning and the DP ablation"}}

| Setting | Best baseline | DreamCan |
|---|---|---|
| LIBERO-Long, same 0.1B policy | 84.0% (dense video) | **91.2%** |
| PushT, same policy | 72.0% (uniform subgoals) | **86.0%** |
| Language Table "make a line" | 71.0% (dense video) | **86.0%** |
| Language Table planning vs VLP (3 tasks) | 56 / 78 / 15% | **86 / 100 / 52%** |
| Real: box folding / packing (unseen) / line | 10 / 20 / 25% (uniform) | **40 / 65 / 55%** |
| LIBERO-Long vs large models | π0.5 92.4%, Lingbot-VA 98.5% | 91.2% |

**Other findings:**

- **Reachability of the chosen subgoals** (Fig. 8): replaying LIBERO-Long to each ground-truth subgoal and handing control to the policy, segments succeed on average 0.98 for DreamCan subgoals vs 0.88 for uniform ones.
- **Suboptimal data** (Fig. 5, RoboMimic-MH Square): adding 5 → 200 suboptimal action-free demos raises DreamCan's success; uniform subgoals fluctuate and dense video barely improves. Only plotted, no table.
- **Test-time search** (Fig. 7, make a line): anchored search lifts final task progress as generator calls grow. Dense video under the same search stays below DreamCan's *unsearched* result.
- **Language steering** (Fig. 9): different instructions produce different plans from the same start, and a VLM-written progress function can select the right rollout.

![Real-world setup](figs/fig6-real-world.webp)
*Paper Fig. 6: dual-arm YAM setup and DP-selected subgoals for the three real tasks.*

## What matters: Ablations

Table IV, LIBERO-Long, same planner and policy training; only the DP objective changes:

| DP terms | Success |
|---|---|
| Spacing only (S) | 81.8% |
| Reachability + spacing (RS) | 74.2% |
| Utility + spacing (US) | 78.0% |
| Reachability + utility (RU) | 83.8% |
| **All three** | **91.2%** |

- **Spacing only, or no spacing, ≈ uniform planning.** Spacing alone gives 81.8% vs 82.4% for uniform subgoals.
- **Without reachability or without utility, ≈ end-to-end policy.** RS gives 74.2% and US 78.0%, vs 79.2% for E2E. That's *worse* than spacing alone: one term without the other picks bad subgoals.
- **Reachability isn't just elapsed time** (Fig. 10). The learned value tracks the shortest-path hitting time across the dataset, not the gap in demo time. On a demo with a dropped nut, R from the grasp frame falls during the drop and rebounds to 0.80 at the regrasp, where a time-decay prior would give 0.004.

## Limitations (per the authors)

The paper has no limitations section. The constraints it states along the way:

- **Reachability is "dataset-supported"**: it assumes the downstream controller is broadly as capable as the behavior in the recorded data.
- **Utility needs a progress model per domain**: RoboMeter + LoRA for most tasks, and VLM + SAM masks for Language Table's spatial goals.
- **It is still below the strongest large models** on LIBERO-Long (π0.5 92.4%, Lingbot-VA 98.5%).

## Claude's Take

> [!claude] The clean result is the controlled comparison, not the comparison with VLAs
> Table III's top block holds the 0.1B policy, budget and protocol fixed and changes only what the planner outputs. That isolates the plan representation, and value-selected sparse subgoals win on every task. The "comparable to π0.5" framing is weaker. Those LIBERO-Long numbers come from each baseline's own paper. And "0.1B" counts only the controller: every replanning step also runs a LoRA-tuned **5B** Wan2.2 (1.03 s on an RTX 5090).

> [!claude] Real contribution: labels for free, from action-free video
> The DP annotation needs no actions and no human segmentation, just two learned value functions. That's why suboptimal videos help: reachability lets the DP skip detours that uniform sampling lands in. It's a sensible bridge between keyframe discovery and world-model planning, and the decoupled image interface makes the planner reusable across controllers.

> [!claude] The ablation is more interesting than it looks
> Reachability + spacing (74.2%) and utility + spacing (78.0%) are both *worse* than spacing alone (81.8%). One term without the other actively hurts. Reachability alone favors "too easy" nearby frames; utility alone favors useful but unreachable ones. The trade-off is the method, not either value function.

> [!claude] The real-robot numbers are modest in absolute terms
> 40% on box folding and 55% on make-a-line from 20 trials each are large relative gains (baselines 0–25%), but far from deployable. Dense video planning gets 0–5% on real hardware, which supports the paper's point about long-horizon hallucination.

> [!question] Is the low-level policy shared across planners on the real robot?
> For simulation the paper says the same policy architecture is used for all methods. For Table V it doesn't say whether each planner got a policy trained on its own subgoal distribution, or one shared goal-conditioned policy. That matters for reading the 0–25% baselines.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- SuSIE (Black et al., ICLR 2024): subgoal images from a pretrained image-editing model.
- VLP, Video Language Planning (Du et al., ICLR 2024): the language-plan baseline.
- VLA-OS (Gao et al., NeurIPS 2026): same first author; dissects planning representations inside VLAs.
- RoboMeter (Liang et al., 2026): the task-progress model behind utility.
- HIQL (Park et al., NeurIPS 2023): action-free goal-conditioned value learning used for reachability.

## TODO

- [ ] Check the released code for how K and the DP weights are set per task (12 subgoals for box folding, 15 for Language Table)
