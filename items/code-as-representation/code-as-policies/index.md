---
type: paper
title: "Code as Policies: Language Model Programs for Embodied Control"
short: Code as Policies
authors: [Jacky Liang, Wenlong Huang, Fei Xia, Peng Xu, Karol Hausman, Brian Ichter, Pete Florence, Andy Zeng]
year: 2023
venue: ICRA
arxiv: https://arxiv.org/abs/2209.07753
website: https://code-as-policies.github.io/
code: https://github.com/google-research/google-research/tree/master/code_as_policies
categories: [code-as-representation, agentic-robotics]
keywords: [code as policies, language model programs, few-shot prompting, hierarchical code generation, LLM planning, open-vocabulary detection, spatial reasoning, tabletop manipulation, HumanEval, tool use]
tldr: Few-shot prompts a code LLM (Codex code-davinci-002) to turn language commands into Python that calls perception APIs (open-vocabulary detectors), control primitives and NumPy/Shapely, with undefined helper functions written recursively on demand ("hierarchical code-gen"). In a simulated blocks-and-bowls benchmark it keeps 80.0% / 62.0% on unseen long-horizon / spatial-geometric tasks where a 30k-demo CLIPort drops to ≈0, code beats chain-of-thought on spatial reasoning (98% vs 58%), and hierarchical generation reaches 39.8% pass@1 on HumanEval; real robots are shown only as demos.
status: to-read
tier: B
tier_why: "The 2022 ancestor of every harness here; you know the idea already"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: voxposer
    note: Same group's follow-up (Wenlong Huang co-author). Keeps LLM-written code calling perception, but the code composes 3D value maps for a motion planner instead of calling pick-and-place primitives
  - id: codeact
    note: The general-agent version of the idea, plus the piece CaP lacked, multi-turn execution feedback. CaP is a one-shot program; CodeAct is a loop
  - id: aspire
    note: 2026 descendant. Same "LLM writes Python against a perception + planning API" core, plus per-primitive execution traces, debugging, evolutionary search and a skill library
  - id: rax
    note: 2026 descendant. A coding agent explores with tool calls and compiles a standalone program; no hand-designed action primitives, unlike CaP's put_first_on_second
  - id: fast-rua
    note: 2026 descendant on the model side. A CodeAct-style Python harness with 3D perception and motion tools, used by a post-trained open model one short code block per turn
  - id: enpire
    note: Lists code-as-policy among the policy classes its coding agents may choose; its reset skills are CaP-X-style procedural code
  - id: cleo
    note: Argues against code-as-policy agents as run-time controllers (latency) and uses the agent to build a fast learned policy instead
  - id: agentic-robotics-behind-schedule
    note: The essay lists Code as Policies among the pre-GPT-4 LLM-for-robots work and treats code-as-policy as an older, related trend
  - id: code-as-world
    note: Same "code as representation" idea pointed at the world (simulator scenes) rather than the policy
---

## Summary

### The problem

In 2022, LLMs drove robots mainly as **planners** (SayCan, Inner Monologue, Socratic Models). They output a sequence of named skills, and each skill had to exist already as a trained policy.

The paper's example is "move the coke can a bit to the right". A planner emits "2. Move a bit right", which presupposes a skill for "a bit right". Every new kind of grounding (feedback conditions, "faster", spatial relations) needs new data and retraining.

### The idea

Let a code-completion LLM write the **policy code** itself. Given a few examples of instruction comments followed by Python, Codex writes new programs that:

- call **perception APIs** (open-vocabulary detectors MDETR / ViLD give positions, boxes, colors),
- set the parameters of **control primitives** (`put_first_on_second`, `goto_pos`, `draw`, `set_velocity`),
- use **control flow**, e.g. `while not detect_object("apple"): ...`,
- use **third-party libraries** (NumPy, Shapely) for spatial arithmetic,
- call **other LMPs** with natural-language arguments, e.g. `parse_obj('the left most block')`,
- call functions that don't exist yet, which another LMP then writes (**hierarchical code-gen**).

The authors call these generated programs **language model programs (LMPs)**. Nothing is trained: everything is few-shot prompting of `code-davinci-002` at temperature 0.

### Contributions (per the paper)

| Contribution | Headline |
|---|---|
| Code-as-policies formulation | Demos on a UR5e (tabletop, whiteboard) and an Everyday Robots mobile manipulator |
| Hierarchical code generation | 39.8% pass@1 on HumanEval |
| RoboCodeGen benchmark | 37 robotics-themed function-writing problems |
| Analyses | Generalization types and model scale |

![Code as Policies overview](figs/fig1-overview.webp)
*Paper Fig. 1: a command becomes policy code that calls perception and control APIs; `is_empty` and `stack_objects` are generated on demand*

## Method

{{viz: viz/pipeline.html height=640 caption="The LMP stack, a step-through of hierarchical code generation, and what 2026 coding agents changed (drawn by Claude, clickable)"}}

### Prompts

Each prompt has two parts:

- **Hints**: import lines naming the available APIs, e.g. `from utils import get_pos, put_first_on_second`.
- **Examples**: instruction comments, each followed by solution code.

