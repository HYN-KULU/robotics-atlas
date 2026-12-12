---
type: blog
title: "Fast-RUA explained: harness interface, SFT and RL training details (Zhihu)"
short: Fast-RUA on Zhihu
authors: []
source: Zhihu column (Chinese)
url: https://zhuanlan.zhihu.com/p/2113759949260075197
date:
categories: [agentic-robotics]
keywords: [robot-use agent, tool use, 3D perception, supervised fine-tuning, GRPO, score centering, asynchronous RL, concise reasoning, sim-to-real]
tldr: A Chinese walkthrough of Fast-RUA that reads its released code. Two things the paper does not say. The harness is one Python tool where looking and measuring are free and moving costs steps. The RL is PEAR's recipe (REINFORCE with GRPO advantages, no KL, lr 1e-6, 128 × 8) plus skipping already-solved start states.
status: read
tier: B
tier_why: "Code-reading companion to Fast-RUA; skim only for the two facts the paper omits"
idea: open-rua
added: 2026-12-09
reviewed:
cover:
related:
  - id: fast-rua
    note: The paper this post explains; the post adds harness-API and training-config details read from the released repo
  - id: pear
    note: Fast-RUA's RL code is built on PEAR's; the post's RL config matches PEAR's Table 1 almost knob for knob
  - id: sft-grpo-primer
    note: Background for the post's SFT/GRPO terms (loss masking, group filter, clipping, KL); the post resolves the primer's open question on Fast-RUA's RL loss
  - id: code-as-world
    note: Same idea of offloading geometry to code and tools so the model's reasoning stays short
---

## Summary

A Chinese write-up of [[fast-rua]] in three parts:

1. The paper's story and numbers (same as the paper).
2. **The harness tool interface**, read from the code.
3. **The SFT and RL training details**, read from the configs.

Parts 2 and 3 are the reason to keep it: the paper covers the harness in one paragraph and the RL loss in one equation.

**How much to trust it.** I checked the RL settings, SFT hyperparameters, export filters and image window against the public repo (github.com/roboterax/Fast-RUA, 2026-12-09), and they match. The per-task real-robot numbers match the paper's Table 2. A few details are only from the post: the VQA answer-length cutoff, the batch layout, the 27B-Real data counts and the 44-update checkpoint.

**Missing metadata.** Author and date are blank because Zhihu returned 403 to automated fetching. The text is from your paste.

## Key Points

### 1. The harness: one tool, free looks, costly moves

{{viz: viz/harness.html height=640 caption="The Fast-RUA harness from the post: one turn, the API split by cost, the robot.measure pipeline and step costs (click and hover)"}}

**One tool.** The model gets a single tool, `python(code)`, not a set of grasp/place function calls.

- Each turn is one Python cell in a persistent session. Variables survive across turns.
- One cell can run a whole phase (approach → grasp → check → lift → place → check) with `if` branches. The post names this as one reason latency is low.

**The API is split by cost.**

| | Calls | Cost |
|---|---|---|
| Perceive | `look`, `find` (SAM3), `measure`, `to_world`, `to_pixel`, `state` | Free, sim paused |
| Move | `goto`, `goto(by=)`, `arc`, `gripper`, `home`, `wait` | Steps (1 step = 0.05 s) |
| Check | `goto(..., dry_run=True)` | Free |

**Motion is made easy to get right.**

- Targets are the **grasp point** (between the finger pads), not the flange.
- IK, joint limits and elbow protection are hidden inside.
- An unreachable target raises `NotExecuted` with a reason, and the arm has not moved.

**`robot.measure` does the 3D geometry.** This is where "offloading spatial computation" actually happens:

1. Match the object's mask across cameras.
2. Intersect the views (visual hull), with fixes for its known artifacts.
3. Fall back to one view with a ⚠ warning if needed.
4. Remember the object under a global id.

The RGB-only variant keeps the same interface, so training data transfers between depth and no-depth setups.

**Feedback is one line, problems first.** Example from the post:

```
Grip: closed on something ~3.4 cm wide (holding) 12 steps [250 steps left]
```

Every result also has fields for code (`.ok`, `.holding`, `.center`), so the model can write `if not g.holding: ...`.

**The system prompt is a six-part manual.**

