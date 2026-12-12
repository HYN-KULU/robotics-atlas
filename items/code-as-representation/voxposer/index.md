---
type: paper
title: "VoxPoser: Composable 3D Value Maps for Robotic Manipulation with Language Models"
short: VoxPoser
authors: [Wenlong Huang, Chen Wang, Ruohan Zhang, Yunzhu Li, Jiajun Wu, Li Fei-Fei]
year: 2023
venue: CoRL
arxiv: https://arxiv.org/abs/2307.05973
website: https://voxposer.github.io/
code: https://github.com/huangwl18/VoxPoser
categories: [code-as-representation, agentic-robotics]
keywords: [code as policies, value maps, affordance, model predictive control, motion planning, open-vocabulary detection, LLM planning, zero-shot, dynamics learning, tabletop manipulation]
tldr: GPT-4 writes Code-as-Policies-style Python that calls an open-vocabulary perception stack (OWL-ViT, SAM, XMem) and NumPy to paint 3D voxel value maps (affordance, avoidance, rotation, velocity, gripper); a greedy planner inside a 5 Hz MPC loop turns them into 6-DoF end-effector trajectories with no training. On a real Franka it succeeds in 88% of trials (70% with disturbances) on 5 tasks vs 24% / 0% for an LLM-plus-primitives baseline, and in simulation it keeps 58.8–77.5% on unseen instructions where a learned costmap drops to 0%.
status: to-read
tier: B
tier_why: "Historical: LLM output as an objective (value maps) rather than an action"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/fig2-method.webp
related:
  - id: code-as-policies
    note: Direct predecessor (Wenlong Huang co-author). VoxPoser keeps the LMP prompting structure but makes the code output a planning objective instead of primitive calls; a CaP variant is its main baseline
  - id: codeact
    note: Both use generated Python as the interface to tools, but VoxPoser's code is written once per sub-task and cached, while CodeAct loops on execution feedback
  - id: rax
    note: 2026 descendant that drops hand-designed primitives as VoxPoser wanted, but by having a coding agent write its own perception and IK code, not value maps
  - id: fast-rua
    note: Its harness's `find`/`measure` 3D perception tools play the role of VoxPoser's detect + point-cloud stack; actions are imperative `goto` calls rather than cost maps
  - id: aspire
    note: Fixed perception + motion-planning API (SAM3, cuRobo) called from agent-written code; motion planning is again a tool, but goals are poses, not value maps
  - id: code-as-world
    note: Same family of "LLM code as an intermediate representation grounded by perception"; there the code describes a simulator world rather than a cost field
---

## Summary

### The problem

LLM-for-robot systems in 2022–23 (SayCan, [[code-as-policies]]) could reason and plan. Physical interaction still went through a **library of pre-defined motion primitives** (pick, place, push), which the authors call "a major bottleneck".

Asking an LLM for raw control actions in text is impractical. VoxPoser asks whether LLM knowledge can reach the trajectory level without new primitives or robot data.

### The idea

LLMs are good at saying *where* to go and *what to avoid* ("grasp the top handle, stay away from the vase"). So GPT-4 writes Python that calls perception APIs and NumPy to fill **3D voxel value maps** in the robot's observation space:

| Map | Role |
|---|---|
| Affordance | Attracts the entity of interest |
| Avoidance | Repels it |
| Rotation | Target end-effector orientation per location |
| Velocity | Speed scale per location |
| Gripper | Open / close per location |

- The maps become the objective of a motion planner.
- Planning runs in **model predictive control**, re-planning at 5 Hz from fresh observations.
- That is why the robot recovers when objects move or a drawer is pulled back open.
- The "entity of interest" can be the gripper or an object/part. For objects, a dynamics model finds the robot action.
- Nothing is trained, neither the LLM nor the VLM.

### Extra contribution

The zero-shot trajectories can serve as an **exploration prior** for learning a dynamics model on contact-rich tasks (doors, windows, fridges). Learning then finishes in minutes instead of timing out at 12 hours.

![VoxPoser overview](figs/fig1-overview.webp)
*Paper Fig. 1*

## Method

{{viz: viz/pipeline.html height=560 caption="The LMP stack and planning loop (clickable), plus an illustrative toy of how affordance and avoidance maps combine under greedy search (drawn by Claude)"}}

### LMP structure (from Code as Policies)

The paper says: "We follow prompting structure by Liang et al."

| LMP | Job |
|---|---|
| `planner` | Instruction → sub-tasks (real world only) |
| `composer` | Picks the entity, calls one map LMP per map type with a language argument |
| Map LMPs (×5) | Write NumPy code that fills one value map |
| `parse_query_obj` | Perception |

- Each LMP has 5–20 examples.
- The model is GPT-4.
- All prompts are released on the project page.

From the released real-world composer prompt:

```python
# Query: move the gripper behind the bowl, and slow down when near the bowl.
movable = parse_query_obj('gripper')
affordance_map = get_affordance_map('a point 15cm behind the bowl')
avoidance_map = get_avoidance_map('10cm near the bowl')
velocity_map = get_velocity_map('slow down when near the bowl')
execute(movable, affordance_map=affordance_map, avoidance_map=avoidance_map, velocity_map=velocity_map)
```

### Perception

1. OWL-ViT finds a bounding box for the object or part name.
2. Segment Anything turns it into a mask.
3. XMem tracks the mask over time.
4. The mask and RGB-D give a point cloud.

`detect` returns center, occupancy grid and mean normal per instance. The real setup has two Azure Kinects.

### Value maps

- Shape (100, 100, 100, k); k = 1 for costs, k = 4 for rotation.
- LLM output is often a single voxel, so maps are densified.
- Affordance maps get a Euclidean distance transform.
- Avoidance maps get a Gaussian filter.

### Planner

- Only affordance and avoidance maps enter the search.
- Cost = negative of the weighted sum of the normalized maps, weights 2 and 1.
- Greedy search finds collision-free end-effector positions.
- Rotation, velocity and gripper maps are looked up along the path.
- Execute the first waypoint, then re-plan at 5 Hz.
- The LLM's code is **cached** per sub-task, so the LLM is not in the 5 Hz loop (footnote 3).

### Dynamics

- Gripper-entity tasks: known robot dynamics, scene assumed static between re-plans.
- Object-entity tasks: only a heuristic **planar-push** model (translate the point cloud along the push direction).
- That model is optimized by random-shooting MPC and executed by "a pre-defined pushing primitive".

### Online dynamics learning (Sec. 3.4)

- Sample actions near the zero-shot trajectory (Gaussian noise on waypoints), not over the full action space.
- Train an MLP dynamics model on the collected transitions.

![Method](figs/fig2-method.webp)
*Paper Fig. 2: LLM code calls the VLM to build affordance and constraint maps (a), which drive motion planning (b)*

## Key Results

{{viz: viz/results.html height=560 caption="Real-world success with and without disturbances, simulated generalization by category and per task, and dynamics learning with the zero-shot prior (redrawn by Claude from Paper Tables 1–4; hoverable, with table views)"}}

### Real world (Table 1)

| Setting | VoxPoser | LLM + Prim. |
|---|---|---|
| 5 tasks × 10 trials, static | **88.0%** | 24.0% |
| Same, with disturbances | **70.0%** | 0.0% |

- Robot: Franka with an operational-space impedance controller.
- Disturbances: random forces, moved objects, reverted progress.
- "LLM + Prim." is a Code-as-Policies variant with move_to_pos, rotate_by_quat, set_vel, open_gripper, close_gripper.
- Pick-and-place is deliberately excluded from the baseline.

### Simulated generalization (Table 2)

| Split · category | VoxPoser | LLM + Prim. | U-Net + MP |
|---|---|---|---|
| Seen instr + seen attr · Object Int. | **64.0** | 41.0 | 21.0 |
| Seen instr + seen attr · Composition | **77.5** | 43.8 | 53.8 |
| Seen instr + unseen attr · Object Int. | **60.0** | 46.0 | 3.0 |
| Seen instr + unseen attr · Composition | **58.8** | 25.0 | 3.8 |
| Unseen instr + unseen attr · Object Int. | **65.0** | 17.5 | 0.0 |
| Unseen instr + unseen attr · Composition | **76.7** | 25.0 | 0.0 |

- SAPIEN Franka, 13 templated tasks, 2,766 unique instructions.
- 20 episodes per task.
- "U-Net + MP" follows Sharma et al.: a learned RGB-D → costmap model.

Per-task Table 4 shows VoxPoser is not best everywhere:

| Task | VoxPoser (SA / UA) | LLM + Prim. (SA / UA) |
|---|---|---|
| grasp the [obj] from the table at [velocity] | 65 / 40 | **75 / 70** |
| drop the [obj] to the [pos] | 60 / 100 | 60 / 100 |
| move to the [pos] while staying at least [dist]cm from the [obj] | **85 / 90** | 15 / 20 |
| move to the [pos] while moving at [velocity] when within [dist]cm from the obj | **100 / 95** | 10 / 0 |

VoxPoser's biggest wins are on constraint-style tasks.

> [!question] Table 2 vs Table 4 don't line up
> Table 2 splits by instruction (SI/UI) and category. Table 4 gives only SA/UA columns for 13 tasks and never says which tasks are "unseen instructions" or which category each belongs to. So the Table 2 cells can't be recomputed from Table 4, and I can't verify the headline generalization numbers without the code's task split.

### Dynamics learning (Table 3)

| Task | Zero-shot | No prior | With zero-shot prior |
|---|---|---|---|
| Door | 6.7% | 58.3%, TLE | **88.3%** in 142.3 s |
| Window | 3.3% | 36.7%, TLE | **80.0%** in 137.0 s |
| Fridge | 18.3% | 70.0%, TLE | **91.7%** in 71.0 s |

