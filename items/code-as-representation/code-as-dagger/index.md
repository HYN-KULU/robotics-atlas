---
type: paper
title: "Code as DAgger: Teaching Robot Policies to Recover through Agentic Coding"
short: Code as DAgger
authors: [Shunkai Zhou, Puzhen Yuan, Yanjiang Guo, Yingdian Cao, Jianyu Chen, Hongbin Zha]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.10332
website: https://shunkaizhou.github.io/code-as-dagger/
code: 
categories: [code-as-representation, agentic-robotics]
keywords: [coding agent, DAgger, recovery behavior, data generation, imitation learning, pi0.5, RoboDojo, sim-to-real, bimanual manipulation]
tldr: "A coding agent (Codex + GPT-6 Astra) watches ten failed π0.5 rollouts per task and writes one simulator program that injects parameterized versions of those errors (e.g. shift the bowl 3–10 cm before a grasp) and then scripts the recovery. The frozen program mass-produces recovery trajectories with no further agent calls; one shared π0.5 trained on them plus expert demos lifts six-task RoboDojo success from 25.7% to 59.3% and perturbed-state recovery from 23.3% to 52.0%. Adding the sim recovery data to 100 real demos lifts a real dual-arm Piper from 52% to 70%."
status: to-read
tier: B
tier_why: "Agent scripts recovery data from observed failures; 'scripted recovery data', not DAgger"
idea: agent-as-engineer
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig2-overview.webp
related:
  - id: dex-dagger
    note: "The human-in-the-loop version of the same goal: a compliant leader glove lets a person correct a dexterous policy on its own states. Code as DAgger replaces the person with an agent-written program"
  - id: exploratory-midtraining
    note: "Same bet that deliberately induced off-nominal states plus recovery beat more clean demos; there a second human perturbs the scene during teleop, here a program does it in sim"
  - id: cleo
    note: "Also a coding agent writing privileged-state teachers that are distilled into a π0.5 student; Cléo runs true DAgger rounds on student states, Code as DAgger generates recovery data offline"
  - id: galbot-astra-policies
    note: "Cited as the 'agent in the loop' alternative (GPT-6 Astra correcting π0.5 online); this paper's pitch is to pay the agent once and compile its corrections into code"
  - id: robodojo
    note: Benchmark used for all six simulation tasks (Clean and Random conditions)
  - id: rax
    note: Cited; agent explores and compiles a reusable program, but deploys the program as the policy. Here the program is only a teacher
  - id: embodied-turing-machines
    note: "Cited as COAP; agent-written code runs as the policy on RoboDojo. Code as DAgger distills such code into one VLA instead"
  - id: aspire
    note: Cited; skill-library code refined through interaction, kept as the policy rather than used to generate training data
  - id: enpire
    note: Cited; agents improve policies and training code from real trials
  - id: harness-vla
    note: Cited as agent-in-the-loop steering of a frozen VLA, the run-time cost this paper avoids
  - id: x-harness
    note: "Large-scale harness study; its finding that compiled, zero-call code beats per-step VLM calls is the same cost argument made here"
  - id: vpp2
    note: Same group (Yanjiang Guo, Jianyu Chen); cited world-action-model line
  - id: recova
    note: "Cited; the online counterpart: a coding agent discovers recovery skills in a digital twin, then a VLM monitor runs real-robot DAgger with a separate recovery policy and human fallbacks"
---

## Summary

**Problem.** Imitation-learned policies drift into states the demos never covered and then can't recover. DAgger fixes this with expert labels on the learner's own states, but a human (HG-DAgger) is expensive, and a frontier agent correcting each rollout (≈$20 and 20 min per rollout here) is slow.

**Idea.** Pay the agent once per task. It looks at ten failed π0.5 rollouts, names the recurring error patterns, and writes **one program** that:

- runs the task with a scripted closed-loop controller,
- injects a *parameterized* version of each error (direction, magnitude, orientation offset),
- then executes the recovery and finishes the task.

