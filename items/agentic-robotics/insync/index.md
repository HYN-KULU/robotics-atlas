---
type: paper
title: "InSync: Aligning System 1 and System 2 in Agentic Robotics via Reinforcement Learning"
short: InSync
authors: [Junwei Yu, Tsung-Han Wu, Zirui Wang, Fangzhou Zhao, Guanyou Li, Joseph E. Gonzalez, Adam Yala, David M. Chan, XuDong Wang, Trevor Darrell]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.04415
website: https://insync-robotics.github.io
code: https://github.com/InSync-robotics/InSync
categories: [agentic-robotics, reinforcement-learning]
keywords: [robot-use agent, policy orchestration, frozen VLA, world action model, reinforcement learning, GRPO, credit assignment, multi-turn interaction, RoboLab, LIBERO-Pro]
tldr: "RL-trains only the System 2 VLM planner (Qwen3.5-4B / Gemma-4-E4B) on top of a frozen System 1 (symbolic skills, π0.5 or Cosmos3-Nano-Policy). A rule-based, training-only world-state verifier flags commands that contradict the gripper/object state, and the penalty is assigned to the flagged turn inside GRPO. EB-ALFRED 83.7% (GRPO 72.7%), RoboLab-120 vague 30.3% with π0.5 (zero-shot planner 13.9%) and 40.8% with Cosmos3; a π0.5-trained planner lifts Cosmos3 from 20.6% to 35.8% with no retraining."
status: to-read
tier: A
tier_why: "RL on only the System-2 planner with a training-only verifier for credit assignment; transfer across System-1 policies is the new bit"
idea: planner-over-vla
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: tsunghanwu-insync
    note: Announcement thread by co-lead Tsung-Han Wu (first post only)
  - id: agenticroborl
    note: Also post-trains only the planner of a planner-over-policy stack, but with outcome rewards (SFT + RLOO); InSync's point is that outcome-only credit is the weak link
  - id: stage
    note: Training-free alternative to the same failure — a frozen GPT-6 Astra keeps an explicit "stage" and completion check over a frozen VLA instead of learning state tracking
  - id: x-harness
    note: Harness study over frozen VLAs/WAMs (incl. π0.5, LIBERO-PRO); X-Harness changes the code and context, InSync changes the planner's weights
  - id: robolab
    note: Main benchmark (RoboLab-120, vague-instruction variant); InSync trains on 23 tasks and reports all 120
  - id: libero-pro
    note: Out-of-distribution test for the RoboLab-trained planner (task and position perturbations)
  - id: astranomy
    note: Same benchmark with GPT-6 Astra as a zero-shot agent (74.8%), a different interface and instruction setting — not comparable to InSync's 30.3–40.8% vague-instruction numbers
  - id: pear
    note: Other route to an open RL-trained robot VLM — PEAR outputs end-effector poses itself (no System 1), InSync keeps a VLA/WAM underneath
  - id: fast-rua
    note: Also GRPO on an open VLM for robot control, with binary episode rewards; InSync's ablation suggests turn-level credit would matter there too
  - id: galbot-astra-policies
    note: Shows a frontier VLM steering frozen π0.5 helps (Hybrid); InSync gets a similar lift from a 4B model by training it
  - id: harness-vla
    note: Memory-guided agent over a frozen VLA; addresses the same plan–execution drift through memory instead of RL
---

## Summary

Dual-system robot agents put a **System 2** VLM planner on top of a **System 1** policy (skills, a VLA or a WAM). The planner sends language commands; System 1 executes them.

**The problem:** planners lose track of what execution actually did. They ask to pick up an apple while already holding lettuce, or to place an object after a failed grasp (Fig. 2). Episode-level RL (GRPO) can't fix this well: a bad turn inside a successful rollout is rewarded like the good ones.

**The idea:** a **world-state verifier** that only exists at training time. It reads the simulator state (held object, object poses, opened containers) and flags commands that contradict it. InSync turns each flag into a penalty on *that turn's* advantage inside GRPO.

**Results in one line:** EB-ALFRED 83.7% with a 4B open model (GRPO 72.7%, GPT-5.6 78.3%); RoboLab-120 vague 30.3% on π0.5 and 40.8% on Cosmos3; the planner transfers across environments and across System 1 policies without retraining.

![Paper Fig. 1](figs/fig1-overview.webp)
*Paper Fig. 1: the System 2 planner gets turn-level feedback; gains on EB-ALFRED, RoboLab-120 and zero-shot transfer from π0.5 to Cosmos3-Nano-Policy.*

## Method

![Paper Fig. 2](figs/fig2-turn-level-reward.webp)
*Paper Fig. 2: (a) out-of-sync errors; (b) GRPO shares one episode reward across turns, InSync penalises the turns the verifier flags.*