A "session" is kept by appending each new instruction and response to the prompt. That is how "undo the last action" works.

### A stack of LMPs per domain

The real tabletop domain uses five LMPs:

| LMP | Job |
|---|---|
| `tabletop_ui` | High level: parse the command, call APIs and other LMPs |
| `parse_obj_name` | Description → object names |
| `parse_position` | Description → 2D position |
| `parse_question` | Answer questions about the scene |
| `fgen` | Write undefined functions |

Splitting into several prompts lets each carry more examples within the context limit. All prompts are on the project page.

### Hierarchical code generation

1. Parse the generated code's AST.
2. Find calls to functions that are not in scope.
3. Ask `fgen` to write each one from a `# define function: name(args).` comment.
4. Add it to scope and repeat on the new body, depth-first.

The authors frame verbose names plus hierarchical functions as "a variant of chain of thought prompting via functional programming".

### Execution

- A minimal safety check rejects `import`, names starting with `__`, and `exec` / `eval`.
- Python `exec` runs the code with all APIs in globals and an empty locals dict.
- New variables and functions collect in locals and persist for the session.
- **There is no retry or repair loop.** Appendix A says LLM code-editing "yielded inconsistent results", so it was not used.

### Grounding lives in the APIs

- Real robots: MDETR (tabletop, whiteboard) or ViLD (mobile) detections, deprojected with a registered depth camera.
- Picking: a scripted top-down suction primitive taking a 2D position.
- Simulation: a scripted object detector.

### Prompt engineering (Appendix A)

- Examples must be bug-free.
- Types must be used consistently across examples.
- Informal type hints in names help (`pts_np`, `get_bbox_xyxy`).
- Use `from utils import f`, not `import f`.

![Domains](figs/fig2-domains.webp)
*Paper Fig. 2: tabletop manipulation (a, b), whiteboard drawing (c), and mobile manipulation in a kitchen (d)*