The frozen program generates thousands of recovery trajectories in parallel simulation, and **one shared π0.5** learns task execution plus recovery from expert demos + these trajectories.

**Main results.** Six RoboDojo tasks: success 25.7% → 59.3%, recovery from injected deviations 23.3% → 52.0%. On a real dual-arm AgileX Piper, adding the *simulated* recovery data to 100 real demos per task: 52% → 70%.

![Paper Fig. 1: RL, human DAgger, generalist agents in the loop, and Code as DAgger](figs/fig1-dagger-variants.webp)

## Method

![Paper Fig. 2: Program construction (agent writes and validates code in sim) then frozen execution (perturb, recover, record, train one shared VLA)](figs/fig2-overview.webp)

**1. Failure-guided program construction** (per task)

| Input to the agent | What it produces |
|---|---|
| Task instruction + success criteria | Task stages, eligible perturbation points |
| Example expert demos | A closed-loop scripted controller |
| 10 failed π0.5 rollout videos | Failure modes → perturbation families + recovery routines |

- The agent and program read object geometry and poses, robot state and contact information "through detection and grounding modules". The paper doesn't say how much of this is ground-truth sim state.
- The agent tests and revises in simulation; the program is **frozen once nominal success and recovery success both reach ≥95%**.
- Agent: Codex with GPT-6 Astra at xhigh reasoning.

**2. Recovery trajectory generation**

- One perturbation per episode, applied at a chosen stage: $s^+_\tau = I_m(s^-_\tau;\xi)$, moving an object or robot configuration.
- Two timings: **early correction** (fix an offset approach before the grasp fails) and **post-failure recovery** (resume after the interaction failed).
- Stack Bowls example: shift the target or support bowl horizontally by 3–10 cm in a random direction, hold 2 s, then realign with the rim or re-place over the moved stack.
- Recording starts *after* the perturbation and wait interval. The injected jump and earlier frames are cut, so the policy only imitates the correction.
- Only trajectories that fully complete the task are kept.

**3. Training**

- π0.5 base checkpoint, OpenPI flow matching, 3 cameras + proprioception + instruction, 50-step chunks (execute 20).
- Sampling is uniform over 24 groups (6 tasks × 2 conditions × expert/recovery), regardless of their size.
- Data: 100 expert demos + 1,000 recovery trajectories per task and condition.

The paper motivates this with DAgger's cost-to-go bound: the error term splits into nominal and deviated states, $\epsilon_\pi = (1-\rho)\epsilon_{nom} + \rho\,\epsilon_{dev}$, and expert demos only supervise the nominal part.

## Key Results

{{viz: viz/results.html height=520 caption="Task success by method and condition (Table 1), recovery / real-robot / unseen-task results (Tables 2–3, Fig. 5), and the agent-cost arithmetic (§4.4)"}}

**Task success (Table 1, avg. SR over 12 cells, 25 episodes each)**

| Method | Data per task × condition | Updates | Avg. SR |
|---|---|---|---|
| π0.5 | 100 expert | 20k | 25.7 |
| Equal duration | 50 expert + recovery of equal recorded length | 20k | 34.0 |
| Ours | 100 expert + 1,000 recovery | 20k | 51.3 |
| **Ours+** | same as Ours | 60k | **59.3** |

- Biggest wins: Stack Blocks 32 → 96 (Clean) and 12 → 80 (Random); Sort Nesting Dolls 8 → 68 and 0 → 44.
- Still hard: Make Toast ends at 16 / 8%. Push T Random drops from Ours (28) to Ours+ (20).

**Recovery from injected deviations (Table 2):** 23.3 → 52.0% avg.; Clean 24.7 → 57.3, Random 22.0 → 46.7. Largest: Stack Blocks Random 4 → 68.

**Real robot (Table 3, AgileX Piper, 25 matched rollouts):** Stack Blocks 44 → 64, Stack Bowls 60 → 76, avg. 52 → 70.

**Unseen task combinations (Fig. 5, Ours+ only):** 10/10, 10/10, 8/10 on three new instructions built from familiar operations.