**Setup.** At each turn the planner sees the goal, the current camera frames and the history, and emits a plan of one or more commands. System 1 stays frozen throughout.

**The verifier is rules, not a model.** No LLM judge, no learned critic.

| System 1 | What it tracks | Flags (examples) |
|---|---|---|
| Symbolic skills (EB-ALFRED) | held object, containers the agent opened, a state key | pick up with full hand, put with empty hand, open an opened container, retry a rejected action in an unchanged state |
| π0.5 / Cosmos3 (RoboLab) | gripper contents (grasp flag + contact), object poses, task predicates | place with empty gripper, wrong object in gripper, move an object already at its goal, declare "done" early |

On RoboLab, a hand audit of 152 flagged decisions found 144 true inconsistencies, 8 unclear and 0 wrong (Table C.2).

**Reward.** $R = S - \lambda V$ ($V$ = number of flags), floored at $\varphi$ when the task succeeds so success stays the main objective. EB-ALFRED uses $\lambda=0.5,\ \varphi=0.2$; RoboLab uses $\lambda=0.25,\ \varphi=0.6$ and RoboLab's partial-completion score as $S$ for failures.

**Turn-level credit (the actual contribution).** The rollout's penalty $S-R$ is split across turns in proportion to their flags ($w_t = v_t/V$), then subtracted from that turn's advantage:

$$A_{i,t} = \bar K\Big[\tfrac{S_i-\bar S}{K_i} - (S_i-R_i)\,w_{i,t} + \tfrac{\bar S-\bar R}{K_i}\Big]$$

A successful rollout can therefore still push down its one bad turn while reinforcing the rest. And a group where every rollout succeeds is no longer thrown away by dynamic sampling, because flags make the rewards differ.

{{viz: viz/credit.html height=600 caption="Illustrative · not paper data: toy rollouts run through the paper's Eq. 3–4 (the 'Paper example' preset reproduces Section 2.3's worked numbers)"}}

**Training.**

- EB-ALFRED: LoRA SFT on 19,819 traces from ALFRED expert replays, then 150 (Qwen) / 300 (Gemma) RL steps, 8 start states × 8 rollouts.
- RoboLab: no SFT. RL straight from base Qwen3.5-4B for 50 steps on 23 tasks (±5 cm object jitter), batch 32 × 8. The verifier penalty is switched on partway through.

## Key Results

{{viz: viz/results.html height=720 caption="EB-ALFRED (Table 1/B.3), RoboLab-120 (Table C.4), out-of-distribution transfer (Tables B.4, C.5, C.6; Figs. 6, C.1) and the ablation (Table 3)"}}

**In-domain.**

| Benchmark (System 1) | Base | GRPO | GiGPO | InSync |
|---|---|---|---|---|
| EB-ALFRED, Qwen3.5-4B (skills) | 63.3 | 72.7 | 79.7 | **83.7** |
| EB-ALFRED, Gemma-4-E4B (skills) | 55.7 | 74.3 | 69.7 | **80.7** |
| RoboLab-120 vague (π0.5) | 13.9 | 25.6 | 26.9 | **30.3** |
| RoboLab-120 vague (Cosmos3-Nano-Policy) | 18.6 | 34.2 | – | **40.8** |

For reference on RoboLab: π0.5 alone 17.8, VoLo (Claude Opus 4.6 planner) 29.5, native Cosmos3 reasoner 28.6, Atomic-WAM 31.6.

**Planning inconsistency** drops much more than success rises: EB-ALFRED 7.65% → 2.18% (Qwen) and 14.24% → 2.83% (Gemma) vs GRPO.

**Out of distribution (no retraining).**

| Setting | GRPO | GiGPO | InSync |
|---|---|---|---|
| EB-Habitat, Qwen (trained on ALFRED) | 43.3 | 41.7 | **56.3** |
| EB-Habitat, Gemma | 39.3 | 39.7 | **53.7** |
| RoboLab, 97 held-out tasks | 23.0 | 22.0 | **27.1** |
| LIBERO-PRO, task + position | 25.5 | 26.8 | **27.9** |
| π0.5-trained planner on Cosmos3 | 30.8 | 30.6 | **35.8** |

![Paper Fig. 4](figs/fig4-robolab-qualitative.webp)
*Paper Fig. 4: the GRPO planner keeps telling π0.5 to drop a bottle while the gripper is empty; InSync's commands follow the real gripper state.*

## What matters: Ablations

| EB-ALFRED, Qwen3.5-4B | SR ↑ | Inconsistency ↓ |
|---|---|---|
| SFT + GRPO | 72.7 | 7.65 |
| + inconsistency penalty in the episode reward | 75.7 | 7.85 |
| + turn-level credit (InSync) | **83.7** | **2.18** |

