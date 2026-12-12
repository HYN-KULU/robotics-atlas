---
type: paper
title: "Executable Code Actions Elicit Better LLM Agents"
short: CodeAct
authors: [Xingyao Wang, Yangyi Chen, Lifan Yuan, Yizhe Zhang, Yunzhu Li, Hao Peng, Heng Ji]
year: 2024
venue: ICML
arxiv: https://arxiv.org/abs/2402.01030
website: https://github.com/xingyaoww/code-act
code: https://github.com/xingyaoww/code-act
categories: [code-as-representation]
keywords: [code as action, tool use, LLM agent, multi-turn interaction, self-debugging, instruction tuning, supervised fine-tuning, agent benchmark, code as policies]
tldr: Proposes CodeAct, where every agent action is a block of Python executed in a persistent interpreter and the printed output or traceback comes back as the next observation. Across 17 LLMs, code actions beat JSON/text on the new 82-task multi-tool benchmark M3ToolEval for 12 of 17 models (gpt-4-1106-preview 74.4% vs 53.7%, with 5.5 vs 7.7 turns), but matter little for single atomic calls. Fine-tuning Mistral-7B on 7k error-then-recover trajectories (CodeActInstruct) gives CodeActAgent, which improves agent tasks without hurting general benchmarks.
status: to-read
tier: B
tier_why: "LLM-side origin of 'actions as executable Python'; know the claim, skip the paper"
idea: harness-design
added: 2026-12-09
reviewed:
cover: figs/fig1-code-vs-json.webp
related:
  - id: code-as-policies
    note: Cited as the robot-control instance of single-turn code generation; CodeAct's Appendix A frames itself as the multi-turn, feedback-driven, less prompt-engineered alternative
  - id: voxposer
    note: Shares co-author Yunzhu Li. VoxPoser's code is written once per sub-task and cached; CodeAct makes code an action in a loop
  - id: fast-rua
    note: Explicitly a "CodeAct-style" Python harness for robots. A persistent session per episode, short code blocks per turn, outputs and camera views as observations, and SFT on teacher traces, which is CodeActAgent's recipe moved to a robot
  - id: pear
    note: The robotics version of the JSON-vs-code question. PEAR emits JSON end-effector deltas per turn; Fast-RUA's controlled harness experiment on the same model is the closest robotics analogue of CodeAct's comparison
  - id: rax
    note: Uses frontier coding agents whose tool loop is CodeAct at scale (execute, observe, revise), then compiles the result into a standalone program
  - id: aspire
    note: Coding agent that debugs robot programs from execution traces; CodeAct's "self-debug from automated feedback" with per-primitive traces as the feedback
  - id: enpire
    note: Coding agents with write access to a training codebase; the same "act through code, observe results" loop applied to robot-learning research
---

## Summary

### The problem

LLM agents usually act by emitting **JSON** (`{"tool": "lookup_rates", "country": "Germany"}`) or **text** in a fixed format. Each action is one call to one pre-defined tool.

That has three costs:

- Intermediate results can't be stored or composed.
- Every input needs its own turn.
- Every tool has to be hand-made.

Earlier code-generation agents (Code as Policies, Voyager) did use code. Per the authors, they generate "a static sequence of actions in a single-turn setting" and depend on heavy prompt engineering.

### The idea: CodeAct

Make **executable Python the unified action space**.

- Each turn the agent may think, then emits a code block.
- A Python interpreter (a Jupyter kernel) executes it.
- The output, including error tracebacks, is the next observation.
- The agent can loop, keep variables, compose several tools in one block and import any package (Pandas, scikit-learn, sympy).
- It can answer the user in natural language at any point.

### Contributions

| Contribution | What it is |
|---|---|
| Evidence across 17 LLMs | Code vs JSON vs text on API-Bank (atomic calls) and the new **M3ToolEval** (82 multi-tool, multi-turn tasks) |
| **CodeActInstruct** | 7,139 multi-turn trajectories selected for **error-then-recover** behavior |
| **CodeActAgent** | Llama-2-7B and Mistral-7B fine-tuned on it, released with a chat demo, GGUF and Ollama builds |

![Text/JSON vs code actions](figs/fig1-code-vs-json.webp)
*Paper Fig. 1 (top): the same task with one tool call per turn (left) vs one code block that loops over all countries and reuses `min` (right)*

## Method

{{viz: viz/pipeline.html height=520 caption="The CodeAct loop and what it replaces (clickable), an illustrative turn-count comparison, and the CodeActInstruct data mix (drawn by Claude)"}}

### Interaction framework (Fig. 2)

- Three roles: agent, user, environment.
- Environment interfaces cover computers (search, software packages, databases) and "the physical world" (robots).
- Every environment action is code; every observation is the execution result.

The deployed system prompt (Appendix E) includes:

```
The code should be enclosed using "<execute>" tag ...
The assistant should attempt fewer things at a time instead of putting too much code in one <execute> block.
The assistant can install packages through PIP by <execute> !pip install [package needed] </execute> ...
```

### Controlled comparisons

| | API-Bank | M3ToolEval |
|---|---|---|
| Task | One atomic tool call | Multiple calls to multiple tools |
| Size | Level-1 instructions | 82 human-curated tasks |
| Metric | Executed output matches ground truth | Exact-match answer |
| Turns | 1 | Up to 10 |
| Demonstrations | – | None (zero-shot) |

- The three formats get the same prompt except the formatting instruction (Appendix F).
- JSON and text allow one tool per action.
- Code allows control flow and data flow.

### CodeActInstruct (Section 3.1)

How trajectories were generated:

- MINT's framework, run with gpt-3.5-turbo-0613, claude-instant-1 and claude-2.
- gpt-4-0613 only for problems none of those solved.

Which were kept:

- Successful, with more than 2 turns.
- In valid code-action format.
- **The model first hits an error and then fixes it.**
- Not: trajectories where every code execution errors.

Result: 6,728 trajectories from gpt-3.5 / Claude plus 411 from gpt-4, 10.6M tokens.

| Domain | Dataset | Trajectories |
|---|---|---|
| Robot planning (text-only household sim) | ALFWorld | 2,031 |
| Software packages (sympy etc.) | MATH | 1,732 |
| Information seeking (search API) | HotpotQA | 1,664 |
| External memory (pandas / SQLite) | WikiTableQuestion | 1,065 |
| Software packages (test before submit) | APPS | 647 |

*Paper Table 4.*

### CodeActAgent (Section 3.2, Appendix D)

| Setting | Value |
|---|---|
| Base models | Llama-2-7B, Mistral-7B |
| Data | CodeActInstruct + 69,230 general-conversation examples (OpenOrca, ShareGPT, CapyBara) |
| Training | Full-parameter SFT, loss on assistant turns only |
| Schedule | 5 epochs, checkpoint from epoch 3 |
| Sequence length | 4k (Llama-2), 16k (Mistral) |
| Hardware | One 4×A100 node |

![Framework](figs/fig2-framework.webp)
*Paper Fig. 2: the agent–user–environment framework with CodeAct as the unified action space*

## Key Results

{{viz: viz/results.html height=600 caption="M3ToolEval success and turns, API-Bank correctness for 17 LLMs, and CodeActAgent results with ablations (redrawn by Claude from Paper Tables 2, 3, 5 and A.8; hoverable, with table views)"}}

### Action format, 17 LLMs

| Setting | CodeAct | JSON | Text |
|---|---|---|---|
| M3ToolEval success, gpt-4-1106-preview | **74.4%** (5.5 turns) | 52.4% (7.6) | 53.7% (7.7) |
| M3ToolEval success, gpt-3.5-turbo-0613 | **51.2%** (7.0) | 26.8% (8.8) | 20.7% (9.2) |
| M3ToolEval success, claude-2 | **54.9%** (7.2) | 39.0% (8.3) | 29.3% (8.5) |
| M3ToolEval success, claude-instant-1 | 20.7% | **31.7%** | 24.4% |
| M3ToolEval, best open-source model (lemur-70b) | 13.4% | **15.9%** | 12.2% |
| M3ToolEval, best-format count | **12** | 5 | 4 |
| API-Bank atomic calls, gpt-4-1106-preview | 76.7% | **82.7%** | 73.4% |
| API-Bank, best-format count | **8** | 5 | 4 |

*Paper Tables 2–3. Best-format counts include ties as printed.*

- On atomic calls, where loops and variables don't matter, code is "comparable or better" for most models but not for GPT-4.
- On compositional M3ToolEval the gap opens up and "widen[s] as the capabilities of the LLMs increase".
- Most open models sit at 9–10 average turns on M3ToolEval in every format, i.e. they rarely finish.

### CodeActAgent (Table 5)

| Model (7B) | MINT ID / OD | M3ToolEval | Miniwob++ (text) | MMLU / HumanEval / GSM8K |
|---|---|---|---|---|
| CodeActAgent (Mistral) | **57.4 / 32.4** | **12.2** | 46.2 | 59.1 / 34.7 / 58.0 |
| Mistral Instruct | 18.8 / 9.7 | 0.0 | 0.5 | 53.8 / 29.3 / 43.3 |
| CodeActAgent (Llama-2) | 51.3 / 20.4 | 0.0 | 25.5 | 50.6 / 18.1 / 38.3 |
| AgentLM (text-action tuned) | 8.7 / 6.1 | 0.0 | 28.9 | 48.7 / 15.4 / 24.6 |
| gpt-4-0613 (reference) | 68.6 / 70.2 | 67.1 | 69.4 | 86.4 / 67.0 / 87.1 |

