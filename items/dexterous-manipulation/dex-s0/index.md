---
type: paper
title: "Dex-S0: A Hand-Object Interaction Controller to Map Coarse Behaviors into Fine-Grained Actions"
short: Dex-S0
authors: [Anas Houssaini, François Hogan, Kenneth Shaw, Mustafa Mukadam, Nur Muhammad Mahi Shafiullah, Homanga Bharadhwaj, Jitendra Malik, Julen Urain]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.38281
website: https://dexs0.com
code:
categories: [dexterous-manipulation, agentic-robotics]
keywords: [dexterous hand, frontier VLM, robot-use agent, diffusion policy, flow matching, wrist camera, skill library, tool use, shared autonomy, teleoperation]
tldr: "A local 'hand-object interaction controller' sits under a frontier agent (GPT-6 Astra or Claude Opus 5.5). The agent sends a skill token (grasp, press, release…) plus a rough 2 s wrist path; Dex-S0, a small rectified-flow DiT trained on ~50 play demos per skill, starts denoising from that path and corrects it from cropped wrist depth and finger proprioception. In sim, precise tasks go from 3% to 63% zero-shot (pick-and-place 48% → 88%); on a real 22-DoF Sharpa hand GPT-6 Astra reaches ≥4/5 on all five tasks, including two tool-use tasks it never solves alone."
status: to-read
tier: A
tier_why: "A clean interface for putting a frontier agent on a dexterous hand (skill token + coarse path seeding a local diffusion controller); borrow the interface, the evidence is small and per-object"
idea: planner-over-vla
added: 2026-12-12
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: stage
    note: Same division of labor (frontier agent decides, a learned low-level policy executes); STAGE calls a frozen VLA, Dex-S0 a small local controller trained per object
  - id: unexpected-robot-policy
    note: Cited as evidence that pure agents top RoboDojo; Dex-S0 targets the dexterous, contact-rich tasks where those agents fail
  - id: frs
    note: Both start the flow from a coarse command and let the learned field pull it to a feasible action; FRS inverts a frozen VLA's ODE, Dex-S0 seeds the wrist SDEdit-style in a controller trained for that
  - id: scaffolding-dex
    note: Another VLM-plans / learned-policy-executes split for dexterous hands; there a residual RL tracker follows VLM keypoint plans
  - id: dexgo
    note: Both build on DexterityGen's "foundation controller" idea of turning coarse commands into dexterous actions
  - id: dap
    note: Alternative route to agent-driven dexterity on Sharpa hands, composing retrieved teleop contact snippets instead of a trained local controller
  - id: harness-vla
    note: Same layering with a VLA as the low-level executor
  - id: hexashell
    note: Cited as a strong agentic harness that still underperforms on dexterous, contact-rich tasks
  - id: fewer-tokens
    note: Cited (PyRUA-Lean) alongside HexaShell as agent harnesses reaching ~70% that fail on dexterous tasks
---

## Summary

**Problem.** Frontier agents now plan well and can say roughly where a hand should go. On dexterous tasks they fail on the "last mile": a finger lands 2 cm off the spray nozzle, the toast misses the slot. Fig. 1 shows GPT-6 Astra alone failing at real tasks it completes through Dex-S0.

**Idea.** Borrow the whole-body-controller split from humanoids. The agent (the "behavior policy") sends:

- a **skill token** from a fixed set (reach, grasp, press, release, carry, …);
- a **coarse 2 s wrist trajectory**.

A small local policy, the **Hand-Object Interaction Controller (HOIC)**, turns these into finger and wrist actions using only **cropped wrist depth + finger proprioception**.

**Contribution.**

- The HOIC framing, and two desiderata for it: *locality*, and a balance between following the intent and correcting it, calibrated to how precise the upstream policy is.
- An img2img-style diffusion design that needs **no paired data** from the agent.
- Evidence with GPT-6 Astra and Claude Opus 5.5 in sim and, for Astra, on a real hand.
- The authors claim it is the first demonstration of agentic models doing real-world dexterous manipulation.

![Paper Fig. 1: GPT-6 Astra alone (top) vs through Dex-S0 (bottom) on four real tasks](figs/fig1-teaser.webp)

## Method

![Paper Fig. 2: the agent sends a 2 s trajectory + skill token; Dex-S0 denoises from that trajectory conditioned on wrist depth and proprioception; the robot runs 0.5 s and re-plans](figs/fig2-architecture.webp)

