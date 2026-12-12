---
type: paper
title: "Training Reasoning Models in Simulation to Natively Use Real Robots"
short: PEAR
authors: [Jiaming Tang, Zhuoyang Zhang, Junxian Guo, Fangzhou Zhao, Yilong Zhao, Zekai Li, Xingyang Li, Yuyang Zhao, Song Bian, Zhijian Liu, Song Han]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.18562
website: https://mit-han-lab.github.io/pear-blog/
code: https://github.com/mit-han-lab/pear
categories: [agentic-robotics, foundation-model]
keywords: [robot-use agent, reasoning model, VLM, reinforcement learning, GRPO, sim-to-real, zero-shot transfer, cross-embodiment, LIBERO, chain of thought]
tldr: Trains an open-weight 27B reasoning VLM (Qwen3.8-27B) to drive robots "like a computer-use agent". Each round it looks at camera frames and arm state, reasons in a chain of thought, and outputs a JSON end-effector pose delta for IK to execute, trained with binary-reward RL only in simulation (LIBERO, then two RoboDojo tasks) via the PEAR infrastructure. LIBERO goes from 1.6% to 74.4% (GPT-6 Astra at max effort reaches 80.6%), and the model succeeds in 18/30 zero-shot trials on an unseen real dual-arm robot (base 0/30) with no measurable loss on nine general benchmarks.
status: read
tier: A
tier_why: "The CoT + end-effector-pose recipe that Fast-RUA and FlashRobo build on and argue against"
idea: open-rua
added: 2026-12-06
reviewed: 2026-12-09
cover: figs/fig1-overview.webp
related:
  - id: rax
    note: Agent approach to robot control; the paper cites RAX among the harness-based robot-use agents it argues against, training the model end to end instead
  - id: aspire
    note: Harness-based robot agent (skill discovery with a coding agent) that this paper contrasts with its harness-free, RL-trained policy
  - id: code-as-world
    note: Both use simulation as a verifiable training signal for a 27B Qwen reasoning model with GRPO-style RL; Code-as-World trains perception/physics QA, PEAR trains closed-loop control
---

## Summary

**Robot-use agents (RUAs)** are VLMs that drive a robot the way computer-use agents drive a desktop: observe, reason, emit an action. So far they only work well with frontier proprietary models (GPT-6 Astra, Claude Fable 5.2). Open-weight models fail even simple tasks unless wrapped in a **harness**: segmentation tools, motion primitives, skill libraries.