**Cost (§4.4):** building a program costs ~$1,000–3,000 and 5–15 h per task; break-even is ~50–150 direct-agent rollouts.

![Paper Fig. 4: matched perturbed starts; the baseline keeps pushing the misaligned gripper, Ours+ realigns](figs/fig4-recovery.webp)

## What matters: the data-budget controls

The paper's controls, in order of how much they explain:

| Comparison | Δ avg. SR | What it isolates |
|---|---|---|
| π0.5 → Equal duration | +8.3 | Recovery vs expert data at **equal recorded duration** |
| Equal duration → Ours | +17.3 | Restoring all 100 expert demos and adding the full 1,000 recovery trajectories |
| Ours → Ours+ | +8.0 | 3× more updates on the larger corpus |

The duration-matched gain is real but concentrated: Stack Blocks +44 / +44 and Stack Bowls +8 / +8. Push T and Sort Nesting Dolls gain nothing, and Sort Dolls Clean even drops (8 → 0).

## Limitations (per the authors)

- Building a program still costs substantial time and tokens per task. They suggest reusing validated routines across tasks that share skills.
- Physical robots need reliable scene resets, which are slow by hand. They suggest generating recovery data in simulations reconstructed from real demos.

## Claude's Take

> [!claude] It's scripted recovery data, not DAgger
> DAgger labels the learner's own visited states. Here the learner's rollouts are used only once, as ten videos that tell the agent *which* error families to script. Every training state comes from the program's own trajectory plus an injected jump. That makes it closer to DART-style noise injection or IntervenGen with an agent-designed perturbation menu. The label matters because there is no second round: errors the student makes *after* training on this data are never fed back.

> [!claude] The headline compares 1,100 trajectories against 100
> "25.7 → 59.3" pits 100 expert demos against 100 expert + 1,000 recovery trajectories per cell, trained 3× longer. The cleanest control (equal duration) gives +8.3, mostly from the two stacking tasks. The missing baseline is obvious and cheap: the same frozen program with perturbations disabled can generate 1,000 clean scripted demos per cell. Without it, "recovery data" and "more scripted data" can't be separated.

> [!claude] Recovery is tested on the program's own perturbation menu
> Table 2's perturbed states are new samples of the *same* agent-designed perturbation types used for training data. So 52% measures "recovers from the deviations we trained it on", not recovery from the policy's own natural drift. The standard-episode gains in Table 1 are better evidence that natural drift is helped.

> [!claude] The real-robot result is the most interesting number
> Sim-generated recovery trajectories added to 100 real demos lift a real Piper from 52% to 70% on two stacking tasks. That suggests recovery *behavior* transfers across the sim-to-real gap even when the images don't match. Caveats: two tasks, 25 trials each, and again no "add 1,000 clean sim demos" control.

> [!claude] The cost argument holds, but only per task
> At $1–3k and 5–15 h per task, the program pays off after ~50–150 rollouts, and they collect 2,000 per task. But every new task needs a new program. The scalable claim depends on the shared VLA generalizing past the programs, and the only evidence is 28/30 on three unseen recombinations with **no baseline run** on those tasks. π0.5 might already do them.

> [!question] Unreported numbers
> The paper says the baseline is unchanged at 60k updates but gives no table row for it. It also gives no baseline for the three unseen tasks in Fig. 5. How many trajectories failed the full-completion filter is not reported either.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- DART (Laskey et al., CoRL 2017): noise injection during demos, the closest classic ancestor.
- IntervenGen (Hoque et al., IROS 2024): expands a few human interventions into many corrective trajectories.
- [[recova]] (Liu et al., arXiv 2610.01178): agent-guided failure recovery, cited as a code/digital-twin data generator.
- SimPT (Wang et al., arXiv 2610.29161): intervention-based VLA post-training in simulation.
- JustRUA (arXiv 2611.16009): Codex writes reusable routines from demos.

## TODO

- [ ] Check whether code is released and whether the frozen task programs can generate clean (perturbation-off) demos for the missing control
