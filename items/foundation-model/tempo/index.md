---
type: paper
title: "TEMPO: Learning Temporal Context for Dynamic Robot Manipulation"
short: TEMPO
authors: [Zhenyang Feng, Jimin Heo, Erik B. Sudderth, Unnat Jain]
year: 2026
venue: CoRL 2026
arxiv: https://arxiv.org/abs/2609.16864
website: https://tempo-robot.github.io/
code:
categories: [foundation-model, datasets-benchmarks]
keywords: [VLA, pi0.5, dynamic manipulation, asynchronous inference, real-time control, video foundation model, proprioceptive history, state aliasing, bimanual manipulation, flow matching]
tldr: Single-frame VLAs fail on moving objects for two reasons the authors name motion ambiguity (one frame has no velocity) and state aliasing (identical frames at different task phases need opposite actions). TEMPO adds two small inputs to a π0.5-family VLA — a motion token from a frozen SAM 2.1-Tiny attending over cached past frames, and 10 bucket means of the last 300 proprioceptive commands — for 2M extra parameters and ~1.5 ms. On four real bimanual tasks (50 rollouts each) Bottle Handover goes 38% (VLASH) → 74%, and on untrimmed Flick Catch / Wine Pour both async baselines score 0% vs 68% / 97.6%.
status: to-read
tier: B
tier_why: "Two small inputs fix single-frame VLAs on moving objects"
added: 2026-12-10
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: ode-policy
    note: Both feed the policy its own recent commands. ODE Policy seeds an action ODE from the last command; TEMPO summarizes the last 10 s of commands into 10 tokens to tell task phases apart
  - id: robottt
    note: Another answer to "VLAs are Markovian". RoboTTT keeps long context in test-time-trained fast weights; TEMPO uses two fixed-size summaries (motion token + bucketed proprioception)
  - id: mate
    note: Asynchronous / multi-rate execution addresses when actions are applied; TEMPO argues this is complementary to what the policy is conditioned on
  - id: rdp
    note: Slow-fast policy split for reactivity; TEMPO instead adds temporal inputs to a single VLA running asynchronously
---

## Summary

**Problem.** VLAs act on one observation at a time. That works for objects at rest but not for a bottle carried past the robot or a ball flicked off a shelf.

**Two named failure modes:**

| Failure | What goes wrong | Missing signal |
|---|---|---|
| Motion ambiguity | One frame shows where the object is, not where it's going | Recent visual history |
| State aliasing | Reaching for a plate and releasing it look the same, but need opposite actions | The robot's own recent actions |

Their claim: both are **representation** gaps, not latency or capacity gaps. Faster inference (RTC, VLASH) gives a fresher frame, but still a single frame.

**Core idea.** Two plug-in inputs, about 2M parameters (0.08%) on top of a pretrained VLA:

- **TEMPO_MOT**, a motion token from a frozen video model;
- **TEMPO_ACT**, a compact proprioceptive history.

![TEMPO overview](figs/fig1-overview.webp)
*Paper Fig. 1. Four dynamic tasks; a single-frame VLA can't tell velocity or task phase; TEMPO adds a motion representation and proprioceptive history.*

## Method

![TEMPO architecture](figs/fig3-architecture.webp)
*Paper Fig. 3. TEMPO_MOT cross-attends current-frame features against cached past frames; TEMPO_ACT bucket-pools recent commands; both join the VLM prefix, and TEMPO_ACT also conditions the action expert through an AdaRMS residual.*

**TEMPO_MOT (scene motion).**

- A frozen SAM 2.1-Tiny encodes each frame once and caches the features for the last W−1 frames.
- The motion code = cross-attention from current-frame features (queries) to the cached ones (keys/values).
- It runs in a background thread at sensor rate (~11 ms/frame on an RTX PRO 6000). The policy just reads the latest token.

**TEMPO_ACT (task phase).** Take the last H = 300 commands, split into K = 10 buckets of L = 30, and average each bucket (Eq. 2). Buckets before episode start are zero with a pad flag. This is parameter-free and always 10 tokens; a longer horizon just means bigger buckets.

{{viz: viz/aliasing-toy.html height=620 caption="Why bucketed proprioceptive history resolves state aliasing (Illustrative · not paper data)"}}

**Integration.**

- Built on VLASH's asynchronous π0.5 pipeline, so gains over VLASH isolate the new inputs.
- The new conditioning path is zero-initialized; the flow-matching loss is unchanged.
- Median forward time 35.3 ms vs 33.8 ms for VLASH (RTC: 127.7 ms per chunk).

**Setup.** Two 7-DoF I2RT YAM Ultra arms with parallel grippers, three cameras at 30 Hz, policies at 30 Hz.

![Tasks](figs/fig4-tasks.webp)
*Paper Fig. 4. Bottle Handover, Drop Catch, Flick Catch, Wine Pour (beads poured into a moving pot).*

## Key Results

{{viz: viz/results.html height=870 caption="Success, failure modes, backbones/ablations and motion probing (paper Tables 1–7, Fig. 5, A2, A3)"}}