The paper argues that robot use can be learned the way computer use is: **RL on tasks in an environment**. Here the environment is a simulator. They take **Qwen3.8-27B**, give it a minimal, embodiment-agnostic interface (camera frames + arm-state JSON in; JSON change of end-effector pose out; IK and the robot's own controller execute), and train it with **robot-use reinforcement learning (RURL)** using only a binary success reward. They use no demonstrations, no SFT, and no harness. **PEAR** (Post-training Engine for Agentic Robotics) is the infrastructure that makes this long-horizon, multi-round, ~94k-token-per-episode RL practical.

Main claims: LIBERO 1.6% → **74.4%** (near GPT-6.1 Sol / GPT-6 Astra at max effort: 76.2 / 80.6). The model is far more robust than π0.5 when the *task* changes (LIBERO-Pro "task" perturbation: **57.4% vs 0.75%**). It transfers zero-shot to LIBERO-Long, a different simulator and robot (RoboDojo), and RoboLab-120. On a real dual-arm YAM it succeeds in **18/30** trials with no real data (base 0/30), and general reasoning, coding and vision benchmarks are unchanged.

![PEAR overview](figs/fig1-overview.webp)
*Paper Fig. 1*

## Method

{{viz: viz/pipeline.html height=610 caption="One round of robot use, one RL step, and the three-stage curriculum (drawn by Claude, clickable)"}}

- **Interface (Section 3.1, Appendix H).** A robot is described as named parts with named quantities (`left_arm: {x, y, z, roll, pitch, yaw}`, `left_gripper: {width}`). The state is a JSON of current values; the action is a JSON of the same shape giving the **change** of every quantity in cm/rad. The controller moves until all targets are reached or the arm is blocked. Only the part list and a short ENVIRONMENT text (frame conventions, which way each camera's image axes point) change between the LIBERO Franka, the RoboDojo dual-arm ARX and the real YAM.
- **No tools.** The model must localise objects from pixels, decide how to grasp, and notice failures by itself. All earlier rounds stay in context.
- **RL (Section 3.2).** Binary reward from the simulator. GRPO group-normalised advantage, applied to every token of the episode (reasoning and actions alike). Plain REINFORCE with no PPO clipping, KL or entropy bonus. Fully asynchronous rollouts, with the 1–2-version policy lag corrected by **score centering** alone. All-success or all-failure groups are discarded (DAPO filter). 128 groups × 8 rollouts per step, lr 1e-6, temperature 1.0, always at "xhigh" reasoning effort.
- **Systems (Appendix A).** Built on verl + LMCache. The prefix KV cache is offloaded to CPU and concurrency is capped to keep prefix-cache hits ≈95%. Each whole episode is one training sequence (up to 256k tokens) via FSDP × sequence parallelism. Training took about **50,000 H100-equivalent GPU-hours**.
- **Curriculum (Section 3.3).** The base model succeeds on ~2% of LIBERO Goal/Spatial/Object episodes, 0.4% on LIBERO-Long and almost never on RoboDojo. Stage 1 trains on Goal/Spatial/Object (steps 1–148). Stage 2 adds LIBERO-Long (steps 149–225; this checkpoint is the "LIBERO-only model"). Stage 3 trains on two RoboDojo tasks, general pickup and align blocks (115 steps). A task is added only once transfer has made it learnable.

![One round of robot use](figs/fig2-robot-use-round.webp)
*Paper Fig. 2*

## Key Results

{{viz: viz/results.html height=690 caption="LIBERO vs frontier VLMs, robustness vs π0.5, zero-shot transfer, all 30 real-robot trials, and general benchmarks (redrawn by Claude from the paper's tables; hoverable, with table views)"}}

| Setting | Base | Ours | Reference |
|---|---|---|---|
| LIBERO avg (2,000 eps) | 1.6 | 74.4 | GPT-6 Astra max 80.6 · Sol max 76.2 · π0.5 (SFT) 96.9 |
| LIBERO-Long, zero-shot (step 148) | 0.4 | 39.0 | 53.2 after training on it |
| LIBERO-Pro, task perturbation | – | 57.4 | π0.5 0.75 |
| LIBERO-Pro, mean of 4 perturbations | – | 62.1 | π0.5 53.3 |
| RoboDojo pickup / align, LIBERO-only (zero-shot) | 10.7 / 13.0 | 39.9 / 17.0 | 71.2 / 78.8 after RoboDojo RL |
| RoboLab-120, zero-shot | 5.4 | 37.3 | Cosmos3-Nano-Policy 36.8 · π0.5 (DROID) 28.0 |
| Full RoboDojo (54 task settings) | 0.08 | 5.50 | DeepSeek-Flash 1.92 · GPT-5.5 0.88 |
| Real dual-arm YAM (30 trials) | 0/30 | 18/30 | LIBERO-only model 7/30 |
| General benchmarks, mean of 9 | 81.64 | 81.49 | all paired 95% CIs include 0 |

*Paper Tables 2, 3, 5, 6, 7; Figs. 3–7, 11. "Ours" means the LIBERO-only model in the LIBERO rows and the final model elsewhere.*

![Real-robot evaluation](figs/fig7-real-robot.webp)
*Paper Fig. 7: real-robot pickup and align-blocks trials, plus the two "reasoning tasks" (line drawing of The Starry Night; choosing phenolphthalein to test for alkalinity)*

## What matters: reasoning length and failure modes

- **Reasoning is doing most of the work.** The model is trained only at xhigh effort. At low effort it thinks 0.86k tokens/round instead of 3.23k, and LIBERO success drops from **74.4% to 21.9%** (Fig. 9). At 747 tok/s on a GB300, an xhigh round takes ~4.3 s.
- **Context is the bottleneck on long tasks.** On LIBERO, 19% (Goal) and 33% (Long) of episodes end because the 256k context fills up. On the full RoboDojo benchmark, **68.5%** of the final model's 540 episodes fail for that reason, and the model only succeeds on 21/540 (5.50% under RoboDojo's dimension-averaged rule).
- **Most sensitive perturbation is the robot's initial state** (LIBERO-Plus: 74.4 → 37.9). Background, lighting, language and camera perturbations cost only 3.6–6.9 points.
- **Real-robot failures** (Table 7): the final model's 12 failures are 6 out-of-rounds, 3 unaligned, 2 toppled, 1 ball rolled. The air pump (toppled in all 6 trials across models) and the brush are never picked up by any model.

## Limitations (per the authors)

- Small scale: two simulators, a small task set, 27B base model. Training stopped after two RoboDojo tasks for lack of GPUs.
- No SFT. They lacked in-distribution data and believe robotics data belongs in pre/mid-training.
- Slow: no length penalty, ~4.3 s per round on average, and occasionally 32k-token rounds (>30 s per move).
- Strong prompt dependence. The 27B model lacks embodiment knowledge, so harder tasks (the drawing and chemistry demos) only work after a detailed description of the robot and task in the prompt.
- One pose per round, no action chunks. Accuracy and round count depend on the controller; a bad controller can jerk or miss the target and burns the step budget.

## Claude's Take

> [!claude] The real-robot number is 30 trials, and the gains are lumpy
> "60% on a real robot" is 18/30 trials: 6/10 align blocks across 5 scenes, 12/20 pickups across 10 objects, two trials each. A 95% Wilson interval on 18/30 (my calculation) spans roughly 42–75%. Per object it is all-or-nothing in places: rope, screw, remote and turtle are 2/2, while air pump and brush are 0/2 for every model. Both real tasks are the same two tasks trained in RoboDojo (on a different robot), so this shows **cross-embodiment sim-to-real of trained tasks**, not open-ended real-world competence. The drawing and chemistry demos are single, prompt-engineered showcases with no success rates.

> [!claude] "Approaching frontier models" mixes up the axes
> The 74.4% LIBERO average hides a split (Table 2): the model *beats* GPT-6 Astra max on Spatial (85.8 vs 82.6) and Object (97.0 vs 82.2), but is far behind on Goal (61.4 vs 80.2) and Long (53.2 vs 77.4). Those are the suites where its episodes hit the 256k context limit. Meanwhile a plain SFT VLA (π0.5) gets 96.9% in-distribution. The honest headline is a **generalisation trade**: worse in-distribution than imitation, much better when the task itself changes. The π0.5 robustness numbers are copied from prior work rather than re-run under the same harness, which is worth keeping in mind for a 0.75% vs 57.4% headline.

> [!claude] RoboLab "beats π0.5" compares different things
> On RoboLab-120 the baselines are DROID checkpoints evaluated by the leaderboard organisers. PEAR, by contrast, reasons ~3k tokens before every move, so this compares very different compute and latency budgets. The tie with Cosmos3-Nano-Policy (37.3 vs 36.8) comes from simple tasks; on complex tasks PEAR has 13.2 vs 25.3 on only 17 tasks. The full RoboDojo result (5.5%, mostly context exhaustion) is the more sobering number for long-horizon work and sits in the appendix.

> [!claude] What is genuinely useful: the recipe and the interface, not the policy
> The transferable contributions are: (1) a **robot-agnostic pose-delta JSON protocol** that let one model move from a Franka to a dual-arm ARX to a real YAM with only prompt changes; (2) evidence that **RL from ~2% base success works with a transfer-driven curriculum**, adding a task only once it gives signal; (3) evidence that this RL does **not erode general capabilities** (paired CIs on nine benchmarks); (4) the systems work (prefix-cache-aware async RL over 256k-token multimodal episodes). As a controller it is slow (seconds per waypoint) and kinematic: it never sees forces and cannot do anything faster than "move to pose, stop, look again".

## Discussion Log

- **2026-12-06**: Initial write-up.
- **2026-12-09**: Why is the robot's initial state the worst LIBERO-Plus perturbation (74.4 → 37.9)? The paper only reports it (App. C, Fig. 10c) and gives no explanation. Claude's hypotheses, all unverified:
  - **Never seen in training.** GRPO groups share "a task and an initial state", and LIBERO starts the arm from a fixed home pose. RL therefore only ever saw one starting pose. Lighting, background and camera shifts are pixel changes that the VLM's pretraining already covers.
  - **Relative actions.** Actions are deltas from the current pose (cm and rad). Routines learned from home (e.g. "down 10 cm, close") aim at the wrong place from another start, unless the model works out absolute target positions.
  - **Orientation and kinematics.** A rotated wrist forces the model to compute roll/pitch/yaw deltas in its head. The state contains only the end-effector pose, not joint angles, so it can't see a joint limit or a configuration where IK fails ("blocked short of a target").
  - **A test to separate these:** prepend one "move to the home pose" step. If success comes back to about 74%, the model relies on habits learned from home. If it doesn't, the cause is perception or kinematics.
- **2026-12-09**: Is PEAR's only algorithmic contribution GRPO post-training? Agreed: no new RL algorithm. Every piece is borrowed: REINFORCE (no clipping, KL or entropy bonus), GRPO's group-normalised advantage, DAPO's group filter, and score centering for asynchronous off-policy lag. The contributions are the interface (a pose-delta JSON protocol), the systems work (async RL over 256k-token multimodal episodes), the curriculum, and the empirical findings: RL from ~2% base success works, general capabilities are kept, and it trades in-distribution accuracy for robustness to new tasks compared with SFT VLAs.

## My Notes

## Related Work to Read

- **RUA harnesses**: ORA (Open Robot-Use Agents); ASPIRE ([[aspire]]); RAX, "Scaling online exploration for robot agents" ([[rax]]); Harness VLA; OpenRUA; PyRUA-Lean; uni-robot-agent
- **Concurrent RL for robot agents**: CaPtain; AgenticRoboRL; ZAP ("Pretraining knows what, simulation teaches how")
- **Frontier RUAs**: Isola, "Robot-use agents"; Astranomy (GPT-6 Astra as a native robot policy); "An unexpected robot policy" (GPT-6 Astra on RoboDojo); RoboICL
- **RL for computer use**: UI-TARS-2; WebRL; DigiRL; Operator system card
- **RL algorithm pieces**: GRPO; DAPO; score centering (Marek & Ryabinin 2026); RL's Razor (why online RL forgets less)
- **Benchmarks**: LIBERO, LIBERO-Plus, LIBERO-Pro, RoboDojo, RoboLab

## TODO

- [ ] Check the code/weights release: is the RURL pipeline usable with a custom MuJoCo/Isaac insertion environment (env API, how reward and ENVIRONMENT prompt are plugged in)?
- [ ] Read ZAP and AgenticRoboRL to see whether SFT + RL inside a harness beats harness-free RL on the same benchmarks