*MINT uses k = 5 turns. Its in-domain split overlaps CodeActInstruct (ALFWorld, MATH).*

### Ablation (Table A.8, Mistral)

| Variant | MINT ID | Miniwob++ | GSM8K |
|---|---|---|---|
| CodeActAgent | 57.4 | 46.2 | 58.0 |
| w/o CodeActInstruct | 32.9 | 47.8 | 59.5 |
| w/o general conversations | 50.5 | 0.0 | 26.8 |

- CodeActInstruct drives the code-action gains.
- General conversation data keeps text-action and generic skills alive.

### The Llama-2 anomaly (Appendix H)

CodeActAgent (Llama-2) scores 0.0 on M3ToolEval. The paper shows degenerate outputs such as:

```
Answer: 123.45
nobody is here to check your work, you can do whatever you want.
```

The authors couldn't find this in their training data and attribute it to pre-training artifacts or a weaker backbone.

## Limitations (per the authors)

- CodeActAgent is "an initial prototype".
- It hallucinates, e.g. imagining a variable's content without printing it.
- Open models are far behind closed ones zero-shot (best open 13.4% vs 74.4% on M3ToolEval).
- Free code execution needs a sandbox; in the worst case an agent "may potentially break free of the sandbox restriction".
- Self-improvement is "limited" to self-debugging from error messages.

## Claude's Take

> [!claude] The robot-relevant contribution is the loop, not "code"
> Code as Policies already showed code beats natural language for spatial arithmetic. CodeAct adds the **turn structure**: the program is one action, and the interpreter's output decides the next one.
>
> Every code-based robot agent in this library adopted it:
> - [[fast-rua]] calls its harness "CodeAct-style": persistent Python session, one short block per turn, variables reused by name.
> - [[aspire]] and [[rax]] use full coding agents (Claude Code, Codex) with the same execute–observe–revise loop.
>
> What the robot versions had to add:
> - **perception as a tool** (find / measure / segmentation returning numbers),
> - **images in the observation**,
> - **physical safety limits** in the backend, e.g. RAX checks every command against workspace, joint and collision limits.

> [!claude] "Code beats JSON" is conditional; the robotics analogue is PEAR vs Fast-RUA
> - The win needs composition and a strong model.
> - On single atomic calls, GPT-4 is better with JSON (82.7 vs 76.7).
> - claude-instant-1 is better with JSON even on M3ToolEval (31.7 vs 20.7).
> - Most open models are near zero in every format.
>
> The library has a robotics test on one model (Qwen3.8-27B). [[pear]] outputs a JSON end-effector delta per turn; [[fast-rua]] uses a CodeAct-style harness. Adding the harness to PEAR's RL recipe reaches roughly 65% vs below 20% on LIBERO at update 30. That run also adds 3D perception tools, so it tests "code + tools", not code alone.

> [!claude] M3ToolEval favors code by construction
> - Tasks are designed so the same tool chain runs for several inputs (Fig. 1's "for each country").
> - Episodes are capped at **10 turns**.
> - A JSON agent needing 5 calls per item runs out of turns on any task with more than one item.
> - So part of the 20-point gap is a turn-budget effect: a real advantage of code, but not a general size estimate.
> - The benchmark is author-built with 82 tasks (one task ≈ 1.2 points).
> - API-Bank, which isn't built around composition, shows a small and mixed effect.

> [!claude] The data recipe is what carried over to robot-agent training
> CodeActInstruct = teacher traces in the target action format, filtered for **error-then-recover**, mixed with general chat against forgetting. [[fast-rua]] has the same shape: GPT-6 Astra traces in its harness plus 50:50 VQA co-training.
>
> The filters differ:
> - CodeAct selects for self-correction.
> - Fast-RUA keeps successful trajectories condensed for brevity.
>
> That trades recovery behavior against latency, and neither paper tests the other's filter. Also, "robot planning" here is ALFWorld, a text-only simulator: no perception, no continuous action, no physical robot.

## Discussion Log

- **2026-12-09**: Initial write-up.

## My Notes

## Related Work to Read

- **Code-generation agents it contrasts with**: [[code-as-policies]]; Voyager; PaL; ViperGPT; TaskWeaver (concurrent code-as-action framework)
- **Evaluation framework**: MINT (Wang et al., 2023), used for training data and evaluation
- **Robot descendants in the library**: [[fast-rua]]; [[rax]]; [[aspire]]; [[enpire]]; Hexashell (universal harness for robot coding agents)

## TODO

- [ ] Look at the ALFWorld trajectories in the released CodeActInstruct dataset to see what "robot planning" code actions look like
- [ ] Compare CodeActInstruct's error-then-recover filter with Fast-RUA's concise-success filter if a robot paper ever ablates trajectory selection
