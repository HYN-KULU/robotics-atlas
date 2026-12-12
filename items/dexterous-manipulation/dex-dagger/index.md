---
type: paper
title: "Dex-DAgger: Correcting Dexterous Hand Policies with a Compliant Active Leader Glove"
short: Dex-DAgger
authors: [Alvin Zhu, Mengda Xu, Yifan Hou, Shenli Yuan, Ken Goldberg, Pieter Abbeel, Linxi "Jim" Fan, Yuke Zhu]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.10550
website: https://research.nvidia.com/labs/gear/dex-dagger/
code:
categories: [dexterous-manipulation, force-tactile, robot-hardware]
keywords: [dexterous hand, DAgger, human-in-the-loop, interactive imitation learning, compliance control, force feedback, teleoperation, exoskeleton glove, world action model, GR00T]
tldr: "Human-in-the-loop DAgger for a 22-DoF hand through a 16-DoF active glove that is joint-matched to the robot hand. During a correction the policy keeps running and the glove renders a virtual spring toward its target plus the robot's contact torque, so the human adds a small delta and eases back before hand-back. One round of 20 corrective episodes per task lifts a post-trained GR00T 2 from 0.29 to 0.69 average success on six real tasks, vs 0.30 for 20 extra demos and 0.48 for takeover DAgger on the same glove."
status: to-read
tier: B
tier_why: "Glove-based DAgger with force rendering; hardware-specific"
added: 2026-12-11
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: live-imitation
    note: Same problem from the algorithm side. Live Imitation makes HG-DAgger-style interventions pay off in minutes by training while collecting; Dex-DAgger keeps one offline round but changes how a dexterous correction is physically made
  - id: force-modulated-dexterity
    note: Also compliance control on a glove-teleoperated 22-DoF hand, but on the robot side during demonstration; Dex-DAgger renders compliance at the human's glove during correction
  - id: exploratory-midtraining
    note: Another answer to "plain demos miss the states the policy reaches". β-DATA perturbs scenes during teleop; Dex-DAgger collects labels at on-policy failure states
  - id: robottt
    note: Same NVIDIA GEAR group and GR00T family; RoboTTT also reports DAgger-style data
  - id: pld
    note: NVIDIA GEAR's other post-training route, residual RL instead of human corrections
  - id: dexforesight
    note: Also post-trains a GR00T-family model on Sharpa Wave hands for dexterous tasks
  - id: t-rex
    note: Same hand (Sharpa Wave) on contact-rich bimanual tasks; improves the model (tactile expert) rather than the data
---

## Summary

**Problem.** DAgger fixes compounding errors by collecting human labels at the states the policy actually reaches. For a multi-fingered hand those labels are hard to get:

- A **takeover** swaps the policy's command for the human's. If the poses don't match, the hand jumps and knocks the object.
- The human sees nothing of what the policy *wanted*, so they tend to redo the motion their own way.
- At **hand-back** the policy resumes from wherever the human left the hand, often far from its own target.

**Core idea.** Make the correction *compliant and remote*: the policy keeps running while the human corrects through a glove that pulls them toward the policy's intention.

**Contributions.**

- Remote compliant DAgger: the glove renders two joint torques, a spring toward the running policy's target and the robot's contact torque.
- A 16-DoF active glove, joint-matched to 16 of the SharpaWave hand's 22 joints, so no retargeting is needed.
- Six real-robot tasks (tool use, in-hand rotation, insertion): one round of 20 corrections per task beats matched extra demos, passive-glove corrections and takeover.

