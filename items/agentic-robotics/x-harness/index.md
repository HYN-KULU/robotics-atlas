---
type: paper
title: "Toward Agentic Robotics: A Large-Scale Study of Harness Design for Robot-Use Agents"
short: X-Harness
authors: [Yuxiang Lai, Jike Zhong, Yu-Jhe Li, Lan Wang, Chengzhi Liu, Youbao Tang, Ming Li, Xi Xiao, Wei-Lun Chao, Konstantinos Psounis, Xiaofeng Yang, Liang Zhao, Zheda Mai, Ruixi Fan]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.34778
website: https://google-research.github.io/x-as-policies/
code: https://github.com/google-research/x-as-policies
categories: [agentic-robotics, code-as-representation]
keywords: [robot-use agent, harness, frozen VLA, code as policies, policy orchestration, self-improvement, frontier VLM, RoboDojo, LIBERO-Pro, RoboCasa365]
tldr: "A Google-led ablation study of the 'policy harness' that lets a VLM drive frozen VLAs/WAMs, perception tools and motion primitives: 470K+ rollouts, 8 sim benchmarks (267 tasks), 6 VLMs, 15 checkpoints, 7 controlled studies. The composed recipe, X-Harness (closed-loop Python written and evolved before test, zero VLM calls at run time, VLM rescue only on failure), lifts frozen base policies by up to +42.8 points (VLABench π0.5 25.5 → 68.3) and is flat where the VLA is already strong (LIBERO 97.2 → 96.1)."
status: to-read
tier: S
tier_why: "The one controlled, large-scale study of harness choices (470K rollouts, 6 VLMs); read it instead of the ten single-harness papers"
idea: harness-design
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: stage
    note: A single harness design (persistent stage + frozen VLA/CaP swap) of the kind this paper ablates; X-Harness instead compiles the plan into code and keeps the VLM out of the loop
  - id: harness-vla
    note: Cited prior work steering frozen VLAs with a memory-guided agent; one fixed design where X-Harness compares many
  - id: hexashell
    note: Cited prior harness (one Python cell per turn); its multi-turn tool-agent style is the "Tool agent / Multi-turn code" arm here
  - id: openrua
    note: Cited prior harness (coding agent on ROS 2); X-Harness is the large-scale comparison across such designs
  - id: cap-x
    note: Cited code-as-policies benchmark; X-Harness adds frozen VLAs as a tool and a pre-test evolution loop
  - id: robota-rsi
    note: Also evolves a shared tool library around frozen controllers; X-Harness finds 4 rounds of tool-bank evolution match 8 rounds of full-code evolution
  - id: aspire
    note: Cited skill-library self-improvement; related to X-Harness's cross-task skill cards and tool-bank evolution
  - id: unexpected-robot-policy
    note: Cited GPT-6 Astra on RoboDojo; there the VLM acts directly, which X-Harness's Study 1 finds fails for 3D poses
  - id: galbot-astra-policies
    note: Same question (VLM alone vs VLM steering π0.5) from a single-VLM, fixed-harness angle
  - id: robotuse
    note: Another harness design with in-loop subagents and a learned playbook; contrast with X-Harness's "no VLM at test time" default
  - id: democratizing-rua
    note: Unified harness with open models; X-Harness's local Qwen3.6 edge study covers the same zero-API setting
  - id: fewer-tokens
    note: Also finds Python cells beat per-step tool calls on success and tokens, the same direction as Study 3
  - id: roboagentlab
    note: Survey of agentic robotics; X-Harness is an "Actor" harness study in its taxonomy
  - id: robodojo
    note: One of the eight benchmarks (Pure-RGB; π0.5, DM0.5, WALL-OSS-1.0-lite, Awomo-0.5I)
  - id: libero-pro
    note: One of the eight benchmarks; where the harness gains most (π0.5 23.6 → 97.5 on position shift with Opus)
  - id: robocasa365
    note: One of the eight benchmarks (π0.5, RLDX-1, XR-1, Awomo-0.5I); the hardest one here
  - id: robotwin-2
    note: One of the eight benchmarks (π0.5); +12.0 with Opus
  - id: code-as-policies
    note: The programmatic-control lineage X-Harness builds on
---

## Summary

**Problem.** VLMs can plan, remember and read scenes, but predict 3D gripper poses badly. VLAs and world-action models (WAMs) move smoothly on trained tasks but break under shifts, memory or multi-step reasoning.

Agentic robots glue the two together with a **policy harness**: what context the VLM sees, which tools its code calls, when the VLM is called. Prior systems each commit to one harness; this paper asks which choices actually matter.

**What they did.** One protocol, at scale:

| | |
|---|---|
| Rollouts | 470K+ (489,380 logged) over 4,025 settings |
| Benchmarks | 8 simulated (267 tasks): RoboMME, LIBERO / LIBERO-PRO, ManiSkill3, RoboTwin 2.0, RoboCasa365, RoboDojo, SimplerEnv, VLABench |
| VLMs | Gemini 4 Argon, Gemini 3.8 Flash, Gemini 3.5 Flash-Lite, Claude Opus 5.5, Claude Sonnet 5.5, GPT-6 Astra (+ local Qwen3.6) |
| Base policies | 15 frozen checkpoints: six π0.5 fine-tunes, π0, three MME-VLA, RLDX-1, XR-1, DM0.5, WALL-OSS-1.0-lite, Awomo-0.5I (WAM) |
| Cost | 28,000+ H100-hours, 42B+ VLM tokens, $120K+ API spend |

**Contribution.** Seven controlled studies, turned into a conditional design guide, and **X-Harness**, a reference recipe showing the takeaways compose without any weight update.

![Paper Fig. 1: study overview, benchmarks and headline gains](figs/fig1-overview.webp)

## Method

The harness has five parts (Paper Fig. 2):

- **Context**: instruction, video history, an optional task note, detector boxes and depth.
- **Tools**: perception (Grounding DINO, SAM 2, CoTracker3, Depth Anything V2), motion primitives, and the VLA itself as a tool taking a language sub-goal and a step limit.
- **Policy code**: the VLM writes code on training episodes and reuses it in every test episode. Free-form Python or a template; closed-loop if it reads live images and state.
- **Pre-test evolution**: revise the code from training failures; a gate keeps a revision only if training success rises (and at most two solved episodes regress).
- **Run-time tier**: *Offline* (0 VLM calls), *Semi-online* (VLM only on failure signals), *Full-online* (VLM every sub-goal).

![Paper Fig. 2: the policy harness and where each of the seven studies sits](figs/fig2-harness.webp)

No benchmark gives the harness ground-truth object poses or masks at test time; everything comes from RGB detectors plus depth.

**X-Harness**, the composed recipe:

1. Show the VLM video, a task note and detector outputs **before** it writes code.
2. Free-form closed-loop Python that calls primitives and the VLA.
3. Evolve 8 gated rounds on 5–40 training episodes per task.
4. Run Offline; on the two longest-horizon suites, add multi-turn rescue triggered only by physical failure signals.

{{viz: viz/studies.html height=780 caption="The seven design studies: pick a study and a panel to see what changed and by how much (paper Tables 6–25)"}}

## Key Results

The seven takeaways (Paper Table 1):

| # | Finding | Measured effect |
|---|---|---|
| T1 | Delegate motion via VLA sub-goals; don't let VLMs output poses | 17.3 → 51.9 (RoboMME, Flash) |
| T2 | Full video, task notes, tool outputs before coding; accurate depth for primitives | 30.3 → 51.9; depth +16.4 |
| T3 | Closed-loop code, no in-loop VLM calls | 0.5–10 Hz → 16.7–25 Hz |
| T4 | Templates for weak coders, free-form for strong | +7.6 / −5.9 / −3.0 (Flash / Sonnet / Opus) |
| T5 | Delegate to strong VLAs; add logic where they fall short | LIBERO-PRO position 23.6 → 97.5 (Opus) |
| T6 | 4–8 gated evolution rounds | 50.3 → 88.9 → 91.7 (rounds 0 / 4 / 8) |
| T7 | Rescue on failure triggers, not takeovers or Full-online | 65.6 → 77.3 (RoboCasa365, pool) |

Main benchmark results with Opus-written Offline code (Paper Table 2):

| Benchmark | Base | Alone (rerun) | X-Harness (Opus) | Gain |
|---|---|---|---|---|
| RoboMME | MME-VLA | 50.0 | 89.7 | +39.7 |
| LIBERO-PRO (4 shifts) | π0.5 | 58.6 | 95.4 | +36.8 |
| LIBERO standard | π0.5 | 97.2 | 96.1 | −1.1 |
| RoboTwin 2.0 | π0.5 | 76.6 | 88.6 | +12.0 |
| RoboCasa365 fixed | π0.5 | 29.1 | 37.6 | +8.5 |
| RoboDojo | π0.5 | 9.6 | 28.1 | +18.5 |
| VLABench | π0.5 | 25.5 | 68.3 | +42.8 |
| SimplerEnv | π0 | 57.5 | 82.5 | +25.0 |

{{viz: viz/results.html height=760 caption="All eight benchmarks, gain vs base strength on 18 slices, stronger base policies with rescue, and fresh unseen seeds (paper Tables 2, 19, 31, 34)"}}

![Paper Fig. 5: in-loop VLM calls stall the robot; evolved Offline code runs at native rate](figs/fig5-call-timing.webp)

## What matters: where the harness helps

The evolved code behaves like a **router**, not a wrapper (Paper Fig. 7, Table 21):

