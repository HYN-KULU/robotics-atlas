---
type: paper
title: "Recova: Agent-Guided Failure Recovery for Autonomous Robotic Manipulation"
short: Recova
authors: [Isabella Liu, An-Chieh Cheng, Johan Bjorck, Zhiding Yu, Hongxu Yin, Jan Kautz, Linxi Fan, Yuke Zhu, Sifei Liu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2610.01178
website: https://www.liuisabella.com/Recova
code: 
categories: [agentic-robotics, simulation-real2sim]
keywords: [recovery behavior, DAgger, coding agent, digital twin, real-to-sim, code as policies, human-in-the-loop, VLA, pi0.5, LIBERO-Pro]
tldr: "A coding agent rebuilds each workstation as a MuJoCo digital twin, explores the task there, and turns failures into named recovery skills: code-as-policy programs plus rollouts for a separate language-conditioned recovery policy. On real bimanual YAM stations a Gemini 3.8 Flash monitor detects failures, calls a learned or programmatic recovery, verifies the scene and only then asks a human; the data feeds DAgger for separate π0.5 task and recovery policies. Real success 23.8% → 77.5% (DAgger) → 87.5% (+ recovery skills); simulation 78.8% on LIBERO-Pro and 64.9% on MolmoSpaces vs published baselines at 71.7% and 38.0%."
status: to-read
tier: B
tier_why: "Agent turns failures into recovery skills; on real robots DAgger is the main story"
idea: agent-as-engineer
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: code-as-dagger
    note: "Same goal (teach a policy to recover) from the other side: a coding agent writes one perturbation-and-recovery program per task and generates sim data offline. Recova keeps a separate recovery policy and closes the loop on real robots with a monitor and human takeovers. Code as DAgger cites Recova"
  - id: dex-dagger
    note: "Human-gated DAgger with an active glove for a dexterous hand; Recova automates the gating (VLM monitor) and tries agent-made recoveries before calling the human"
  - id: live-imitation
    note: "Also human-in-the-loop learning on real robots, but trains one policy online from interventions in minutes; Recova runs discrete DAgger rounds and splits task vs recovery data"
  - id: stage
    note: "Inference-time harness whose planner also decides continue / advance / recover around a frozen VLA; Recova instead trains the recovery behavior into a policy"
  - id: aspire
    note: "Strongest LIBERO-Pro baseline in Table 2 (71.7%). Same NVIDIA GEAR circle; ASPIRE's own paper reports much higher numbers with stronger coding models"
  - id: cap-x
    note: "CaP-Agent0 baseline on both simulation benchmarks"
  - id: libero-pro
    note: "Benchmark: Object / Goal / Spatial suites under position swaps and task perturbations"
  - id: enpire
    note: "Cited; agents also run the real-robot improvement loop (resets, rollouts, verification), but for RL on one task rather than recovery skills"
  - id: cleo
    note: "Coding agent builds a real-to-sim twin, writes teachers and runs sim + real DAgger into a π0.5 student. Very close recipe; Recova's twist is a separate recovery policy and a monitor that routes data"
  - id: real2worlds2real
    note: "Agent-built digital twins and cousins from RGB, then the agent picks how to make a policy; Recova uses the twin mainly to discover failures and recoveries"
  - id: agentic-real2sim2real
    note: "Coding agent turns real demos into MuJoCo scenes for sim-to-real data; same twin-building step Recova starts from"
  - id: insync
    note: "Also about a planner losing track of what the low-level policy did; InSync fixes it with RL on the planner, Recova with an explicit monitor + verify loop"
  - id: x-harness
    note: "Finds that failure-triggered rescue adds most on strong base policies, which is the deployment pattern Recova trains for"
---

## Summary

VLA policies are trained almost only on successes. After a small slip (a ring caught on the peg tip, a pencil jammed at the tray) the scene is in a state the policy never saw, and simply retrying usually doesn't fix it.

Recova treats **recovery as its own skill**, separate from the task:

- A **coding agent** builds a digital twin of each real workstation and explores failures there.
- Each failure gets a **named recovery instruction** ("push the stuck ring down") and is turned into two things: a code-as-policy program, and rollouts for a language-conditioned **recovery policy**.
- On the real robot, a **VLM monitor** watches the task policy, calls a recovery, checks the scene is workable again, and asks a human only when that fails.
- Every outcome is routed to the policy it teaches: task successes and task demos to the task policy, recovery demos and verified recoveries to the recovery policy (DAgger rounds).

{{video: https://www.liuisabella.com/Recova/assets/media/teaser/recova-agent-teaser-web.mp4?v=7ac5f1a27d caption="Project-page teaser: four stations, task and recovery policies, human takeovers"}}

## Method

![Paper Fig. 2: (A) twin building and skill discovery in simulation; (B) the real-robot monitor → detect → decide → verify loop](figs/fig2-pipeline.webp)

**Two policies, two instructions.**

| | Conditioned on | Trained on |
|---|---|---|
| Task policy $\pi_\theta$ | task instruction $g$ | sim successes, real successes $\mathcal{S}_k$, human task demos $\mathcal{E}_k$ |
| Recovery policy $\rho_\phi$ | recovery instruction $z$ | sim recovery rollouts, human recovery demos $\mathcal{R}_k$, verified autonomous recoveries $\mathcal{A}_k$ |
| Recovery programs | — | written and tested by the agent in the twin (skill library) |

Conditioning recovery on $z$ rather than $g$ is what makes a skill reusable: the same "re-grasp a missed ring" label is shared wherever that failure recurs. The monitor is told to reuse a known $z$ verbatim, so demos of one behavior share one label.

**Digital twin (Sec. 3.2).** The agent fits object poses and contact parameters in MuJoCo so that replaying a recorded real trajectory matches the real camera views. It then attempts the task, diagnoses failures, and writes recovery programs. It developed 6–7 recovery skills per real task, 25 in total (Appendix D shows 24).

**Real-robot loop (Sec. 3.3, Alg. 1).** Gemini 3.8 Flash answers four JSON queries on a four-camera composite:

| Query | When | Decides |
|---|---|---|
| Requirement | once per task | a checkable completion condition $C_g$ |
| Completion | every 20 s (robot held) | is $C_g$ satisfied? |
| Intervention | every 10 s (async) | intervene? scene intact? which $z$? |
| Restoration | after a recovery | is the scene workable again (not necessarily identical)? |

If the scene is intact but stuck, a human gives a task demo. Otherwise a registered recovery policy gets **one bounded attempt (50 s)**; if it fails, the human demonstrates the recovery under label $z$. After two consecutive interventions the next attempt is a full human demo. Median query latency is 4.5–5.5 s.

**Training.** Both real policies are π0.5 fine-tunes with the same recipe (14-D joint targets, 50-step chunks at 30 Hz, 2–5k steps per stage on 8 L40s). In simulation, the task policy is MolmoAct2 and recovery is programs only.

## Key Results

{{viz: viz/results.html height=520 caption="Simulation benchmarks (Tables 1–2, switch benchmark and column), real-robot success (Table 3) and DAgger rounds on one task (Fig. 4)"}}

| Setting | Recova | Strongest baseline |
|---|---|---|
| LIBERO-Pro, mean of 6 settings | **78.8** | 71.7 (ASPIRE, published) |
| MolmoSpaces, mean of 4 categories | **64.9** | 38.0 (RATs, published) |
| Real robot, 4 tasks × 20 trials | **87.5** | 23.8 base π0.5 → 77.5 after DAgger |

- **Where the sim gains come from.** On LIBERO-Pro the largest margins over ASPIRE are the *task-perturbation* settings of Goal (+22.0) and Spatial (+23.0); ASPIRE stays ahead on Object (98 / 95 vs 91.2 / 87.2).
- **Real-robot recovery adds 5–15 points** on top of DAgger: +15 on pencil box and ring stacking (one misplaced object blocks everything), +5 on each mahjong task (one extra success in 20).
- **Human help falls over rounds** on drawing a mahjong tile: takeovers in 7/8 → 2/7 → 2/8 → 0/7 episodes, while task-policy completions go 12.5% → 85.7%.
- **One operator, four stations.** In a later 14-minute session the task policy completed 22 of 31 episodes and human control was 11% of summed station time.

![Paper Fig. 4: four parallel stations, one session's timeline (task policy / recovery policy / human / reset), and the round-by-round rates](figs/fig4-parallel-dagger.webp)

![Paper Fig. 5: real tasks and their recovery skills; blue = developed in the twin, green = executed on the robot by the learned recovery policy](figs/fig5-recovery-skills.webp)

## Limitations (per the authors)

- Registering a newly learned skill in the recovery policy's registry is still manual; automating it is future work.
- Recovery skills are developed per task; sharing them across tasks is left open.
- The twin cannot anticipate every real contact and sensing condition, which is why the real-robot loop exists.

## Claude's Take

> [!claude] The simulation table compares a VLA plus a code fallback against numbers copied from other papers
> In simulation, Recova = MolmoAct2 + agent-written recovery programs that take over when the policy stalls or its budget runs out, and a trial counts if the program finishes the task. Every baseline row is a published number; only Recova was run by the authors. There is no "MolmoAct2 with the same extra time but no recovery" row, and no "programs only" row, so the 33.5 → 78.8 jump on LIBERO-Pro can't be split between "recovery" and "a code-as-policy agent doing the perturbed task itself". On task perturbations (the instruction now names another object) a recovery program that re-grasps the right object is close to just being the policy.

> [!claude] The ASPIRE baseline is the weak version
> The 71.7% for ASPIRE matches ASPIRE's Opus 4.6 configuration. [[aspire]] itself reports 98.9% on the 60 LIBERO-Pro Object/Goal/Spatial tasks with Opus 5.5 (its protocol may not be identical). Recova does not say which model is its coding agent, so it's not clear the comparison is even like-for-like on model strength. "Exceeds the strongest baseline by 7.1 points" should be read as "beats one published configuration".

> [!claude] On real robots, DAgger is the main story; recovery is a solid but smaller add-on
> 23.8 → 77.5 comes from DAgger rounds on the task policy; recovery skills then add 10 points on average (8 extra successes out of 80). The DAgger data itself is collected with Recova's monitor and routing, so the harness deserves credit for making DAgger cheap (one operator, four stations). But there is no ablation of the digital twin: we can't tell how much the 25 sim-discovered skills contribute versus recoveries learned from human recovery demos on the real robot.

> [!claude] The intervention curve is one task, ~30 episodes, and not a held-out evaluation
> 87.5% → 0% is takeovers in 7 of 8 vs 0 of 7 collection episodes on drawing a mahjong tile, measured during collection. It also mixes two effects: the task policy getting better (fewer failures) and recovery getting better (failures fixed without a human). It's encouraging, not a measurement of autonomy.

> [!claude] The durable part is the data routing
> The cleanest idea here is the bookkeeping: separate instructions for task and recovery, a monitor that reuses recovery labels verbatim, a restoration check that accepts "equivalently workable" scenes, and a rule that two consecutive failures trigger a full demo. That's a reusable recipe for any DAgger setup with a VLM in the loop, independent of the twin. Compare [[code-as-dagger]], which skips the real loop and generates recovery data offline from one agent-written program per task.

> [!question] Which coding agent built the twins and wrote the recovery programs?
> The paper says "a coding agent" and cites the Claude Opus 5.5 and GPT-6 Astra system cards in the introduction, but never names the model used. Only the monitor (Gemini 3.8 Flash) is specified.

> [!question] How much sim data does the real recovery policy start from?
> Sec. 3.2 says twin rollouts initialize both policies, but the real-robot results don't report dataset sizes per source, and the base task policy is only 23.8% before DAgger, so it's unclear how much the twin data helped the real policies at all.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- [[code-as-dagger]]: agent-written perturbation programs as an offline DAgger substitute; cites Recova.
- [[aspire]]: the LIBERO-Pro baseline; check which configuration Recova quotes.
- RATs / "Playful Agentic Robot Learning" (Zhang et al., CoRL 2026): MolmoSpaces and LIBERO-Pro baseline, not in the library.
- MolmoSpaces (Kim et al., arXiv 2602.11337): the second simulation benchmark.
- FailSafe (Lin et al., IROS 2026) and RACER (Dai et al., ICRA 2025): VLM-generated corrective data / shared actor for task + recovery.
- Robot Learning on the Job (Liu et al., RSS 2023): human-in-the-loop deployment learning that Recova builds on.

## TODO

- [ ] Check ASPIRE's LIBERO-Pro protocol (Pos/Task perturbations) against Recova's Table 2 to see whether the 98.9% (Opus 5.5) number is directly comparable.
- [ ] Watch the project page's four-station data-collection video to see how often the recovery policy (red) actually succeeds vs hands off to the human.
