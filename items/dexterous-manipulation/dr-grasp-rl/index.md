---
type: paper
title: "Dr. Grasp-RL: Diverse and Robust Dexterous Grasping via Reinforcement Learning"
short: Dr. Grasp-RL
authors: [Kunqi Xu, Xiaokang Sun, Xueyan Zou]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.29610
website: https://xkq1qkx.github.io/Diverse-Manip-RL-web/
code:
categories: [dexterous-manipulation, reinforcement-learning]
keywords: [dexterous hand, dexterous grasping, PPO, curriculum learning, reverse curriculum, teacher-student distillation, DAgger, grasp diversity, regrasping, sim-to-real]
tldr: "A plain MLP trained with PPO and a lift-height-only reward learns many different grasps of the same object, because training starts beside 9,036 Dexonomy grasps and the start state is walked backwards (open the fingers, back the hand off, move the object). On 5,031 unseen objects (xArm7 + XHand, mjlab) the teacher reaches 92.1% and the deployable student 88.1% vs 80.9% for the best baseline, and 14–19% of its successes come from regrasping after a failed first attempt, which no baseline does."
status: to-read
tier: B
tier_why: "Reset distribution from a grasp dataset gives diverse grasps with plain PPO; a trick to remember"
idea: object-goal-dex-rl
added: 2026-12-11
reviewed: 2026-12-11
cover: figs/fig1-overview.webp
related:
  - id: grasps-to-dexterity
    note: Also builds on Dexonomy grasps; G2D turns them into trajectories to pretrain a VLA, Dr. Grasp-RL uses them as RL reset states
  - id: opendexgrasp
    note: The generative "propose a grasp, then execute" route this paper argues against; OpenDexGrasp adds language conditioning
  - id: dexgo
    note: Concurrent single-RL-policy dexterous work; DexGO targets a specific final grasp, Dr. Grasp-RL lets the policy choose among many
  - id: dexformer-2
    note: Concurrent RL grasping policy; DexFormer 2.0 scales across arm–hand embodiments, Dr. Grasp-RL across grasp modes on one embodiment
  - id: robokit
    note: Fast grasp synthesis (Dex1B-style) could supply the near-grasp seed bank this method depends on
  - id: dex-x
    note: Cited by the paper; another PPO-teacher → student pipeline for dexterous hands
  - id: simtoolreal
    note: Same "one RL policy, many objects, teacher→student, sim-to-real" recipe, for tool use instead of grasping
---

## Summary

**Problem.** Dexterous grasping research has split in two:

| Route | Gives you | Misses |
|---|---|---|
| Generative grasp synthesis (DexGraspNet, Dexonomy, DexGrasp Anything) | Many different grasps per object | Open-loop execution; a bad contact is not corrected |
| RL grasping policies (UniDexGrasp++, RobustDexGrasp) | Closed-loop correction | Collapse onto one or two grasp styles |

**Idea.** Get both from one plain PPO policy by controlling *where episodes start*, not by changing the network or the reward. Start right next to thousands of known-good grasps, then gradually move the start state further back in time.

**Claim.** The resulting critic has many high-value "peaks" (one per grasp mode), so the policy can switch to another grasp when the first one fails.