- On in-distribution suites, it hands control to the VLA in 92.5–100% of solved episodes and stays within about a point of the VLA alone.
- On LIBERO-PRO shifts, VLA use drops to 66.3% as the code switches to 3D primitives.
- On RoboMME (memory), only 11.3% of solved episodes touch the VLA at all.

![Paper Fig. 7: gains concentrate where the base VLA is weak](figs/fig7-where-harness-helps.webp)

Two scaling patterns hold on every benchmark:

- **Weaker base VLA, bigger gain.** RoboCasa mobile: π0.5 +13.1, XR-1 +6.7; RoboDojo: π0.5 +11.7, DM0.5 +4.8.
- **Stronger coder, bigger gain.** VLABench over π0.5: Flash +10.8, Sonnet +26.6, Opus +42.8.

**Real robot (Appendix J).** A bimanual YAM robot with uncalibrated RGB cameras and adapted-π0.5 servers, two memory/state tasks, code written by Gemini 4 Argon:

- 100% clean and 99.3–100% perturbed accuracy, but measured by **offline replay on held-out recordings** (30 and 44 episodes).
- Live integration is a check that 226/226 generated action chunks are valid, plus one shown scooping rollout. No live success rate is reported.

## Limitations (per the authors)

The paper has no limitations section. Caveats it states elsewhere:

- All seven studies run in simulation; the real-robot check is "supplementary" (Appendix J).
- RoboCasa365 stays hard: π0.5 fixed-base only reaches 37.6% even with Opus.
- Full-online calling costs 4–17× the tokens of Semi-online, and in-loop designs stall the robot.
- Primitives-only code depends on accurate depth; monocular depth drops it about 30 points.

## Claude's Take

> [!claude] The headline "+42.8" is the best VLM on the weakest base
> Every top-line gain is Opus over a VLA rerun, chosen per benchmark. With Flash, the same VLABench gain is +10.8, RoboCasa mobile +2.7, RoboTwin +1.6. The study's own point is that the gain is conditional on coder strength, so the single "up to +42.8" number oversells a typical deployment.

> [!claude] Evolution is per-task tuning on training seeds, which makes the comparison less zero-shot than it reads
> X-Harness runs 8 gated rounds on 5–40 training episodes **per task**, with simulator diagnostics (ground-truth poses, oracle-mask reruns) in the failure reports on every benchmark except RoboDojo. The frozen VLA gets no such per-task adaptation. Test seeds are held out, and dropping diagnostics costs only 5.6 points, so the gains look real. But the fair framing is "per-task program synthesis with ~10 rollouts" vs "a generalist checkpoint", not harness vs VLA on equal footing.

> [!claude] The strongest-base results show where the ceiling is
> With Awomo-0.5I on RoboCasa365, Offline code adds +1.6 on fresh seeds (not significant), and the whole gain to 72.6 comes from Semi-online rescue. When the base policy is already good, compiled code mostly delegates, and recovery at run time is what pays. The "Offline, zero VLM calls" story is cleanest on benchmarks with weak bases or shifted layouts.

> [!claude] The study-level findings are the durable part
> The individual numbers are tied to these VLMs and checkpoints. But the directions are consistent across many cells and pass paired tests: delegate motion rather than predict poses, compile feedback into closed-loop code, show perception before coding, gate revisions, rescue rather than take over. Those transfer to [[stage]], [[robotuse]] and [[hexashell]]-style designs as checklists.

> [!claude] Real-robot evidence is thin
> Appendix J's 100% numbers are replays of held-out recordings plus chunk validity checks on live servers. That checks the code's decisions and interfaces, not closed-loop physical success. It should not be cited as a real-world success rate.

> [!question] Which RoboTwin 2.0 numbers are canonical?
> Table 2 reports Flash / Sonnet / Opus 75.9 / 83.4 / 88.6 (first harness version). Tables 19, 26 and 35 report 78.2 / 81.2 / 83.3 for the later version, and Table 27 finds the later version 5.3 points worse for Opus. The +12.0 headline uses the earlier version; the paper does not say why the later version regresses here.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- *What matters in orchestrating robot policies: A systematic study of hierarchical VLA agents* (Hu et al., arXiv 2606.10267): the closest prior ablation, single regime.
- *JustRUA: A controlled study of GPT-6 robot-use agents* (Wang et al., arXiv 2611.16009): VLM-only harness ablations on one benchmark.
- Phillip Isola, *Robot-Use agents* (blog): coins the framing.
- *Can Astra guide a VLA to solve RoboMME?* (Chen et al.): self-evolving harness on the memory benchmark.
- [[robodojo]], [[libero-pro]], [[robocasa365]]: the benchmarks where gains are largest or smallest.

## TODO

- [ ] Look at the released evolved policy code for one RoboMME task (github.com/google-research/x-as-policies) to see what "closed-loop state machine" code looks like after 8 rounds.
- [ ] Check whether a later version explains the RoboTwin first-vs-later harness regression.
