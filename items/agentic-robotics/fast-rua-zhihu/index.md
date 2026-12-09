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
tldr: A Chinese-language walkthrough of Fast-RUA that goes beyond the paper by reading its released code. It documents the single-tool Python harness (free perception and measurement calls vs step-costing motion, structured one-line feedback, a six-part system-prompt "manual") and the full SFT and RL configs. The RL turns out to be PEAR's recipe (bypass-mode REINFORCE with GRPO advantages, DAPO group filter, score centering, no KL, lr 1e-6, 128 groups × 8) plus an 80% skip of already-solved initial states. SFT runs at lr 1e-5 for 2 epochs on one-sample-per-turn data that drops every turn whose code raised an error.
status: read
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

A detailed Chinese write-up of [[fast-rua]] in three parts: the paper's story and numbers, the **harness tool interface**, and the **SFT and RL training details**. Its value over the paper is the second and third parts, which come from reading the released repository (file names such as `vision/scene.py`, `sft/scripts/export_episodes_to_sft.py`, `configs/training.yaml` and `rl/scripts/run_rl_libero.sh` are cited). I checked the main RL config values (KL, entropy, loss aggregation, lr, sampling, group filter, score centering, staleness, initial-state skip), the SFT hyperparameters, the export filters and the image window against the public repo (github.com/roboterax/Fast-RUA, 2026-12-09); they match. Other details (VQA answer-length cutoff, batch layout, 27B-Real data counts, 44-update checkpoint) are as stated in the post. The post's results tables repeat the paper's numbers (RoboLab-120, MMMU/RealWorldQA/ERQA, the five real-robot tasks), and the per-task real-robot numbers match the paper's Table 2.

Author and publication date are not recorded: the Zhihu page returned 403 to automated fetching. The text was pasted by me.

## Key Points