**Assumptions about the agent.** Wrist targets within a few cm, coarse finger intent (open/close), and a skill token.

**Interface per agentic step.**

- The agent answers with a skill and where the palm should be after 1 s and 2 s.
- These are interpolated into a 40-step, 20 Hz path, with speed clipped to 30 cm/s and 90°/s.
- The robot executes the first 0.5 s, then the loop repeats.
- Without Dex-S0 the agent also sets the finger joints itself.

**Network.** It is small and trains on one L40S:

| Part | Choice |
|---|---|
| Backbone | Encoder–decoder DiT, width 512 |
| Encoder | 6 layers over 3 tokens: wrist depth (224², clipped at 0.30 m, ResNet-18 from scratch), skill embedding, finger proprioception |
| Decoder | 6 DiT blocks over 40 action tokens (2 s at 20 Hz), AdaLN on flow time + mean encoder token |
| Generative model | Rectified flow, 8 Euler steps |
| Output | Wrist pose relative to the current frame (IK to the arm) + absolute finger joints |

**The key trick: seeding the flow with the agent's trajectory.**

- At inference the **wrist part of the initial sample is the agent's path** and the fingers start from noise, as in SDEdit / shared-autonomy diffusion.
- During training the wrist seed is the true path when moving freely or carrying an object. During the approach it is a Gaussian-process sample, so the model learns to pull nearby paths onto its contact modes (Table IV).
- The skill token (AdaLN) tells it what the fingers must do. It also tells it how much to correct the wrist.

**Data.**

- About 50 demos per skill: scripted-oracle rollouts in sim (100 episodes per task), teleop play with a MANUS glove + Vive on the real robot.
- A VLM segments and labels each demo with skills.
- Targeted synthetic augmentation adds 1,024 random wrist paths per chunk, only in free-space and in-hand phases. Coverage there should be wide (follow the agent) and narrow near contact (snap to known modes).
- Grasp chunks are relabelled as reach with probability 0.25.

![Paper Fig. 3: the same "grasp" token yields a wrap on the spray can and a pinch on the duck, decided from wrist depth](figs/fig3-one-token-two-grasps.webp)