{{video: https://xkq1qkx.github.io/Diverse-Manip-RL-web/media/overview/dr-grasp-rl.mp4 caption="Project video (2:38): method and real-world demos"}}

## Method

![Overview: time-reversed curriculum (a), privileged PPO teacher (b), BC + DAgger student (c)](figs/fig2-method.webp)
*Paper Fig. 2*

**Setup.** xArm7 + XHand (12 actuated finger joints) in mjlab (MuJoCo), physics at 1,000 Hz, policy at 10 Hz, 20 s episodes. Actions are 18-D deltas: hand-frame translation (1 cm), rotation (10°), finger joints (0.2 rad), turned into arm targets by IK.

**Reward.** Just object lift height, clipped at 20 cm, plus a terminal bonus for holding ≥18 cm for 2 s. No pose matching, contact or diversity terms.

**Curriculum.** Three stages, each mixing in the previous (easier) reset group:

| Stage | Start state | Gate to move on |
|---|---|---|
| 1 | Hand beside one of 9,036 Dexonomy-derived grasps (418 objects) | — |
| 2A → 2B → 2C | Fingers half-open → fully open and backed off 2–8 cm → 200 shared open-hand poses 5–25 cm away | 60% success on the new group |
| 3A → 3B | Object shifted ±5 cm → −5…25 × ±15 cm, independent of robot start | 70% on 3A |

{{viz: viz/curriculum.html height=500 caption="Reset-group mix in each training phase (paper Table S5); click a phase for its gate and update count"}}

**Teacher.** Separate actor and critic MLPs (512-256-128) on a 1,008-D privileged input: 152 state scalars (incl. object dynamics and contact forces), 600 tactile readings, and a 256-D PointNet shape feature from the full mesh. 1.54M parameters, no recurrence, no grasp-type or object-ID input.

**Student.** BC on teacher rollouts (43 rounds), then DAgger with half teacher-, half student-controlled worlds (33 rounds). Input is 398-D: object pose (from motion capture on the real robot), hand pose, finger angles, last 4 actions, and the frozen teacher shape encoder applied to the **known object mesh**. No tactile, contact or velocity inputs.

## Key Results

{{viz: viz/results.html height=800 caption="Paper Tables 1–3: success vs baselines, transfer to six asset sets, and the share of successes that need a regrasp"}}

| Test objects (5,031) | With arm | No arm |
|---|---|---|
| **Ours, teacher** | **92.11** | **93.23** |
| **Ours, student** | **88.06** | **91.87** |
| Best baseline | 80.89 (DemoGrasp, fixed start) | 73.51 (same) |
| Best RL baseline | 61.80 (RobustDexGrasp) | 65.14 (UniGraspTransformer) |
| Ours without seed poses | 9.68 | 9.53 |

- **Transfer (Table 2).** Student 70–95% across DexGraspNet, Objaverse, YCB, DGA, EGAD and VisualDexterity with the arm; best on 5 of 6 sets (DemoGrasp wins VisualDexterity, 97.33 vs 94.67).
- **Regrasping (Table 3).** On test objects with the arm, 14.1% (teacher) and 19.4% (student) of successes come after a failed first attempt, about 13 and 17 points of total success. Baselines: at most 0.8%.
- **Diversity (Fig. 4).** On one cuboid, 50 successful grasps per method: ours spreads about as widely in wrist pose as UniGraspTransformer (which distils per-object experts) and wider than the rest.

![Wrist-pose (MDS) and fingertip (PCA) distributions of 50 successful grasps per method on one cuboid](figs/fig4-diversity.webp)
*Paper Fig. 4*

## What matters: Ablations

| Variant (test, with arm) | Success |
|---|---|
| Full method | 92.11 |
| Lower-quality Stage-1 seeds (Lightning-Grasp instead of Dexonomy) | 54.18 |
| No seed poses, dense geometric reward instead | 9.68 |

**Takeaway.** The seed bank is the method. Bad seeds lose ~38 points that Stages 2–3 can't recover, and reward shaping alone gets almost nothing.

## Real World

![Real-world sequences: top row single-attempt grasps; lower rows failed contact followed by an online change of wrist pose, finger configuration or approach](figs/fig6-real-world.webp)
*Paper Fig. 6*

The student runs on the real xArm7 + XHand with **motion-capture object poses and known meshes**. The paper shows qualitative sequences only (Fig. 6; 24 clips on the project page). It reports no real-world success rate.

## Limitations (per the authors)

The paper has no limitations section. Caveats it states in passing:

- The real-world student needs calibrated motion-capture poses and the object's mesh.
- The multi-peak value landscape in Fig. 1 is a conceptual illustration, not a measured critic surface.
- Baselines are run as complete systems with their own embodiments, initialization and termination rules, so the Table 1 comparison is system-level.

## Claude's Take

> [!claude] The contribution is the reset distribution, not RL
> The network is a vanilla MLP and the reward is lift height. Everything that makes it work sits in the 9,036 Dexonomy seeds and the order they're relaxed in. The ablation says so directly: 92 → 54 with worse seeds, → 10 with none. It's best read as "Backplay / reverse-curriculum applied to a grasp-synthesis dataset". The cost is that diversity is inherited from Dexonomy rather than discovered.

> [!claude] "More than 20,000 unseen objects" overstates the novelty of the test
> The headline test partition is 5,031 objects. The 20,000+ figure sums six asset sets in Table 2, and the paper never says whether any of them overlap the 418 training objects or come from the same sources.

> [!claude] The regrasp result is the most convincing evidence of closed-loop control
> Baselines essentially never succeed on a second attempt (≤0.8% of successes); here ~1 in 5 student successes on unseen objects does. That is a qualitative difference, not just a higher number. It also explains part of the success gap: about 13–17 points come from retries a single-shot system can't make.

> [!claude] The student still needs privileged information in practice
> "Deployable" here means motion-capture object pose plus the exact object mesh (for the shape feature). That's a long way from camera-only grasping, and there's no real-world success rate. The real-robot evidence is qualitative.

> [!question] Do the Table 2 asset sets overlap the training objects?
> The 418 training objects and the 5,031-object test partition are not traced to source datasets in the paper. DexGraspNet and Dexonomy assets could overlap the "DexGraspNet (5000+)" column.

## Discussion Log

- **2026-12-11**: Initial write-up.

## My Notes

## Related Work to Read

- Dexonomy (Chen et al., 2025): source of the seed grasps.
- Reverse Curriculum Generation (Florensa et al., 2018) and Backplay (Resnick et al.): the start-state curricula this builds on.
- OmniReset / "Emergent dexterity via diverse resets" (Yin et al., 2026, arXiv 2603.15789): diverse programmatic resets without a curriculum.
- DemoGrasp (Yuan et al., 2025): the strongest baseline here.

## TODO

- [ ] Check whether the Table 2 asset sets overlap the 418 training objects once code is released
- [ ] Compare with [[grasps-to-dexterity]]: same Dexonomy grasps, used as RL resets vs as VLA pretraining data