*3 seeds. TLE = exceeded the 12-hour limit.*

> [!question] "No prior" success with a TLE time
> The text says exploring without the prior "all exceed the maximum 12-hour limit", yet Table 3 gives success rates for those runs. It's not stated whether they are measured at the cutoff. The "w/ prior" times are described as "less than 3 minutes of online interactions", so time seems to mean interaction time, not wall clock.

![Value maps and rollouts](figs/fig3-value-maps.webp)
*Paper Fig. 3: composed value maps and real rollouts; top row has an object or part as the entity of interest, bottom rows the end-effector*

{{video: https://voxposer.github.io/media/videos/teaser.mp4 caption="Project page teaser"}}

### Error breakdown (Sec. 4.4)

- Measured in simulation, where ground-truth perception and dynamics are available.
- VoxPoser has the smallest "specification error" (wrong maps or parameters) of the three methods.
- Its remaining errors split between perception and dynamics.
- Per the authors, in the real world "most errors are from perception".
- The detector is sensitive to initial object poses and weak on object parts.

![Error breakdown](figs/fig4-error-breakdown.webp)
*Paper Fig. 4: error breakdown by component in simulation*

### Emergent behaviors (Appendix A.2, demos only)

- "I am left-handed": moves the fork to the other side of the bowl.
- "You're off by 1cm": adjusts a precise placement.
- "Open the drawer precisely by half": opens fully, records the displacement, closes to the midpoint.
- "Which block is heavier?": pushes both off a ramp. The authors note the LLM's physics is wrong for a frictionless world.

## Limitations (per the authors)

- Relies on external perception modules, which limits holistic visual reasoning and fine-grained geometry.
- Contact-rich tasks still need a general-purpose dynamics model to generalize.
- The planner considers only end-effector trajectories; whole-arm planning would likely be better.
- Manual prompt engineering is required.

## Claude's Take

> [!claude] VoxPoser moved the LLM's output from "action" to "objective", and the 2026 agents moved it back
> CaP's code *calls* actions. VoxPoser's code *specifies a cost field*, and a planner picks the actions. That is why disturbance recovery works: the map is re-evaluated against fresh perception at 5 Hz without asking the LLM again.
>
> None of the library's 2026 descendants uses value maps:
> - [[rax]] drops hand-designed primitives (VoxPoser's goal) by having a coding agent write its own perception and IK code.
> - [[fast-rua]] uses imperative `goto` / `measure` tool calls.
> - [[aspire]] calls a motion planner with poses.
>
> Precision came instead from better perception tools plus **execution feedback loops**, which VoxPoser lacks at the LLM level.

> [!claude] The baseline is a weakened Code as Policies
> - "LLM + Prim." gets only move/rotate/velocity/gripper primitives; pick-and-place is excluded.
> - So the 88% vs 24% real-world gap is not VoxPoser vs [[code-as-policies]] as published.
> - The baseline has no re-planning, so its 0% under disturbances is partly by construction.
> - In sim, the baseline still ties or beats VoxPoser on grasp and drop tasks.
> - The convincing wins are cost-shaped tasks: "stay at least X cm from", "slow down near".

> [!claude] "No primitives" holds for the gripper, not for objects
> In Fig. 3, "sweep the paper trash" and "push close the top drawer" are the cases where the entity is an object or part. For those, VoxPoser falls back to a heuristic planar-push model and "a pre-defined pushing primitive".
>
> The learned-dynamics experiment is per-task, in simulation, on three articulated objects. So the open-set claim holds for free-space end-effector motion with gripper toggles, not for contact-rich manipulation.

> [!claude] Small real-world evaluation, and the loop is perception-only
> - Five tasks × 10 trials per condition, on one setup.
> - Under disturbances, "Set Up Table" is 7/10 and "Open Bottle" 5/10.
> - The LLM's code is cached per sub-task, so the loop can absorb a moved object but cannot change its mind about the task.
> - Observing outcomes and rewriting code ([[codeact]], [[aspire]], [[rax]]) is exactly what is missing here.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Predecessors**: [[code-as-policies]]; Sharma et al., "Correcting robot plans with natural language feedback" (the U-Net costmap baseline); Inner Monologue; SayCan
- **Concurrent LLM-to-reward work cited**: Yu et al., "Language to rewards for robotic skill synthesis" (MuJoCo MPC)
- **Follow-ups**: ReKep (relational keypoint constraints, same first author); [[codeact]]
- **2026 descendants in the library**: [[rax]]; [[aspire]]; [[fast-rua]]

## TODO

- [ ] Check the released RLBench code for the sim task split behind Table 2 (which tasks are unseen instructions, which category each belongs to)
- [ ] Read ReKep to see how the same group replaced voxel value maps with keypoint constraints