{{video: https://code-as-policies.github.io/videos/tasks.mp4 caption="Project page: task montage across domains"}}

## Key Results

{{viz: viz/results.html height=560 caption="Simulated tabletop benchmark, code vs natural-language reasoning, and hierarchical code-gen (redrawn by Claude from Paper Tables I, III–VI; hoverable, with table views)"}}

### Simulated tabletop (the only success rates)

| Split · family | CaP | NL Planner | CLIPort (oracle termination) |
|---|---|---|---|
| Seen attributes, seen instructions · Long-Horizon | **97.2** | 86.4 | 78.8 |
| Seen · Spatial-Geometric | 89.3 | N/A | **97.3** |
| Unseen attributes · Long-Horizon | **97.6** | 88.0 | 36.8 |
| Unseen attributes · Spatial-Geometric | **73.3** | N/A | 0.0 |
| Unseen attributes + instructions · Long-Horizon | **80.0** | 64.0 | 0.0 |
| Unseen attributes + instructions · Spatial-Geometric | **62.0** | N/A | 1.3 |

*Paper Tables III and VI, success %.*

Setup:

- UR5e + Robotiq gripper, 10 colored blocks and 10 bowls.
- 14 instruction templates, 50 trials per task.
- CLIPort is trained on 30k demonstrations.
- CaP and the NL planner get one example rollout per seen task in the prompt.

Where CaP loses:

- CLIPort is better on seen spatial-geometric tasks (97.3 vs 89.3).
- On unseen "put the blocks in the bowls with mismatched colors", the NL planner gets 92% and CaP 60%.
- On "place `<obj1>` `<magnitude>` to the `<direction>` of `<bowl>`", CaP gets only 38% (Table VI).

> [!question] CLIPort's unseen-unseen spatial-geometric score: 0.01 or 1.3?
> Table III lists CLIPort at **0.01** for UA/UI Spatial-Geometric. Table VI's "CLIPort (oracle termination)" total for the same cell is **1.3** (one task at 4%). All other Table III CLIPort cells match the oracle-termination column, so 0.01 looks like a typo, but the paper doesn't say. Either way it is ≈0.

### Code vs natural-language reasoning (Appendix C)

| Task | Vanilla | Chain of Thought | Code (LMP) |
|---|---|---|---|
| Object selection (28 questions) | 39 | 68 | **96** |
| Position selection (23 questions, within 1 cm) | 30 | 48 | **100** |
| Total | 35 | 58 | **98** |

*Paper Table IV, mean %.*

### Hierarchical code generation

| Benchmark | Model | Flat | Hierarchical |
|---|---|---|---|
| RoboCodeGen (37 problems) | GPT-3 6.7B | 3 | 5 |
| | InstructGPT 175B | 68 | 84 |
| | Codex cushman | 54 | 57 |
| | Codex davinci | 81 | **95** |
| HumanEval pass@1, code-davinci-002 | no prompt / flat prompt | 34.9 / 36.6 | **39.8** |

*Paper Tables I and V. Prior reported HumanEval pass@1: code-davinci-001 and PaLM Coder, 36.0.*

- Gains are large for the two davinci-class models and small for the smaller ones.
- In Fig. 4 the biggest hierarchical gain is on **Productivity** (longer or deeper code than the examples).
- For code-cushman, hierarchy actually lowers Substitutivity and Localism.

![Generalization breakdown](figs/fig4-generalization.webp)
*Paper Fig. 4: RoboCodeGen success by generalization type for flat (top) and hierarchical (middle) generation, and the difference (bottom)*

### Real robots

Whiteboard drawing, three tabletop scenes and mobile navigation/manipulation are shown as instruction sequences and videos with **no success rates**. Section IV says quantitative evaluation is "limited to a constrained set of simulated tasks".

## What CaP cannot do

- **No outcome feedback.** The code can loop over perception (`while ... get_pos(...)`), but the LLM never sees what its program did. Wrong code is never repaired.
- **The primitives cap the policy.** Tabletop control is one top-down suction pick-and-place at a 2D point: no orientation, no grasp choice, no contact.
- **Few knobs.** Per the authors, only "a handful of named primitive parameters can be adjusted without over-saturating the prompts".
- **Toy-level controllers.** Appendix F shows LLM-written CartPole PD and end-effector impedance controllers in PyBullet. They have no Coriolis/gravity compensation and untuned unit gains.
- **No gain tuning.** The authors say harder control "may require actually tuning the gains based on execution feedback, something our method does not support".

## Limitations (per the authors)

- Limited by what perception APIs can describe (nothing can tell whether a trajectory is "bumpy").
- Limited by which control primitives exist.
- Struggles with commands much longer, more complex or more abstract than the examples ("build a house with the blocks").
- Assumes every instruction is feasible.
- Can't know in advance whether a response is correct.
- Cross-embodiment behavior works but is brittle.
- Many real-world failures come from detection errors.
- The detectors need their own prompt engineering ("square" works better than "block" for MDETR).
- Duplicate objects aren't supported, because identities can't be tracked across detections.

## Claude's Take

> [!claude] The lasting contribution is the interface, not the prompting
> The LLM writes **glue logic and numbers**. Detectors, depth deprojection and scripted primitives do everything that must be precise.
>
> That split is still the core of the library's 2026 code-based agents:
> - [[aspire]]: a fixed perception–geometry–planning API (SAM3, GraspNet, cuRobo).
> - [[rax]]: compiles exploration into a Python program over 3D perception and IK.
> - [[fast-rua]]: `find` / `measure` / `goto` tools, added so the model stops doing camera geometry itself.
>
> What changed is the **level of the API**. CaP hands over `put_first_on_second(name, xy)`; RAX removes hand-designed primitives and lets the agent write its own perception and planning code.

> [!claude] What the descendants changed most is the loop
> CaP produces one program per command, at temperature 0, with no execution feedback. The authors tried LLM bug-fixing and dropped it.
>
> Every 2026 descendant here does the opposite:
> - [[aspire]] debugs from per-primitive traces.
> - [[rax]] explores for a budget of episodes before freezing a program.
> - [[fast-rua]] observes the result of every short code block, the multi-turn form of [[codeact]].
>
> The skill library is here in embryo: generated functions "accumulate over time", but only within one session and unverified. ASPIRE and RAX make skills persistent and verify them before admission.

> [!claude] The quantitative evidence is narrower than the headline
> - The only success rates come from a hand-built blocks-and-bowls simulator with a **scripted object detector**.
> - CLIPort must perceive from pixels, so "CaP generalizes to unseen colors" is mostly about modularity: CaP passes a color string to a perfect detector.
> - CaP loses where both methods saw the task (spatial-geometric 89.3 vs 97.3).
> - All real-robot results are curated demos.
> - The HumanEval "state of the art" compares code-davinci-002 with prior code-davinci-001 numbers.
> - Only 6.5% of HumanEval problems triggered hierarchy, and adding any prompt explains part of the gain (34.9 → 36.6, then 39.8).
> - RoboCodeGen has 37 problems, so one problem is ≈2.7 points.

> [!claude] Read it today as a prompt-engineering record for a weaker model
> Much of the paper coaxes a 2022 completion model: names as type hints, `from utils import`, consistent example types, splitting prompts to fit the context. 2026 coding agents mostly don't need this, and the hierarchical gain nearly vanishes on smaller models (Table I).
>
> What still transfers is API documentation. RAX's "skills are documents" (frames, limits, workflow) is the modern version of CaP's Hints.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **LLM planners CaP positions against**: SayCan; Inner Monologue; Socratic Models; Huang et al., "Language models as zero-shot planners"
- **Direct follow-ups**: [[voxposer]] (value maps instead of primitives); [[codeact]] (code actions in a multi-turn loop); ProgPrompt; Voyager (skill library)
- **2026 descendants in the library**: [[aspire]]; [[rax]]; [[fast-rua]]; [[enpire]]; CaP-X (benchmark and gym for coding agents in manipulation)
- **Baseline**: CLIPort

## TODO

- [ ] Read CaP-X and check how its CaP-Agent0 baseline (used by ASPIRE) differs from the original CaP prompts
- [ ] Skim the released `fgen.txt` and `tabletop_ui.txt` prompts to see how much of the behavior is in the examples
