---
type: paper
title: "An Unexpected Robot Policy: Early Evaluations of GPT-6 Astra on RoboDojo and Beyond"
short: An unexpected robot policy
authors: [Wenbo Zhang, Kaixuan Wang, Yutao Ouyang, Xiaoyu Huang, Liyang Li, Kailun Su, Weiyang Jin, Wenhao Chai, Haotian Liang, Zhiyang Dou, Yue Chen, Tianxing Chen]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2609.24170
website: https://robodojo-benchmark.com/report/gpt-6-astra-eval
code: https://github.com/RoboProbe/RoboProbe
categories: [agentic-robotics]
keywords: [frontier VLM, robot-use agent, RoboDojo, end-effector control, in-context learning, robustness, benchmark, bimanual manipulation, physical commonsense, robot safety]
tldr: Runs GPT-6 Astra zero-shot as the whole policy on all 42 RoboDojo-Sim tasks (one end-effector target tool, non-learned IK, medium effort, 2,100 episodes) and ranks it against the 40 public policies. Astra is first at 22.48% average success (DM0.5 19.34%), while GPT-5.5 (0.88%) and DeepSeek-Flash (1.92%) with the same interface are near zero. The lead comes from Open (31.0%) and Generalization tasks; Astra is at 4.0% on Precision, one-shot demonstrations lower its success, and real-robot trials were stopped after unsafe actions damaged hardware.
status: to-read
added: 2026-12-09
reviewed:
cover: figs/fig3-capabilities-limits.webp
related:
  - id: vpp2
    note: VPP2's RoboDojo table lists "GPT-6-Astra 22.48%", which is this paper's entry; VPP2 (32.26%) is post-trained on RoboDojo, Astra is zero-shot
  - id: pear
    note: Same benchmark and SR metric. PEAR's full-RoboDojo comparison (PEAR 5.50 vs DeepSeek-Flash 1.92 vs GPT-5.5 0.88) uses this paper's LLM numbers; PEAR ran 10 episodes per setting vs 50 here
  - id: fast-rua
    note: Fast-RUA's SFT traces include GPT-6 Astra driving RoboDojo, and it reports General Pickup 90% (45/50); Astra here gets 84% (42/50) on general_pickup with a different interface
  - id: galbot-astra-policies
    note: Galbot cites this paper; its RoboDojo study is a 10-task subset with xhigh effort and a different harness, so the numbers differ per task
  - id: astranomy
    note: Astranomy cites this as prior evidence of Astra's zero-shot action generation; same conclusion on a different benchmark (RoboLab)
  - id: agentic-robotics-behind-schedule
    note: The benchmark-scale evidence behind the essay's premise that frontier VLMs can now output end-effector poses; also its caveats (precision, real-time, safety)
---

## Summary

The authors (RoboProbe and the RoboDojo benchmark team) ask whether a frontier LLM can be the **whole policy**, a setting they call **LLM as policy**: no learned policy in the control path, no fine-tuning, and only non-learned post-processing (IK, path planning) between the model and the robot. The model gets three RGB views, a 14-D grasp-point state, its full text history (images only for the last two turns) and one motion tool, `move_eef`. It has no pick/place primitives, no depth and no object poses.

On **all 42 RoboDojo-Sim tasks** with the official 50-episode protocol (2,100 trials), GPT-6 Astra at medium effort scores **22.48% average SR / 28.97 Score**, above all 40 public policies on the 2026-09-10 leaderboard (DM0.5: 19.34% / 24.90). With the identical interface, GPT-5.5 gets 0.88% and DeepSeek-Flash 1.92% (10 episodes per task). The authors conclude the capability is model-specific, not an artifact of the interface.

The aggregate hides a **polarized profile**: Astra dominates Open (31.0% vs ≤4.25% for public entries in the top ten) and Generalization tasks, but is at 4.0% on Precision and 8.25% on Long-Horizon. One-shot demonstrations *lower* success. Under perturbations, some episodes show in-context correction. The official real-robot protocol was abandoned after Astra "repeatedly issued physically unreasonable or unsafe actions, including incidents that damaged hardware".

## Method

![Interface](figs/fig2-interface.webp)
*Paper Fig. 2: model-visible input, the `move_eef` / `give_up` tools, non-learned action conversion, and the feedback loop*