{{video: https://research.nvidia.com/labs/gear/dex-dagger/assets/cover.mp4 caption="Project page teaser"}}

## Method

![Paper Fig. 2: the glove (leader) commands the robot hand (follower) during an intervention; policy intention and contact are rendered back as one torque](figs/fig2-overview.webp)

**Two control modes** (100 Hz glove controller):

| Mode | Robot command | Glove does |
|---|---|---|
| Policy execution (m = 0) | policy target $q_\pi$ | tracks $q_\pi$, no torque |
| Intervention (m = 1) | glove pose $q_{glove}$ | renders $\tau_\pi + \tau_c$ |

**The two torques.**

- **Policy intention** $\tau_\pi = -K e - D\dot e$, with $e = q_{glove} - q_\pi$. The spring's anchor keeps moving because the policy keeps running. Damping acts on motion *relative to the policy*, so following the policy is free.
- **Contact** $\tau_c = -K_c(q_{cmd} - q)$: when an object stops a finger short of its command, the gap is rendered as resistance. It needs no contact detection.

**Design details that matter.**

- The glove tracks the policy *target* $q_\pi$, not the measured joint $q$. Under contact they differ, and mirroring $q$ would release the grasp pressure the moment a human takes over.
- During a correction, $K$ and $D$ drop to about 60% of their tracking values over 0.66 s, so control passes smoothly to the human. Gains are tuned per operator, and no values are reported.
- Operators are told to ease off until the spring force fades, *then* hand back.

![Paper Fig. 3 (schematic): four kinds of correction, showing how the two torques push in each case](figs/fig3-corrections.webp)

**Data and retraining.**

- Each corrective episode stores the observation with $q_{cmd}$ as the action label. During a correction that label is the glove command, even under contact.
- Corrections are aggregated with the initial demos and the policy is retrained once.
- Sampling weights relative to demo steps: intervention steps ×4 (after CR-DAgger), policy-executed steps in corrective episodes ×0.5 (after IWR/Sirius).
- Base policy: GR00T 2 (a world-action model), post-trained per task on 80 demos (screwdriving) or 50 (the rest), collected by ordinary teleop.

{{viz: viz/handback-toy.html height=520 caption="Illustrative · not paper data: takeover vs compliant correction on one joint; drag the push and stiffness sliders and watch the hand-back gap"}}

## Key Results

**Setup.** Tianji Marvin M6 dual-arm robot with two SharpaWave hands. 20 trials per bar (10 × 2 inference seeds). Every method adds 20 episodes per task and uses the same training recipe.

| Method | Avg end-to-end (6 tasks) |
|---|---|
| Base policy | 0.29 |
| + 20 more demos (matched quantity) | 0.30 |
| + 20 passive-glove corrections | 0.36* |
| + 20 takeover corrections (same active glove) | 0.48* |
| **+ 20 Dex-DAgger corrections** | **0.69** |

\*Tasks where corrections could not be collected count at max(base, matched), so these averages are flattering.

{{viz: viz/results.html height=600 caption="Paper Fig. 6 (all nine criteria), Table 2 (command step at intervention start and hand-back) and Fig. 7(c) (screwing stage)"}}

**Highlights.**

- Gain over base is ≥0.20 on every criterion; the largest is cutting (0.20 → 0.80).
- In-hand screwdriving: screw 1 0.30 → 0.75, screw 2 0.05 → 0.45.
- vs takeover on the 7 criteria where both exist: 104/140 vs 77/140 trials.
- Twenty extra demos stay within 0.10 of the base on every criterion.

{{video: https://research.nvidia.com/labs/gear/dex-dagger/media/results/screwdriver_dagger_episode/web/episode31_corrections_from_2.8s_glove_left.mp4 caption="Project page: a recorded corrective episode on in-hand screwdriving (glove view)"}}

## What matters: hand-back vs takeover

![Paper Fig. 7: (a) a takeover screws with the human's own turns and leaves a gap; (b) compliant corrections enlarge the policy's own turns and return to it; (c) screwing-stage success](figs/fig7-takeover-vs-compliant.webp)

**Collectability is itself a result.**

| Task | Passive glove | Takeover |
|---|---|---|
| In-hand screwdriving | not collectable | not collectable (hand-back step dislodges the tool) |
| Cut & tape paper | not collectable (~1 h, 3 experts, 0 usable rollouts) | collected |
| Reorient & fasten bolt | not collectable | collected |

**Measured command steps** (Table 2, RMS over all 22 joints, 5 operators × 5 episodes):

| Method | At start | At hand-back | Worst joint at hand-back |
|---|---|---|---|
| Passive glove | 5.31° | 10.33° | 32.23° |
| Takeover | 1.23° | 10.12° | 47.12° |
| Dex-DAgger | 1.32° | **3.19°** | **11.05°** |

Synchronization explains the small start; the policy-intention spring explains the small hand-back.

**Takeover can hurt.** On the screwing stage alone (bolt already inserted), takeover corrections drop success below the base (0.70 → 0.60) while Dex-DAgger reaches 0.90. Operators who took over screwed with their own rhythm, an extra turn included, which 20 episodes could not teach.

## Limitations (per the authors)

- One correction round, six tasks, 20 trials per condition, one robot and one policy class.
- Comparisons are matched in episodes, **not in human time**.
- Built for corrections close to the policy; a whole new strategy has to be forced against the spring. The stiffness trade-off is not studied.
- Contact feedback comes from joint position error only, so contact that doesn't displace a joint is invisible.
- The glove fits one hand model, and skips the little finger and the thumb's MP abduction. Corrections touch the hand only, not the arm.

## Claude's Take

> [!claude] The cleanest comparison is takeover on the same glove
> Matched-quantity demos and passive gloves are expected losers. The interesting baseline is takeover DAgger with the *same* synchronized, contact-rendering glove, which isolates one variable: whether the policy's intention is rendered during the correction. That alone is worth +0.10 to +0.30 per criterion and a 3× smaller hand-back step. It's a strong argument that "how a correction is made" matters, not just "where".

> [!claude] The headline averages flatter the baselines, not Dex-DAgger
> In the average, tasks where passive or takeover corrections couldn't be collected count at the higher of base and matched quantity. So 0.36 and 0.48 are generous. The honest per-criterion picture (viz above) is even more lopsided, especially on screwdriving where only Dex-DAgger produced any data.

> [!claude] "Close to the policy" is both the feature and the ceiling
> The spring keeps corrections small, which is exactly why 20 episodes suffice. But a policy with a wrong strategy can't be fixed cheaply this way. The takeover failure on screwing shows the flip side: big strategy changes need far more data. Together they suggest using compliant DAgger for polishing and demos (or a softer spring) for re-teaching. The paper doesn't map out where that boundary is.

> [!claude] Hardware lock-in is the real cost
> The method depends on a glove kinematically matched joint by joint, with RCM linkages placing flexion axes at the finger joints. It's elegant for SharpaWave and the authors say a new hand needs a new design. Compare FOMO-Dex, [[force-modulated-dexterity]], which puts compliance on the robot side and is hand-agnostic in principle.

> [!question] How much human time does a round take?
> Comparisons are matched by episode count, not operator minutes. One screwdriving episode had 10 corrections covering 40 s of 135 s, but there's no total collection time per method. That would matter for the comparison with [[live-imitation]], which optimizes wall-clock time.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- CR-DAgger (compliant residual DAgger through a handle on the robot): the closest prior work and the source of the ×4 intervention weighting.
- ReDex: finger-level compliant repair of sim-to-real dexterous policies.
- HG-DAgger: the human-gated takeover baseline.
- DITTO / DITTO-X: joint-matched hand exoskeletons with force feedback.

## TODO

- [ ] Check the project page for code and glove CAD once released
- [ ] Look up the "Replace flashlight battery" result that appears only on the project page