{{video: https://dexs0.com/s/media/hero4.mp4 caption="Project page hero video: the agent sends a rough hand motion, Dex-S0 fixes it from the wrist camera"}}

## Key Results

**Sim robustness.** A scripted oracle (true state, replans every 5 steps) has its wrist commands corrupted near contact. There are four error types at 4–6 magnitudes each, 10 episodes per point, over four DexSuite tasks: duck (Allegro), pan (Allegro), spray (Sharpa), toaster (Sharpa).

{{viz: viz/robustness.html height=430 caption="Table X redrawn: success vs error magnitude, executed directly vs through Dex-S0, per task and error type"}}

| At the largest error | Duck direct → +Dex-S0 | Pan | Spray | Toaster |
|---|---|---|---|---|
| Position bias 10 cm | 4 → 82 | 26 → 100 | 4 → 100 | 2 → 84 |
| Approach tilt 45° | 2 → 82 | 26 → 100 | 0 → 100 | 22 → 82 |
| Jitter 0.8 | 0 → 76 | 16 → 100 | 0 → 100 | 0 → 94 |
| **No error** | **100 → 78** | 100 → 100 | 100 → 100 | **100 → 90** |

**With real agents.** GPT-6 Astra (effort high) and Claude Opus 5.5 (effort xhigh) act zero-shot (empty context, 10 episodes per task). They also act with in-context learning: one conversation of up to 20 episodes, success feedback after each, learned = 3 successes in a row, 3 runs.

{{viz: viz/agents.html height=440 caption="Zero-shot sim (Fig. 5c–d), real robot (Fig. 8) and ablation (Fig. 6), agent alone vs through Dex-S0"}}

- **Sim, zero-shot.** Pick-and-place averages go from 48% to 88%. Spray/toaster go from 3% to 63%: Astra 80/90, Opus 30/50.
- **Sim, in-context learning.** Through Dex-S0, Astra learns all four tasks in every run (80–165 agentic steps on average). Alone it learns the two pick-and-place tasks (~130–140 steps) and **never** spray or toaster. Opus learns the toaster in under half its solo steps and spray in 2/3 runs (vs 1/3 alone).
- **Real robot.** A 7-joint FAR arm with a 22-DoF Sharpa Wave hand, GPT-6 Astra, 5 trials per task:

| Task | Astra alone | Astra + Dex-S0 |
|---|---|---|
| Duck | 3/5 | 5/5 |
| Pen | 4/5 | 4/5 |
| Tomato (precise pinch) | 1/5 | 5/5 |
| Spray olive oil (tool) | 0/5 | 4/5 |
| Mozzarella with tongs (tool) | 0/5 | 4/5 |

![Paper Fig. 7: the five real tasks with their skill sequences, plus the qualitative salad chain](figs/fig7-real-tasks.webp)

## What matters: Ablations

With zero-shot GPT-6 Astra on pan, spray and toaster:

- Average 93% with full Dex-S0.
- **No wrist depth:** 13%. The object leaves the table in only 9/30 episodes, because proprioception can't locate the object.
- **No skill token:** 7%. The agent then has to set the fingers itself, and the hand closes on the object in only 4/30 episodes.

Both inputs are necessary. The token says *what*; the depth says *how*.

![Paper Fig. 4: success vs relative error severity (averaged over error types) for the four sim tasks](figs/fig4-error-robustness.webp)

## Limitations (per the authors)

- **Latency.** Each agentic decision takes on the order of 15 s, so closed-loop reactive control is impractical for time-sensitive tasks.
- **No object generalization.** Test objects are the training objects. Dex-S0 generalizes spatially (trained on spray circles, sprays arbitrary patterns) but "cannot yet pick any object or use any spray bottle". Scaling to a generalist HOIC is future work.

## Claude's Take

> [!claude] The interface is the contribution
> "Skill token + coarse path, seeded into a local diffusion controller" is a clean contract between an agent and a dexterous hand. The agent only has to name the skill and get within a few centimetres, which is what agents are good at. Because the agent's path is used as the initial sample rather than as paired training data, the controller can be trained on play data alone and swapped under any agent. This is worth borrowing even if the specific controller isn't.

> [!claude] Each controller is trained per object and per task
> Every Dex-S0 is trained on ~50 demos per skill on *the same objects it is tested on* (100 scripted episodes per sim task, 50 teleop episodes per real task). The spray and toaster ablations train on pan + spray + toaster data jointly. Read the headline as "a per-task local controller rescues the agent", not as a general dexterity layer. The step from this to DexterityGen-style generality is the open problem, and the authors say so.

> [!claude] Dex-S0 has a price at zero error
> In the robustness study the oracle alone scores 100% on every task at zero error. Through Dex-S0 it drops to **78% on duck** and **90% on toaster**, and those levels stay flat across all error magnitudes. So the controller does not "only correct": on the duck it imposes its own ~80% ceiling. That is still a great trade when the agent is imprecise, but a precise upstream policy would be better off without it on that task.

> [!claude] The salad demo had no agent in it
> The long-horizon Caprese salad (tongs → tomato → spray) is shown only qualitatively in the paper. The project page states that "we sent every rough hand motion and skill ourselves, and no agent ran". It demonstrates skill chaining by the controller, not an agent solving a long-horizon dexterous task.

> [!claude] Small numbers, consistent direction
> - Real-world results are 5 trials per cell; zero-shot sim results are 10 episodes with one run per condition.
> - The precise-task gains are big enough (0/5 → 4/5 on both tool tasks, 3% → 63% in sim) that the direction is clear. Don't compare Astra vs Opus through Dex-S0 (90 vs 50 on toaster) as a model ranking at this n.
> - Only GPT-6 Astra was run on the real robot.

> [!claude] Where it sits in the library
> This is the dexterous analogue of [[stage]] and [[harness-vla]]: the frontier agent keeps the decisions, and a learned local policy owns contact. It contrasts with [[dap]], which reaches agent-driven dexterity by retrieving and fitting real teleop contact snippets instead of training a controller. The flow-seeding is a sibling of [[frs]], which snaps a coarse command to a frozen VLA's nearby mode.

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## Related Work to Read

- DexterityGen (Yin et al., 2025): the "foundation dexterity controller" Dex-S0 builds on; not in the library.
- DexSuite (Houssaini et al., 2026): the simulation framework used for all sim tasks.
- To the noise and back (Yoneda et al., 2023) and SDEdit (Meng et al., 2021): the trajectory-seeded denoising Dex-S0 adapts.

## TODO

- [ ] Try the in-browser simulator on dexs0.com to see how far off a command can be before Dex-S0 picks the wrong mode
- [ ] Add DexterityGen if a generalist HOIC follow-up appears