**Harness: one tool, a persistent Python session**
- The model gets a single tool, `python(code)`, not a list of function-calling actions. Each turn is one "cell" executed in a persistent session with `robot`, `np` and `math` predefined; variables carry across turns. Feedback is only printed output, the last expression's value and errors; images are attached only when the model calls `robot.look()`. One cell can hold a whole phase (approach → grasp → check → lift → carry → place → check) with `if` branches, which the post names as one reason latency is low.
- The API is split by cost: **looking and measuring are free, moving costs simulation steps** (1 step = 0.05 s of sim time). Motion calls are `robot.goto` (absolute, relative `by=`, or `dry_run=True` to check reachability for free), `robot.arc` (doors, hinges), `robot.gripper`, `robot.home`, `robot.wait`. Perception calls `robot.look`, `robot.find` (SAM3 with text, click, multi-point or box prompts), `robot.measure`, `robot.to_world` and `robot.to_pixel` pause the simulation.
- Motion targets the **grasp point** (midpoint of the finger pads), not the flange, with pitch/yaw/roll angles whose ambiguities are spelled out in the prompt. IK, joint limits and elbow-straightening protection are hidden; an unreachable target raises `NotExecuted` with a reason and guarantees the arm did not move.
- **`robot.measure` is where the 3D geometry is offloaded.** It returns a `Thing` with 3D center, top height, size, a suggested grasp yaw and the support-surface height. Internally: cross-camera mask matching (sample points along the mask's center ray, SAM3-click them in other cameras, score by whether the two view frusta explain each other), a multi-view **visual hull** with corrections for its known wedge-on-top and tail-behind artifacts, a single-view fallback that assumes the object rests on the support surface and prints a ⚠ warning, object memory with global ids (including following an object in the gripper), and removal of the robot's own pixels. An RGB-only variant keeps the same interface and adds an `.err_mm` error estimate, so the same training data transfers between depth and no-depth settings.
- **Feedback is one line of text plus programmable fields.** Problems come first (`BLOCKED`, `short of target`, `closed fully`, ⚠), every result shows the remaining step budget, and fields like `.ok`, `.holding`, `.center`, `.top` let the model branch in code. Exceptions are layered (`ValueError`, `NotExecuted`, `NotFound`, `RobotError`) and say what to change.
- The system prompt is a six-part "manual": rules, world frame, API, seeing (Look → Find → Measure → re-measure up close → check with marks), acting (recipes for top/side grasps, bowl rims, drawers in 4–6 cm pulls, doors with `arc` in 20–40° steps, knobs, buttons), and checking. It gives step-cost rules of thumb (10 cm move ≈ 15–20 steps, 90° wrist turn ≈ 45, home ≈ 70; one pick-and-place ≈ 130–160 steps). At most 20 images stay in context; older ones become a text note and the prompt asks the model to describe images in its own words. The real-robot prompt adds pose priors, and `--task-skill` injects per-task skill documents (e.g. Tower of Hanoi, marker in cup).

**SFT**
- Export filters (`export_episodes_to_sft.py`): successful episodes only; exactly one `python` call per reply; code must pass `ast.parse`; **any turn whose code raised an error is dropped**, except a final `EpisodeOver`. The simulator's success verdict is hidden from the history. Each turn becomes one sample (full prefix, loss on the last assistant reply only), so a 30-turn episode gives 30 samples. Train/val split by episode. The image window matches deployment (keep at most 20, the first 3 always, trim to 14, replace dropped ones with `[earlier picture omitted]`).
- Concise reasoning: `enable_thinking=False`, an empty `<think>` block before every target. VQA co-training: questions from FineVision and LLaVA-OneVision-1.5, answers self-generated by the base model **with thinking on**, answers over 8,192 tokens dropped. Result: one model, short non-thinking replies for robot turns and thinking replies for general VQA.
- Loss: `0.5 × loss_action + 0.5 × loss_vqa`, each averaged over its own tokens, made exact across gradient accumulation and data parallelism (the paper's Eq. 2). Loss on assistant spans only.
- Hyperparameters: lr **1e-5**, cosine, 3% warmup, weight decay 0, grad clip 1.0, global batch 64 (27B: micro-batch 1 × accumulation 2 × 32 GPUs), **2 epochs**, max length **139,264 tokens**, DeepSpeed ZeRO-2, bf16, **frozen vision encoder**. 27B and 9B on 4×8 GPUs, 4B on 2×8.
- Real-robot checkpoint (27B-Real): adds 466 RoboLab episodes and 170 episodes (3,525 turns) from 11 FR3-aligned sim task families, 31,327 turns in total, same 50:50 VQA mix, no real-robot data.

**RL**
- Environment: four LIBERO suites; a `libero_robotiq` variant swaps in the Robotiq 2F-85 gripper and FR3-calibrated 1280×720 cameras for sim-to-real. Episodes are capped at 60 turns and 1,800 s plus LIBERO's own step budget. Terminal 0/1 reward only; the length penalty exists only for the no-SFT ablation.
- Algorithm (`configs/training.yaml`, `base.yaml`): GRPO advantages, group size 8, **128 groups × 8 = 1,024 trajectories per step**, one update per step, **no KL and no reference model**, entropy coefficient 0, **token-mean** loss, **lr 1e-6**, temperature 1.0 with **top_p 1.0** (a config comment explains that truncated sampling plus full-vocabulary training log-probs would let negative advantages push up never-sampled tail tokens), **DAPO group filter** with replacement, and **score centering** on the sampler's top-32 log-probs with bypass-mode REINFORCE.
- **Initial-state downsampling** (Fast-RUA-specific): once a state's whole group of 8 succeeds, later draws of it are skipped with probability 0.8; the remaining 20% monitor regression and restore normal sampling after repeated failures.
- System: fully asynchronous. Separate trainer machines (FSDP2 + Ulysses sequence parallelism) and rollout machines (standalone vLLM, CPU-rendered LIBERO, a SAM3 server); groups are consumed as they finish, weights sync every step, in-flight episodes continue under new weights, and a group may be **at most 4 versions stale** before it is dropped. LMCache for cross-turn KV reuse, AdamW state offloaded to CPU, Liger kernels, checkpoint every step. Default launch: 2 trainer + 3 rollout nodes, `GPU=b200`.
- The released 27B-RL checkpoint is listed at **44 updates**, more than the 30 in the paper's curve.

## Claude's Take

> [!claude] Fast-RUA's "GRPO" is PEAR's RL recipe
> The post's config table lines up with PEAR's Table 1 almost exactly: GRPO advantages with the DAPO filter, score centering with bypass-mode REINFORCE, no PPO clipping, no KL, entropy 0, token-mean, lr 1e-6, temperature 1.0, 128 groups × 8. The post says the RL code is built on PEAR, verl and LMCache. The RL-side differences are the 80% skip of solved initial states and a looser staleness bound (up to 4 versions; PEAR reports a 1–2 version lag in practice). So the paper's RL-cost comparison with PEAR really isolates harness + SFT + non-thinking mode, not a different optimizer. That makes the controlled "PEAR + harness" ablation even cleaner than the paper presents it.

> [!claude] SFT never shows the model a failed tool call
> The exporter drops every turn whose code raised an error and keeps only successful episodes. The student therefore learns "write it right the first time" from the teacher, but never sees an error message followed by a fix. Recovery behaviour has to come from RL (where errors do happen) or from the base model. This fits the authors' own limitation that hard planning and failure recovery may need more reasoning, and it is a design choice worth checking if the real-robot failures turn out to be unrecovered errors.

> [!claude] The harness is where most of the engineering lives
> The paper describes the harness in a paragraph. The post shows it is a substantial piece of robotics engineering: a visual-hull measurement stack with artifact corrections, object memory, self-masking, a free/costly split between perception and motion, reachability dry runs, error messages that say what to change, and a prompt manual with step-cost rules of thumb and manipulation recipes. This supports reading Fast-RUA's gains (e.g. base model 1.6% → ~20% on LIBERO from the harness alone) as largely a perception-and-interface result, with the learned part being the short tool-calling policy on top. It also means comparisons with harness-free agents like [[pear]] mix two variables, as the [[fast-rua]] note already says.

> [!question] Small mismatches between the post and the paper or repo
> The post says the first two images are always kept at inference but describes the SFT exporter as keeping the first 3; the exporter's default `keep_initial` is 3, and I did not check the inference harness. The 44-update release checkpoint vs 30 updates in the paper is not explained. The post also says the README credits a Qwen4-35B-A3B variant with higher RoboLab success at under half the 27B latency, but no numbers are given there.

## Discussion Log

- **2026-12-09**: Initial write-up from the pasted post. RL and SFT config values, the SFT export filters and the image window checked against the public repo.

## My Notes

## TODO

- [ ] Check the inference harness's image window (2 vs 3 initial images kept) and whether the paper's 88.76% curve uses the 30-update or 44-update run