- **Prompt**: a system message (robot description, interaction rules, task-independent geometry and operating advice, including "use an idle wrist camera to inspect"), a Goal message with the official instruction **plus a task recipe and process-score ladder from the RoboDojo wiki**, and two tools.
- **Actions**: `move_eef` names any subset of 14 world-frame grasp-point dimensions (both arms' xyz, pitch/roll/yaw, gripper). Unnamed dimensions hold. Software validates the target, plans a joint path, executes it at 25 Hz, and returns the planned duration. The next observation reports the arrival error. Infeasible targets return an error and no motion. `give_up` ends the episode, and only the environment decides success.
- **Budget**: 100 model calls per episode plus the environment's step limit. One seed per model.
- **Comparison caveat (stated by the authors)**: the public policies were not re-run with the wiki recipe text, so the board shares the evaluator and metric but not the input information.

## Key Results

{{viz: viz/results.html height=780 caption="RoboDojo leaderboard with library entries, capability axes, all 42 tasks, and the in-context probes (redrawn by Claude from the paper; hoverable, with table views)"}}

| Setting | GPT-6 Astra | Reference |
|---|---|---|
| RoboDojo-Sim Average SR / Score (42 tasks, 50 eps) | **22.48% / 28.97** (micro 472/2100) | DM0.5 19.34 / 24.90 · G0.5 14.88 · π0.5 6.91 |
| Same interface, other LLMs | — | GPT-5.5 0.88% · DeepSeek-Flash† 1.92% |
| Axis SR: Gen / Prec / Long / Memory / Open | 30.50 / **4.00** / 8.25 / 38.67 / **31.00** | DM0.5 10.95 / 16.75 / 19.50 / 47.44 / 2.08 |
| One-shot demo, 340 matched pairs | zero-shot 22.9% → image demo 17.9% → text demo 12.9% | — |
| Perturbations on 8 solved general_pickup layouts | 8/8 flip, 6/8 mirror, 6/8 no head cam, 4/8 negated axes, 3/8 jitter, 3/8 right-wrist only | — |
| RoboDojo-Real (diagnostic, 33 retained trials) | Score 6.97, SR 3.03% (1 success) | official 18-task OpenWAM-α 24.40% (not comparable) |
| RoboPianist (Astra writes a controller via Codex) | Twinkle two hands F1 0.902; Chopin excerpt 0.599 | RL reference replay 0.886 |

*Paper Tables 1, 3–6, 11, 13; † 10 episodes per task.*

- **Complementary tasks (Table 2).** Astra ≥ 20% where every public policy is < 5%: push_T 60%, arrange_largest_number 60%, align_blocks 50%, solve_equation 40%, stack_blocks_by_language 40%, imitate_sorting_sequence 36%. The reverse: make_kong 0% (G0.5 90%), build_tower 2% (78.7%), insert_tubes 0% (59.3%), play_tic_tac_toe 0% (58.7%). By Score, Astra beats the best of the four strongest public policies on 19 of 42 tasks (my count from Table 6).
- **Qualitative capabilities** (shown to occur, not how often): semantic tile matching in make_kong, moving the idle wrist camera to see an occluded rack (prompted by the system message), holding a different object in each hand.
- **Failures**: missing a moving target on a conveyor, failed two-hand transfers, knocking over a tower while reaching for the next block. The authors call these limits of "physical commonsense" but note they can't separate them from perception (RGB only) or interface limits.
- **Demonstrations hurt.** The image demo turns 31 failures into successes and 48 successes into failures. All losses are on the 19 tasks Astra already solves sometimes; on the 15 tasks with zero matched successes, demos yield 2/150 (image) and 0/150 (text).
- **Perturbation traces.** Under left–right image mirroring the model writes "The camera views show that the right arm is the one beside the scissors"; under negated axes, "the forward/back estimate was reversed". With only the right wrist camera and a 170-call budget, it uses one arm as a camera and the other to grasp.

![Capabilities and limits](figs/fig3-capabilities-limits.webp)
*Paper Fig. 3: three capabilities (a–c) and three limits (d–f), one episode each*

### Cross-check with the library

- **[[vpp2]]**: its RoboDojo table's "GPT-6-Astra 28.97 / 22.48%" and its per-axis Open 31.00 match this paper exactly, so VPP2 is quoting this entry. VPP2's 32.26% comes after post-training on RoboDojo's training data. Same evaluator and metric, but a zero-shot model vs a benchmark-finetuned one.
- **[[pear]]**: PEAR's full-RoboDojo baselines (DeepSeek-Flash 1.92, GPT-5.5 0.88) are this paper's numbers. PEAR itself gets 5.50% with 10 episodes per task setting (like DeepSeek-Flash here), against Astra's 22.48% with 50. Same metric and tasks, different interface and sample size. PEAR's analysis of its own failures (68.5% of episodes end by context exhaustion) has no counterpart here, where only the last two images are kept.
- **[[fast-rua]]**: Fast-RUA's SFT traces come from GPT-6 Astra driving *Fast-RUA's* Python harness, including 594 RoboDojo trajectories. Its 90% (45/50) on General Pickup can be set beside Astra's 84% (42/50 here), but the interfaces and layout sets differ.
- **[[galbot-astra-policies]]**: Galbot's 10-task RoboDojo subset (xhigh, its own harness) gives Astra Direct a Score of 37.81. This paper's Scores on the same ten tasks average 42.2 (my unweighted mean of Table 6; Galbot reweights by scene mixture). Per task the two harnesses disagree sharply: imitate sorting sequence 0 vs 58.9, pack objects 50 vs 11.6, classify objects 100 vs 69.

## Limitations (per the authors)

- One model analysed in depth, one seed, no repeated trials; three LLMs can't establish a general threshold. DeepSeek-Flash has only 10 episodes per task.
- The interface is a measurement boundary: one EEF tool, quasi-static moves, RGB only, last two images kept. Failures may come from the action representation, missing depth or the context policy (the Memory axis measures model + context policy).
- The LLMs get wiki-derived task text that the public policies didn't; leaderboard rows were not re-run. Benchmark contamination is "unquantified rather than ruled out".
- Call budget and latency are conditions, not neutral settings; their contribution to failures isn't isolated.
- ICL probe: one demonstration format, one insertion point. It shows only that one demo didn't help. The perturbation probe uses layouts already solved, n = 8, no history ablation, and the negated-axes condition leaks transformed bounds.
- All conclusions come from one simulator; the real-robot campaign was stopped for safety, so neither the ranking nor the capability split is shown to transfer.

## Claude's Take

> [!claude] "Ranks first" is real, but the comparison is not apples to apples
> The board shares tasks and the success evaluator, but the LLMs receive a task recipe and the **process-score ladder** from the RoboDojo wiki. Policies like DM0.5 see only the instruction (though they are trained on the benchmark's data). Astra's lead is also narrow in aggregate (22.48 vs 19.34) and comes almost entirely from Open (31.0 vs 2.08 for DM0.5) and Generalization. On Precision and Long-Horizon it ranks well below the top VLAs. The honest one-line summary is "a zero-shot LLM is competitive with the best finetuned VLAs on RoboDojo, and better on language-defined tasks". "Beats every policy" overstates it. Note too that the authors are the benchmark's own team, which helps protocol fidelity but means the wiki recipe was written by the same people.

> [!claude] The 25× gap between LLMs is the most informative number
> Same interface, same post-processing, same prompt: Astra 22.48%, DeepSeek-Flash 1.92%, GPT-5.5 0.88%. This is the cleanest evidence in the library that the jump is a property of the model, not of clever harnesses. It fits [[agentic-robotics-behind-schedule]]'s "targeted push" hypothesis, and contrasts with [[astranomy]]'s Direct result where Claude Opus 5.5 got 25.3% vs Astra 72.7% under an Astra-tuned prompt. Neither paper tests whether a prompt tuned for the weaker model would narrow the gap.

> [!claude] Demonstrations hurting is a real finding, but read it narrowly
> A demonstration from a *different layout* costs 5 (image) to 10 (text) points, and the losses all fall on tasks Astra already solves. The likeliest reading, which the authors offer as a hypothesis, is that the model copies layout-specific coordinates from the demo. [[astranomy]] found the same direction on RoboLab with video demos (87.9 vs 90.0%). Together: for this model, demonstrations don't help on tasks it already understands, so in-context imitation is not where the gains are. Interaction feedback within the episode might be, but the perturbation evidence is 8 trials per cell on pre-selected layouts.

> [!claude] The real-robot section is the most important caveat in the paper
> "Testing was halted after the model repeatedly issued physically unreasonable or unsafe actions, including incidents that damaged hardware." The retained 33 trials score 3.03% SR. Combined with medium-effort latency (not reported here; [[astranomy]] measured 18.56 s per call) and paused-physics simulation, this is strong evidence that RoboDojo-Sim success does not yet translate into deployable control. It is also the strongest argument for the designs that keep a fast learned policy in the loop ([[galbot-astra-policies]]' Hybrid, [[cleo]]'s distillation) or wrap the model in tools and safety checks ([[fast-rua]]).

> [!question] Is PEAR's 5.50% fully comparable to Astra's 22.48%?
> Both are RoboDojo-Sim dimension-averaged SR over the same 42 tasks, and PEAR quotes this paper's GPT-5.5 and DeepSeek-Flash numbers. But PEAR ran 10 episodes per setting, and it's not stated whether PEAR's prompt included the wiki task recipe that the LLM controllers here receive.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Frontier models as policies**: [[astranomy]]; [[galbot-astra-policies]]; Berman et al., "Claude Plays Robotics" (Anthropic, July 2026); Robocurve, "GPT-6 Astra on Robotic Manipulation"; Jia et al., "Agent as Policy for Robotic Manipulation"; Kwon et al., "Language Models as Zero-Shot Trajectory Generators"
- **In-context robot learning**: ICRT; RoboPrompt; RoboTTT; Skild S1; GEN-1.5
- **Benchmarks**: RoboDojo; XPolicyLab

## TODO

- [ ] Check the RoboProbe repo for the full system prompt and the wiki recipes, to see how much task structure the "process-score ladder" gives away
- [ ] Look at PEAR's RoboDojo prompt to settle the comparability question above
