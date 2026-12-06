---
type: blog
title: "\"Agentic robotics\" is behind schedule, actually"
short: Agentic robotics is behind schedule
authors: [Kevin Black]
source: Kevin Black's Substack
url: https://kbsocks.substack.com/p/agentic-robotics-is-behind-schedule
date: 2026-12-04
categories: [agentic-robotics, foundation-model]
keywords: [agentic robotics, frontier VLM, end-effector control, computer use, RLVR, RoboDojo, high-level planning, bitter lesson, real-time control, robot pretraining data]
tldr: Kevin Black (Physical Intelligence, writing personally) argues that frontier VLMs directly outputting end-effector poses (GPT-6 Astra, Claude Fable 5), the year's most discussed topic at CoRL, is not a shock but a capability that arrived years late. He attributes it to a targeted push (likely computer-use RL environments plus purchased robot data), not magic. The open problems remain robot pretraining data, RL environments and real-time control.
status: to-read
rating:
added: 2026-12-06
reviewed:
related:
  - id: pear
    note: The open-model version of the same capability; a 27B reasoning VLM RL-trained in sim to output end-effector poses, evaluated on RoboDojo against GPT-6 Astra
  - id: rax
    note: The coding-agent branch of "agentic robotics" that the post sets aside (footnote 1); also reports RoboDojo results
  - id: aspire
    note: Code-as-policy lineage the post calls "equally old" as LLMs
  - id: enpire
    note: Coding agents improving real-robot policies, another strand under the same label
---

## Summary

The post responds to the hype around **"agentic robotics"**: frontier VLMs such as GPT-6 Astra and Claude Fable 5 directly controlling robot arms by writing end-effector poses as text, which a classical motion planner executes. According to the post, it was the most discussed subject at this year's CoRL. Jim Fan's keynote called the Astra release "heartbreaking", Greg Brockman called it a "renaissance", and the evaluator Playground claimed GPT-6.2 Astra sits nearly 5× above the two-year trend on robot-control benchmarks.

Black's thesis is the reverse of the hype: **this capability is late, not early.** "'agentic robotics' is only just now delivering on promises made years ago."

## Key Points

- **Direct control was tried right after GPT-4 and didn't work.** SayCan, Code as Policies and PaLM-E predate GPT-4. Many people tried asking GPT-4 which way to move the end effector; the evidence it failed is the absence of papers and the "hacks" and "workarounds" literature that grew up instead. It was "a hole that, I would argue, went unfilled for much longer than one would expect."
- **Even high-level planning lagged.** Frontier models hallucinated and made perception and spatial errors. GPT-4 "approached, but did not quite reach" the 2B-parameter high-level policy in π0.5. Black notes the comparison is unfair (π0.5 had robot data), but the point stands: huge general models lost to a small model with a few gradient steps. GPT-5 and Opus 4.5 were, he says, even worse at spatial reasoning.
- **What changed: a targeted effort, not emergence.** RL with verifiable rewards fixed hallucination in code and math. Astra's announcement emphasized computer use (moving a mouse from screen coordinates), which is structurally close to end-effector control. His hypothesis is that labs built computer-use and spatial RL environments that transferred to manipulation, plus purchased robot data. "a leap that was driven by a targeted, domain-specific effort rather than something shocking or magical."
- **What's next follows the LLM recipe**, pretraining at scale and then RL in environments, with robotics-specific open questions:
  - where large-scale robot pretraining data comes from;
  - where RL environments come from (simulators, world models, or the real world);
  - constraints LLMs don't face, above all **real-time control**.
- **On the Bitter Lesson:** it says methods that scale with compute win (learning and search), not "LLMs win". "The bitter lesson came for robotics a long time ago." It closes by telling OpenAI, Anthropic and Google: "pick it up, folks — you're behind schedule!"

## Claude's Take

> [!claude] The library already contains the open-source test of his hypothesis
> Black's guess is that the jump came from RL environments, not from scale alone. [[pear]] is close to a controlled version of that claim: an open 27B reasoning VLM trained **only with RL in simulation** on LIBERO and RoboDojo, outputting end-effector pose deltas. It goes from 1.6% to 74.4% on LIBERO, against 80.6% for GPT-6 Astra at max effort. That supports "targeted RL environments are most of the story". It also shows the limits he names: seconds per move, context exhaustion on long tasks, and only 18/30 zero-shot real trials.

> [!claude] The evidence for "it didn't work before" is mostly absence of evidence
> The post rests the pre-Astra failure on what didn't get published. That is plausible, and he is open about it, but negative results are under-published in any field. The stronger evidence is his π0.5-vs-GPT-4 comparison and the workaround literature he links. The Playground "5× above trend" and "saturate by end of 2027" figures come from a third-party post, not a published evaluation.

> [!claude] "Agentic robotics" is several different bets under one label
> The post is about **frontier VLMs emitting poses**. The coding-agent systems in this library ([[aspire]], [[rax]], [[enpire]]) are a different bet: the model writes programs or training code, and perception, IK and planning do the precise work. Black treats code-as-policy as an older, related trend (footnote 1). For precision tasks the distinction matters a lot. A model emitting poses inherits the planner's precision but has no contact feedback. A coding agent can at least write a search or compliance routine, as RAX's agent did for 0.1 mm pegs.

> [!claude] Read with the author's position in mind
> Black works at Physical Intelligence, which builds robot foundation models trained on robot data, and he says the views are his own. The "behind schedule" framing and the claim that the jump came from targeted data and RL environments both fit a robot-data-first worldview. That doesn't make them wrong, and he says he never had a stake in "non-agentic robotics". The PEAR result above is independent evidence on the same question.

## Connection to My Research

> [!question] Is precise insertion one of the "RL environments" frontier labs will build?
> If manipulation ability came from computer-use and spatial RL environments, what would a "verifiable insertion environment" look like as a product? It would need a sim with trustworthy contact (see [[code-as-world]]'s identifiability problem), a binary success check like [[enpire]]'s, and procedurally generated parts. A general insertion framework could double as that environment.

> [!question] Where does real-time control force a split?
> Text end-effector poses at seconds per step can't do compliant sub-millimetre insertion. Is the right architecture a frontier model choosing grasp, approach pose and strategy, with a learned contact policy (like [[play2perfect]]) finishing? If so, what interface between the two (target pose plus tolerance? a force/compliance spec?) would let either side be swapped?

## Discussion Log

<!-- After each discussion with Claude, append conclusions here with the date -->

- **2026-12-06**: Initial write-up.

## My Notes

## TODO

- [ ] Watch the Jim Fan CoRL keynote segment linked in the post ([YouTube, at 5:41:49](https://www.youtube.com/live/F_4AAOQsWlA?t=20509s))