- **The penalty alone does almost nothing.** Inconsistency doesn't even go down. Attribution to the guilty turn is what works.
- **Efficiency.** InSync passes GRPO's best success after 30 of 150 steps (3.3× fewer) and uses 11% fewer FLOPs per 150 steps because its rollouts are shorter. Overall 3.9× / 4.5× fewer FLOPs to match GRPO's best success / inconsistency.
- **Rollout filtering is not a substitute.** RAGEN (73.0) and RAGEN-2 (66.3) don't beat GRPO with dynamic sampling. The SFT model already solves ~80% of training rollouts, so most groups have zero variance.
- **Per-subset gains are uneven** (Table B.3). Largest on Long Horizon (Qwen 48 → 82, Gemma 26 → 86). Qwen InSync trails GRPO by 2 points on Complex Instruction and GiGPO by 4 on Long Horizon.
- **GiGPO overfits.** On the 23 RoboLab training tasks GiGPO is best (47.8 vs 43.5), but on the 97 held-out tasks it falls below GRPO (22.0 vs 23.0) while InSync leads (27.1).

## Limitations (per the authors)

- **Verifier coverage.** Only predefined error types are penalised. Wrong-object choices for vague goals get only the task reward and aren't counted in the inconsistency metric.
- **Privileged simulator state** is needed at training time. Real-world verification from sensors is untested.
- **Language ambiguity between the systems.** Different System 1 policies may interpret the same command differently. Co-training or code-as-policy interfaces are suggested as future work.
- **No safety mechanism.** Reducing inconsistency is not a safety guarantee.

## Claude's Take

> [!claude] The contribution is credit assignment, and the ablation proves it
> Table 3 is the cleanest evidence in the paper. The same verifier signal added to the episode reward is worth +3 points and zero inconsistency reduction; attributing it to the flagged turn is worth +8 more and a 3.6× drop. That makes InSync less "a verifier" than "a way to make multi-turn GRPO stop rewarding bad turns in good episodes". It should apply to [[fast-rua]], [[pear]] or [[agenticroborl]]-style training unchanged, whenever a cheap state checker exists.

> [!claude] The metric and the reward are the same rules
> "Planning inconsistency" is computed by the same verifier InSync is trained against, so a 3–5× drop there is partly by construction. The independent evidence is task success: +11 points on EB-ALFRED, +4.7 on RoboLab with π0.5, +6.6 with Cosmos3. Those are real but much smaller than the inconsistency headlines. The 152-flag audit shows the verifier is precise; it says nothing about recall.

> [!claude] Read the RoboLab numbers as "vague instructions, all 120 tasks"
> 30.3% includes the 23 training tasks; held-out-only is 27.1% (π0.5 alone 14.8%). Vague instructions are RoboLab's hardest language variant, which is exactly where a planner has the most to add. The "top-3 on RoboLab" claim (project page) is for this variant with Cosmos3. It isn't comparable to [[astranomy]]'s 74.8% for GPT-6 Astra, which uses a different interface and instruction setting.

> [!claude] Cross-policy transfer is the most interesting result
> A planner trained only with π0.5 lifts Cosmos3 from 20.6% to 35.8% — beating GRPO trained *on* Cosmos3 (34.2%), and the reverse direction also holds (27.5% vs 25.6%). The authors' explanation is plausible: state-consistency rules don't depend on the policy, while outcome-only RL can learn π0.5-specific phrasings. Caveat: the π0.5-vs-GRPO paired test on Cosmos3 is only p = 0.076 (vs GiGPO p = 0.048).

> [!question] π0.5's vague-instruction baseline differs from RoboLab's own number
> InSync reports π0.5 alone at 17.8% on RoboLab-120 vague (Table 2/C.4), while the [[robolab]] paper reports 15.3% (leaderboard 15.2%) for the same variant. Could be different seeds/episode counts (InSync uses 3 per task) or the joint-position DROID checkpoint; the paper doesn't say.

> [!question] LIBERO-PRO gains are within noise
> Under task perturbation no planner beats π0.5 executing the instruction directly (24.8%; InSync 24.3%), and overall SR spans 25.1–27.9 across all planners. The transfer story there rests on inconsistency (18.6% → 5.9%), not success.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- VoLo (arXiv 2606.07723): the System 1 + System 2 orchestrator InSync's RoboLab protocol follows (Claude Opus 4.6 planner, 29.5%).
- Atomic-WAM (arXiv 2610.20157): execution-grounded reasoning for WAMs, 31.6% on RoboLab vague.
- GiGPO (Feng et al., 2025): state-grouped step-level advantages, the strongest agentic-RL baseline here.
- Cosmos 3 (arXiv 2606.02800): the WAM used as System 1.

## TODO

- [ ] Check whether InSync's verifier rules could be applied to a real robot from gripper sensors (the authors' stated open problem)
- [ ] Compare InSync's RoboLab vague numbers with the RoboLab leaderboard's vague-instruction track