**Main table** (Table 4; 50 real rollouts per cell; Wine Pour = % bead mass retained):

| Method | Bottle Handover | Drop Catch | Flick Catch* | Wine Pour* | Avg |
|---|---|---|---|---|---|
| RTC | 44 | **80** | 48 | 80.8 | 63.2 |
| VLASH | 38 | 38 | 20 | 94.0 | 47.5 |
| TEMPO | 74 | 66 | 66 | 98.1 | 76.0 |
| TEMPO + UVT | **88** | **88** | **76** | 96.7 | **87.2** |

\*Trimmed versions: the release-and-retract phase was cut from training and evaluation so the baselines could score above 0.

**Untrimmed tasks** (Table 1): RTC 0% / 0%, VLASH 0% / 0%, TEMPO 68% / 97.6% on Flick Catch / Wine Pour.

**Plug-and-play** (Table 5, Bottle Handover): π0.5 26 → 56%, RTC 44 → 80%, VLASH 38 → 74%.

## What matters: Ablations and probing

- **Both signals needed** (Table 6): ACT only 52%, MOT only 56%, both 74% (VLASH 38%).
- **Encoder choice is flexible** (Table 2): 52–76% across four frozen video models. Reducio (76%) slightly beats SAM 2.1-Tiny (74%); SAM was kept for streaming speed.
- **Each signal matters at a different moment** (Fig. A4, one Flick Catch episode): freezing MOT hurts most when the hand starts moving (2.7 s); freezing ACT hurts most mid-task during the sweep (5.3 s).
- **Motion probe** (Table 7, MLP probe on hidden state → object velocity R²):
  - Flick Catch: TEMPO 0.57 vs ≤ 0.03 for the baselines.
  - Wine Pour: 0.44 vs ≤ 0.09.
  - Bottle Handover and Drop Catch are close (0.52 vs 0.46; 0.33 vs 0.31).
- **Failure modes** (Fig. 5): on Bottle Handover the baselines mostly "complete miss" (RTC 24, VLASH 18 of 50) — reaching where the bottle *was*. TEMPO has 10.

**TEMPO-Bench** (released): >50k frames of human–robot dynamic manipulation with per-frame object-velocity labels, plus a multiple-choice variant in MVBench / VLM4D format.

## Limitations (per the authors)

The paper has no limitations section. Constraints visible in the setup:

- Four tasks on one bimanual platform with parallel grippers; 50 rollouts per cell.
- Drop Catch is timing-bound, and RTC beats TEMPO there (80 vs 66%).
- The headline per-task numbers use trimmed tasks; only Table 1 has the untrimmed comparison, and only for TEMPO vs the two baselines.

## Claude's Take

> [!claude] The 0% vs 68% / 97.6% result is the strongest evidence, and it's about TEMPO_ACT
> Both asynchronous baselines fail every untrimmed rollout by dithering between reach and retract (Fig. A1). That is a clean demonstration that Markovian VLAs break on aliased multi-stage tasks, and that 10 averaged command buckets fix it. It's the same lesson as [[ode-policy]] (condition on your own past commands) arrived at from a different angle. It's also cheap enough that it's hard to see why any VLA would leave it out.

> [!claude] "44% → 74%" in the abstract mixes baselines
> The abstract says Bottle Handover "improves from 44% to 74%". 44% is RTC; TEMPO is built on VLASH, which scores 38%. And RTC + TEMPO reaches 80% (Table 5), higher than the main TEMPO (VLASH) row. So the honest summary is +30 to +36 points on any backbone, and the best single number is RTC + TEMPO at 80% (TEMPO + UVT at 88%).

> [!claude] The motion token is probably doing less on simple motions than the story suggests
> On Bottle Handover and Drop Catch, the baselines' hidden states already decode velocity almost as well as TEMPO's (R² 0.46 vs 0.52; 0.31 vs 0.33). TEMPO's probe advantage appears on the two tasks that were also aliased (Flick Catch, Wine Pour). Some of that may come from TEMPO_ACT knowing the phase rather than TEMPO_MOT seeing motion; the probe doesn't separate them.

> [!question] Linear or MLP probe?
> Section 3 and the abstract talk about "linearly decoding" object velocity with the R² ≤ 0.03 / ≤ 0.09 numbers, but Table 7's caption says "MLP probe". The encoder-only probe in Fig. A5 is explicitly linear. Which probe produced Table 7 is unclear.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- VLASH (Tang et al., 2025, [[song-han]]'s group): the asynchronous backbone TEMPO builds on.
- Real-Time Chunking / RTC (Black, Galliker, Levine; Physical Intelligence): the other asynchronous baseline.
- Unified Visuomotor Targets (Feng & Jain, IROS 2026): the output-side change combined into TEMPO + UVT.
- DynamicVLA (Xie et al., 2026) and F2F-AP (Wei et al., 2026): other dynamic-manipulation VLAs, not compared here.

## TODO

- [ ] Check whether TEMPO-Bench and code are released on the project page
- [ ] Look at the project-page rollouts for the untrimmed baselines' dithering
