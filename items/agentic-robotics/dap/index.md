---
type: paper
title: "Dataset as Policy: Generalizing Dexterity through Agentic Composition"
short: DaP
authors: [Jingliang Li, Daoyuan Zhu, Jindou Jia, Jiahua Dong, Tuo An, Yuxuan Hu, Yuman Gao, Jianfei Yang]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2612.14378
website: https://jingliangli.com/DaP/
code:
categories: [agentic-robotics, dexterous-manipulation, code-as-representation]
keywords: [coding agent, code as policies, dexterous hand, tactile sensing, skill library, teleoperation, bimanual manipulation, data generation, agent memory, pi0.5]
tldr: Cuts Sharpa's public 300 h SharpaDex teleop dataset (28,993 demos, 59 tasks) at fingertip-contact changes into 211,647 "contact snippets", links them into a graph by compatible hand states, and lets a Claude Opus 5.5 coding agent plan a path per hand, fit each snippet to the object with stereo + touch, and code only the gaps. On a two-arm, two-22-DoF-hand Sharpa robot it succeeds in 40/50 real trials (80%) vs 18% for RAX (same agent, no snippets) and 0% for π0.5 fine-tuned on all of SharpaDex; 50 of its own runs teach π0.5 a new task (9/10).
status: to-read
tier: A
tier_why: "Contact snippets + graph search lets an agent compose dexterous behavior from teleop data; the contact-frame trick is new"
idea: agent-as-engineer
added: 2026-12-10
reviewed: 2026-12-10
cover: figs/fig1-overview.webp
related:
  - id: rax
    note: The main baseline and the clean ablation. Same Claude Opus 5.5 agent and robot interface, but RAX must explore finger motion itself; it scores 0 on every task needing coordinated finger contact
  - id: touchwam
    note: Same SharpaDex data (296 h there, 300 h here) used the opposite way. TouchWAM trains a tactile world action model on it; DaP keeps it as a retrievable motion library and trains nothing
  - id: t-rex
    note: Two 22-DoF Sharpa Wave hands with fingertip touch learned end to end as a VLA (cited); DaP argues such policies stay tied to the demonstrated objects and tasks
  - id: string
    note: Also a coding agent doing real dexterous tasks without policy training, but STRING rehearses one human demo in its own simulator, while DaP retrieves real teleop snippets
  - id: aspire
    note: Coding agent + growing library of verified skills (cited). ASPIRE's library is code for a gripper; DaP's library is recorded finger trajectories it does not write
  - id: embodied-turing-machines
    note: Another "agent writes the program, no learned policy at run time" system; ETM writes everything as code, DaP refuses to code finger contact
  - id: cleo
    note: Shares the data-engine ending (agent-produced runs train a fast π0.5). Cléo generates them in simulation; DaP on the real robot from snippets
  - id: dex-x
    note: Another Sharpa-hand route to new dexterous tasks without new teleop. DEX-X tracks human-video motion with RL in sim; DaP reuses teleop motion directly
  - id: force-modulated-dexterity
    note: Same 22-DoF Sharpa Wave hand; FOMO-Dex improves the teleop demos themselves with force control, DaP reuses existing demos
  - id: code-as-policies
    note: The paradigm DaP extends (cited); classic CaP only commands gripper-level primitives
  - id: cap-x
    note: Cited as the code-as-policy benchmark framework; its gripper-only coding agents are DaP's argument for why dexterous CaP from scratch fails
  - id: unexpected-robot-policy
    note: Cited for "the top-ranked model passes only 4% of RoboDojo precision trials", DaP's motivation that agents cannot explore contact from scratch
  - id: roboagentlab
    note: Corresponding author Jianfei Yang co-leads RoboAgentLab; in its taxonomy DaP is an Actor that writes code with supplied perception, plus an Infrastructure role as a data engine (Claude's placement)
---

## Summary

**Problem.** Dexterous VLAs reproduce the finger motion of their demos but stay tied to the demonstrated objects, scenes and tasks. Coding agents generalize to new instructions, but writing 22-DoF contact-rich finger motion from scratch is a search they lose.

**Core idea.** Treat a teleop dataset as a **library of finger motions**, not as training data. The coding agent never writes finger contact. It:

- **retrieves** a recorded contact snippet,
- **fits** it to the object in front of it (stereo vision, then fingertip touch),
- **chains** snippets from different demos where hand states match,
- **codes** only what no snippet covers (e.g. stirring, moving between snippets).

**What they show** (real robot, 10 trials per case):

| Test | DaP | RAX (same agent, no snippets) | π0.5 (fine-tuned on SharpaDex) |
|---|---|---|---|
| Cap unscrewing, 3 unseen bottles | 9 / 4 / 9 | 0 / 0 / 0 | 0 / 0 / 0 |
| Pick & place under flashing light | 10 | 9 | 0 |
| New 8-stage salt task | 8 | 0 | 0 |
| **All 50 trials** | **80%** | 18% | 0% |

Plus a **data engine**: 50 DaP runs on a new task fine-tune π0.5 to 9/10, and the fine-tuned model is faster than DaP.

![Paper Fig. 1: SharpaDex (left) becomes contact snippets; DaP vs imitation learning and code as policy (center); real-robot runs (right)](figs/fig1-overview.webp)

*Paper Fig. 1.*

{{video: https://jingliangli.com/DaP/assets/video/salt.mp4 caption="The eight-stage salt task, absent from the dataset (project page, sped up)"}}

## Method

{{viz: viz/pipeline.html height=720 caption="Click each stage; second tab steps through how the salt task is assembled (drawn by Claude)"}}

![Paper Fig. 2: (A) offline snippet extraction and graph, (B) online visual and tactile adaptation, (C) agentic composition with retrieval, coding, memory, recovery](figs/fig2-method.webp)

*Paper Fig. 2.*

### 1. Cut demos at contact changes

- Per hand, a snippet boundary is where total fingertip force crosses **1 N** (rising or falling).
- Three types: **grasp** (empty → holding), **manipulation** (holding, object moves), **release** (holding → empty). Subtask annotations split the manipulation phase.
- The **approach** before a grasp is discarded and re-planned at run time, since it depends on where the object stood.
- Each snippet stores wrist pose, 22 joint commands and 5 fingertip normal forces over time.

| SharpaDex v1.0 | |
|---|---|
| Hours / demos / tasks | 300 / 28,993 / 59 |
| Grasp / manipulation / release snippets | 56,904 / 99,320 / 55,423 |
| **Total snippets** | **211,647** |

### 2. Link snippets into a graph

- **Hand state** = empty, or (object class, set of fingertips in contact). A three-finger spoon grasp goes ∅ → (spoon, {1,2,3}).
- Two states are **compatible** if both are empty or both hold the **same object class**; the fingertip sets may differ.
- Edge from snippet *i* to *j* if they are the same hand and *i*'s end state is compatible with *j*'s start state. A path can therefore splice demos from different tasks.

### 3. Fit a snippet to a new object: vision, then touch

- **Contact frame**: origin at the centroid of the touching fingertips, x from the thumb toward the other fingertips, z along the palm normal. The wrist trajectory is stored in this frame.
- **Vision**: stereo point cloud → fit a simple shape → object frame. The **agent chooses where on the shape** the contact goes (e.g. the cap rim). Wrist command = object pose × chosen placement × recorded wrist-in-contact-frame motion.
- **Touch**: each finger scales its recorded closing by a factor α. Bisection on α first puts each pad slightly inside the fitted shape (more closing on a smaller part). Then α rises in bounded steps until every contact finger reaches a minimum force and the forces balance; the tactile deformation map checks the contact is square.
- Failure → retry at a new placement → if it fails again, the call goes back to the agent.

### 4. The agent composes the program

- **Plan**: one graph path per hand from the instruction and scene images; each node = action + object class + placement.
- **Retrieve**: grasps ranked by how close the grasped part's size is to the demo's; manipulation and release by adjacency to that grasp in its demo.
- **Code**: collision-checked arm motion between nodes, plus motions the dataset lacks. Finger contact comes **only** from snippets.
- **Recover**: a failed call returns with cause, forces and images; the agent swaps a snippet, rewrites code or adds a recovery motion, then resumes.
- **Memory**: what worked is stored **per object**, not per task. Fully verified runs are saved in SharpaDex format and re-segmented into new snippets.

## Key Results

{{viz: viz/results.html height=500 caption="Real-robot success vs baselines, the data engine, and snippet counts (drawn by Claude)"}}

![Paper Fig. 4: (A) unseen bottles and flashing light, (B) salt task with the source of each stage, (C) data engine, (D) success rates](figs/fig4-real-robot.webp)

*Paper Fig. 4.*

**Setup.** Sharpa North: two 7-DoF arms, 7-DoF torso, two 22-DoF SharpaWave hands, a vision-based tactile sensor per fingertip (6-axis wrench, 30 Hz), head stereo + two wrist cameras. SharpaDex was recorded on another robot of the same model, with a different table, background, lighting, mounting and camera placement.

### Unseen objects and scenes (H1)

- **Cap unscrewing** on three bottles not in the dataset, from snippets of "Unscrew bottle cap": **9, 4, 9 of 10**. The left hand holds, the right pinches, twists, and must release before rotating back; the program checks fingertip forces before that return. Bottle 2 (glass, narrow neck) is hardest.
- **Pick & place under flashing colored light**, from snippets of three tasks (fruit in basket, stack blocks, ball in box): **10 of 10**.

{{video: https://jingliangli.com/DaP/assets/video/bottle-2.mp4 caption="Cap unscrewing on bottle 2, the hardest case at 4/10 (project page, sped up)"}}

### New long-horizon task (H2)

The salt task has eight stages and is not in the dataset. **8 of 10** trials complete all eight.

| Stage | Source |
|---|---|
| 1 Grasp spoon · 2 Scoop · 3 Pour | "Transfer salt between cups with spoon" |
| 4 Stir | agent code |
| 5 Grasp towel · 6 Wipe | "Clean knife with cloth" (applied to the spoon) |
| 7 Separate · 8 Return | agent code |

### Baselines (H3)

- **π0.5**, fine-tuned on all 59 SharpaDex tasks: **0 of 50**. The test objects, scene and salt task all lie outside its demos.
- **RAX** (same LLM and interface, no snippets): 9/10 on pick & place, **0** on cap unscrewing and the salt task.
- Overall **80% vs 18% vs 0%**. Since only the snippets differ between DaP and RAX, the authors attribute the gap to them.

### Data engine (H4)

- New task: apple into the upper bowl, lemon into the lower bowl. DaP: **10/10**.
- 50 verified DaP runs, with the agent's reasoning pauses cut out, fine-tune π0.5 → **9/10**, and it finishes faster than DaP (no times given).

{{video: https://jingliangli.com/DaP/assets/video/fruit-pi05.mp4 caption="π0.5 fine-tuned only on DaP's own runs (project page)"}}

## Limitations (per the authors)

The paper has no limitations section. What it states along the way:

- The experiments are framed as **"preliminary evidence"** for the four hypotheses.
- Snippets only cover what SharpaDex contains; motions it lacks (stirring, approach paths) are planned or coded by the agent.
- The agent's reasoning pauses make DaP slower than a trained policy, which is the motivation for distilling it into π0.5.

## Claude's Take

> [!claude] The real result is "contact becomes possible", not "80 vs 18"
> RAX's 18% is entirely pick & place (9/10), where a grasp and a release are enough. On the four contact-heavy cases both baselines score exactly 0. So the snippets don't raise a success rate, they turn "cannot do this at all" into 40–90%. That is a stronger claim, but it rests on 10 trials per case and one robot.

> [!claude] The π0.5 comparison measures something else
> π0.5 is run zero-shot on objects, a scene and a task it never saw. DaP and RAX first **generate and refine their programs on the robot** before the 10 evaluation trials. That is real-world test-time adaptation, and its budget is not reported. π0.5's 0% shows that fine-tuning on SharpaDex does not transfer, not that DaP is 80 points better under equal effort.

> [!claude] "Unseen" is narrower than it sounds
> Retrieval needs the **same object class** as a demo. The new bottles reuse "Unscrew bottle cap"; the salt task reuses spoon and cloth snippets and codes only wrist-level motion (stir, separate, return). Every finger contact in the paper has a same-class source in SharpaDex. The open question is what happens with an object class the 59 tasks never touched, where no snippet can be retrieved.

> [!claude] The cleverest part is the contact frame plus per-finger α
> Storing wrist motion relative to the fingertip-contact centroid makes a recorded grasp portable to a new object with one placement choice, and scaling each finger's closing until force appears makes it portable to a new size. These two tricks, not the LLM, are what let a 1-object-class demo transfer. They are also where Bottle 2 (narrow glass neck, 4/10) likely breaks.

> [!claude] The data engine closes the loop with Cléo-style distillation
> Like [[cleo]], the agent is the slow teacher and π0.5 the fast student. Here the teacher works on the real robot with no simulator. With 9/10 after 50 runs, the student is nearly as reliable as the teacher, but the task is a simple two-object placement DaP already solves 10/10. Whether the student can exceed a teacher that sometimes fails is untested.

> [!question] How much on-robot refinement happens before evaluation?
> Sec. 3.1 says DaP and RAX "generate and refine their task programs on the robot" before the trials, with no number of attempts, time or failures reported. This matters for both the RAX comparison (equal budget?) and the "without new demonstrations" framing.

> [!question] How fast is the distilled π0.5?
> The paper says the fine-tuned model completes the fruit task "faster than DaP" but gives no durations for either.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- SharpaDex v1.0 dataset: https://huggingface.co/datasets/Sharpa-Robotics/SharpaDex-v1.0
- EmbodiedSWE: coding agents for long-horizon dexterous robotics (arXiv 2609.27308)
- MAESTRO: orchestrating robotics modules with coding agents (CoRL 2026)
- Encore: few-shot agentic discovery of manipulation strategies (arXiv 2609.37359)
- SkillMimicGen / DexMimicGen: the segment-and-retarget data generation DaP's contact frame builds on

## TODO

- [ ] Check whether SharpaDex's 59 tasks cover enough object classes for DaP to handle a truly new class, or whether class matching is the real bottleneck
- [ ] Compare DaP's per-object memory with RAX's compiled programs and ASPIRE's skill library