| Part | Content |
|---|---|
| 01 rules | Success criteria, step budget, no partial credit |
| 02 world | Base frame, camera orientations, angle conventions |
| 03 api | The tables above and the return formats |
| 04 seeing | Look → Find → Measure → re-measure close up → check with marks |
| 05 acting | Recipes: grasps, drawers (4–6 cm per pull), doors (`arc`, 20–40° per call), knobs, buttons |
| 06 checking | Check every step; on failure change parameters, don't retry blindly |

Two more details: at most 20 images stay in context, and real-robot runs can load per-task skill documents (`--task-skill`).

### 2. SFT: short, error-free replies

{{viz: viz/training.html height=540 caption="The SFT data path and the RL loop as configured in the released code (click a stage; green notes compare with PEAR)"}}

**Data filters.** From successful GPT-6 Astra episodes, a turn is kept only if:

- it has exactly one `python` call,
- the code parses,
- the code ran without an error (a final `EpisodeOver` is allowed).

Each kept turn becomes one sample: full history in, last reply as the target. The 2,793 episodes give 33,932 samples.

**Short-reply format.** Thinking is disabled, so every target is an empty `<think>` block followed by one or two sentences and code.

**Guarding general skills.** Half of each batch is VQA, answered by the base model itself with thinking on. The two losses are averaged separately and then weighted 50:50.

| Setting | Value |
|---|---|
| Learning rate | 1e-5, cosine, 3% warmup |
| Epochs | 2 |
| Global batch | 64 |
| Max length | 139,264 tokens |
| Vision encoder | Frozen |

**Real-robot checkpoint (27B-Real).** It adds 466 RoboLab episodes and 170 episodes from 11 FR3-aligned sim task families. No real-robot data is used.

### 3. RL: PEAR's loop plus one trick

| Knob | Fast-RUA (repo) | [[pear]] (paper) |
|---|---|---|
| Advantage | GRPO, group of 8 | Same |
| Loss | REINFORCE, no clipping, token-mean | Same |
| KL / entropy | None / 0 | Same |
| Learning rate | 1e-6 | Same |
| Batch | 128 groups × 8 | Same |
| Group filter | Drop all-same groups, refill | Same |
| Off-policy fix | Score centering, ≤ 4 versions stale | Score centering, 1–2 versions in practice |
| Start states | **Skip solved ones 80% of the time** | Task curriculum |

The one Fast-RUA-specific trick is the last row. After a start state goes 8/8, it is mostly skipped, so compute goes to states the model hasn't learned yet.

Other details:

- Reward is 0/1 only. The length penalty exists only for the no-SFT ablation.
- Sampling uses top_p 1.0. A config comment explains why: truncated sampling plus full-vocabulary training would push up tail tokens that were never sampled.
- The released 27B-RL checkpoint has 44 updates; the paper's curve shows 30.

## Claude's Take

> [!claude] The RL is PEAR's, so the comparison with PEAR is cleaner than it looks
> Same loss, filter, learning rate and batch. The 30× cost gap with [[pear]] therefore comes from the harness, SFT and short non-thinking replies, not from a better optimizer.

> [!claude] SFT never shows a failed tool call
> Turns whose code raised an error are dropped. The model learns to write correct code first time, but never sees an error followed by a fix. Recovery has to come from RL. This matches the authors' own limitation on failure recovery.

> [!claude] Much of the gain is interface engineering
> The harness alone lifts the base model from 1.6% to about 20% on LIBERO. Behind that is a real perception stack: visual hull, object memory, self-masking, reachability checks and error messages that say what to change. The learned part is the short tool-calling policy on top.

> [!question] Small mismatches
> - The post says 2 initial images are always kept at inference, but 3 in the SFT exporter. The exporter's default is 3; I did not check the inference harness.
> - The 44 vs 30 updates is not explained.
> - The post says the README credits a Qwen4-35B-A3B variant with better RoboLab results at under half the latency, but gives no numbers.

## Discussion Log

- **2026-12-09**: Initial write-up from the pasted post; configs checked against the repo.
- **2026-12-09**: Restructured into short sections and tables; added the harness and training visualizations.

## My Notes

## TODO

- [ ] Check the inference harness's image window (2 vs 3 initial images) and whether the paper's 88.76% curve is the 30-update or 44-update run
