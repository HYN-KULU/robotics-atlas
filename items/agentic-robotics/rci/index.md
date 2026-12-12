---
type: paper
title: "Recursive Collective Intelligence: Emergence on an Equal-Budget Ladder in Multi-Agent LLM Systems"
short: RCI
authors: [Lixuan He, Shengqu Cai, Fang Wu, Shikang Zheng, Liwei Jiang, Manling Li, Yi Ma, Li Fei-Fei, Leonidas Guibas, Gordon Wetzstein, Yejin Choi, Yining Hong]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.32606
website: https://lixuan27.github.io/RCI/
code: https://github.com/lixuan27/RCI-official
categories: [agentic-robotics]
keywords: [multi-agent system, LLM agent, equal-budget evaluation, multi-agent debate, self-improvement, supervised fine-tuning, credit assignment, Shapley value, test-time compute, HiddenBench]
tldr: Grades LLM agent teams against independent copies at the same token budget on a 3-level ladder (beat one agent, the majority vote, pass@n). Debate-style methods never beat the vote when everyone sees the task, but forwarding split facts beats pass@n (27B, HiddenBench 0.959 vs 0.65). Training each generation on its own group's verified turns, with no labels, climbs the ladder (9B SplitBench margin −0.253 → +0.159) and keeps improving for 4–6 gated generations on PlanBench, HiddenBench and Hanabi.
status: to-read
tier: B
tier_why: "Grading agent teams against independent copies; borrow the ladder if you build multi-agent systems"
idea: agent-benchmarks
added: 2026-12-09
reviewed:
cover: figs/fig2-equal-budget-ladder.webp
related:
  - id: spatialtom
    note: Same group (Hong, Guibas, Fei-Fei, Choi); both are about agents that each see only part of the world and must reason about what others know
  - id: robota-rsi
    note: Another self-improvement loop where agents improve a shared artifact (a robot harness) without new labels; RCI adds equal-cost baselines and gated releases
  - id: embodied-turing-machines
    note: '"Recursive self-improvement" for robots via coding agents writing a shared library; RCI is the multi-agent LLM version with a stricter evaluation'
  - id: sft-grpo-primer
    note: Background for the two training rules here, SFT on verified turns and a clipped group-relative policy gradient with Shapley credit
---

## Summary

**The problem.** Multi-agent LLM papers usually compare a team with *one* agent. But a team spends many times the tokens, and a plain majority vote over independent samples already explains most of the reported gain.

**The fix: the equal-budget ladder.** Count the team's completion tokens as $n_B$ independent agents. Then grade the team against those $n_B$ agents at three levels:

| Level | The group beats… | What it shows |
|---|---|---|
| 1 | one agent, $V(1)$ | extra tokens buy something |
| 2 | majority vote of $n_B$ agents, $V(n_B)$ | better than cheap aggregation |
| 3 | pass@$n_B$, $T(n_B)$ | correct answers that **no selection** among independent answers can produce |

**Recursive Collective Intelligence (RCI)** is then defined on this ladder: the group's own output, with no teacher and no labels, makes its next generation smarter at equal cost.

**Three findings.**

1. Interaction helps only when it **moves information** between agents. Forwarding split facts beats pass@n at 9B, 27B and 35B-A3B.
2. **Organization emerges.** Identical 27B agents hand their reading budget to a hub (+18 points), but waiting and negotiation eat two thirds of the tokens.
3. **Groups improve themselves.** Two label-free generations climb the ladder on SplitBench, and gated recursion runs for 4–6 generations on PlanBench, HiddenBench and Hanabi.

{{video: https://lixuan27.github.io/RCI/video/overview.mp4 caption="Project overview video (project page)"}}

![The equal-budget ladder](figs/fig2-equal-budget-ladder.webp)
*Paper Fig. 2: the equal-budget ladder, with four 27B protocols on HiddenBench placed at the highest level each reaches*

## Method

### The ladder and why pass@n is the right bar

Proposition 1 makes level 3 a test of interaction:

- **Any selection rule is capped by pass@n.** Voting, confidence weighting or an LLM judge all pick one of the independent answers, so they can be right at most $T(n)$ of the time.
- **pass@n grows at most linearly**: $T(n) \le \min\{1, n\,V(1)\}$.

So the information structure decides how hard level 3 is:

| Regime | One agent | pass@n | Level 3 means |
|---|---|---|---|
| Shared information (GPQA, SWE-bench…) | often right | saturates in a few agents | beating a near-perfect selector |
| Split facts (HiddenBench, SplitBench) | rarely right | grows slowly | pooling facts no agent holds alone |

{{viz: viz/pass-at-n.html height=600 caption="Illustrative · not paper data: drag single-agent accuracy, budget and group accuracy to see which ladder level a group reaches"}}

### Accuracy vs. cost

Comparing protocol X with reference R on the same pool, the change in margin splits exactly:

$$[Y_X - T(n_X)] - [Y_R - T(n_R)] = \underbrace{(Y_X - Y_R)}_{\text{accuracy}} + \underbrace{[T(n_R) - T(n_X)]}_{\text{cost}}$$

A protocol reaches level 3 **through accuracy** if it beats pass@n even at the reference's budget. Otherwise it needs both higher accuracy and a lower bill.

### Protocol families

| Family | What members exchange | Examples |
|---|---|---|
| Independent | nothing | Single, Vote@B, Pass@B |
| Debate | answers and reasons | Blackboard, Debate-2R/3R, +hint |
| Evidence | facts as given | Fact forwarding, Shared context, Gated BB |
| Emergent | self-built topology from a 1-message reading budget that can be given away | Self-organized, + planning, budget cap |
| Self-prompted | a prompt the model writes itself | From the rules, evolved |
| Designed | hand-assigned roles | Hub, Tree, Aggregator |
| Self-trained | trained on protocol-verified turns | G0, G1, G2, control |

### Training without labels

{{viz: viz/recursion.html height=580 caption="Generations and credit rules: SplitBench margins, PlanBench, HiddenBench on the ladder, Hanabi and the credit-rule comparison (hover points; Table view under each tab)"}}

**Collective training (SplitBench).** Each generation is SFT'd on its parent group's turns that the protocol itself verified. These are mostly first turns that must cover the member's private facts.

- G2 samples four turns per seat from G1 and keeps the **shortest** passing one.
- Full-parameter SFT, batch 8, lr 2e-6, 240 steps (320 for the 9B standard-debate G2).
- "Recursion" is claimed only if G1 > G0, G2 > G1, **and** G2 > a control trained the same way on G0's turns.

**Gated recursion (PlanBench, HiddenBench, Hanabi).** Each round, in order:

1. Play fresh tasks.
2. An automatic check accepts outputs: the plan simulator, base-model full-information consensus, or the game score.
3. Train candidates on the accepted outputs.
4. Rank them on a selection set.
5. Release the best one only if it beats the incumbent on **fresh** confirmation tasks.

**Shapley credit (when only the joint deliverable is scored).** Each member gets its Shapley share of the group score: a shared finding is split among its reporters, and a wrong claim is charged to its author.

Then 50% of positive credit flows along citations ($\gamma = 0.5$), and the reward mixes in the team score: $r_i = \lambda R + (1-\lambda) N f_i$ with $\lambda = 0.25$. Training uses a clipped group-relative policy gradient (no KL, lr 1e-6).

![One RCI generation](figs/fig3-overview.webp)
*Paper Fig. 3: one generation, Collective → Commit → Compare → Train*

## Key Results

### Headline numbers

| Setting | Result | Source |
|---|---|---|
| Prior methods, shared info, 9B, 6 benchmarks | Debate, DeLM, AOrchestra never above the compute-matched vote | Fig. 5c, Table 12 |
| GPQA-Diamond, 27B blackboard / debate | 0.909 / 0.899, **level 0** | Table 1 |
| HiddenBench, 27B fact forwarding | 0.959 at $n_B$ = 6.2, +0.310 over pass@n, above a full-info agent at equal budget (0.942) | Table 2 |
| Self-built hubs, 27B | hub in 34.5% of records, +0.181 accuracy from allowing transfers | Table 3b |
| Self-organized token use | ~2/3 of tokens on coordination | Table 9b |
| SplitBench 9B (3-step), G0 → G2 | margin −0.253 → +0.159; G2 − control = +0.192 | Table 4 |
| PlanBench group, G0 → G4 | 0.613 → 0.950 | Table 6 |
| HiddenBench T3k group, G0 → G5 | 0.509 → 0.886 | Fig. 11a |
| Hanabi challenge score, G0 → G5 | 0 → 4.523 of 25 (control ≈ 2.9) | Table 7 |
| Contradiction audit precision (N = 4) | Shapley 58.4% vs untrained 33.3%, GRPO own-success 12.2% | Table 5 |

{{viz: viz/ladder.html height=540 caption="Every protocol as a dumbbell: group accuracy vs. pass@n of independent agents at the same token budget, with budget and ladder level (four tabs)"}}

### Where the gains come from

- **Evidence protocols** stay above pass@n even at their reference's budget, so accuracy alone explains them.
- **Designed and self-prompted** organizations clear pass@n only at their own, lower budget. They need accuracy *and* cheapness.
- **Emergent** structures gain accuracy but are not confirmed above pass@n at either budget. Replaying the self-organized + planning group with every waiting turn removed raises its margin from +0.066 to +0.100 (an upper bound; Table 9b).

### Does the gain belong to the group?

Mostly yes, per Table 10:

- 9B solo accuracy with every fact barely moves (0.927 → 0.926 → 0.909).
- The group's split-fact accuracy on tasks both generations solve alone rises +0.177, then +0.064.
- At 27B, the second step is a **cost** gain: the budget falls 9.6 → 6.4 agents at the parent's accuracy.

![Recursion results](figs/fig10-recursion.webp)
*Paper Fig. 10: recursion on PlanBench, HiddenBench (T3k, every round) and Hanabi*

## Limitations (per the authors)

The paper has no dedicated limitations section. These are caveats the authors state in the text:

- **DocSweep** questions were admitted using the 27B model's own behaviour, so external validity is limited.
- **Self-written-prompt levels are descriptive**: they are graded against a pool from another batch.
- **The HiddenBench ladder (Fig. 12)** uses the 200 selection tasks seen during training, so group accuracy is optimistic. Its reference answers are the base model's full-info consensus.
- **Designs were chosen after looking at earlier runs**: T3, T3k, Hanabi, and PlanBench's domain and token cap.
- **PlanBench has no single-agent self-training control**, and truncations fall across generations.
- **Cheaper behaviour can look like skill.** Early Hanabi candidates lost fewer lives by playing fewer cards.
- **Recursion needs headroom.** Gains shrink as accuracy nears the ceiling. A self-improving collective needs a supply of new problems at its frontier.

## Claude's Take

> [!claude] The ladder is the contribution; adopt it before anything else
> Grading against pass@n at equal tokens is a strict bar that most multi-agent papers would fail. The result that debate, DeLM and AOrchestra never beat the compute-matched vote on six shared-information benchmarks is the most useful single takeaway. It is also the cheapest to reuse.

> [!claude] Level 3 on hidden-profile tasks is partly guaranteed by construction
> SplitBench admits a task only if members holding their own facts mostly fail and members holding all facts agree. So pass@n is low by design, and any protocol that forwards facts should clear it.
>
> The headline "a third above pass@n" measures fact pooling in a regime built for pooling to win; the authors say this. The sobering numbers are the shared-information ones, where no prior method beats the vote.

> [!claude] "Emergent organization" is one model's behaviour
> Hubs form in 34.5% of 27B records but in 0% for Qwen3.5-4B, 9B, 35B-A3B and GLM-4.5-Air, and 4.5% for gpt-oss-120b (Table 3b). The +18 points is a Qwen3.8-27B result, not a general property of LLM groups.

> [!claude] The Shapley-credit result may travel furthest
> Proposition 2 explains a real failure mode of multi-agent RL. Under a recall reward, any claim with $q > 0$ is worth making; under F1, only claims with $q > F1/2$.
>
> Own-success GRPO drops held-out precision from 33.3% to 12.2%; Shapley raises it to 58.4%. This applies to any team of agents writing to a shared deliverable.

> [!claude] The recursion is real but small-scale and self-referential
> The HiddenBench "labels" are the base model's own full-information consensus. Hanabi tops out at 4.5 of 25. PlanBench problems mostly have five blocks.
>
> The gated-release design (fresh confirmation tasks every round, health gates anchored at the base model) is the part worth copying. "Each generation beats its predecessor" means passing a small paired-gain threshold, not a large jump.

> [!question] How is a larger reviewer's cost counted?
> Table 12's "blackboard + 27B reviewer" beats the 9B vote on four benchmarks. Δ is measured "in completion tokens". It is unclear whether a 27B reviewer token is priced the same as a 9B member token. If it is, the reviewer gets extra compute for free.

> [!question] Undecided 9B standard-debate control
> The 9B standard-debate G2 is +0.116 above its control. The naming rule leaves it undecided because the harness closes the control's members more often (App. F). The recursion claim at 9B rests on the 3-step debate.

## Discussion Log

- **2026-12-09**: Initial write-up from the arXiv PDF (v1, 24 Nov 2026), project page and blog.

## My Notes

## Related Work to Read

- HiddenBench: Li, Naito, Shirado, "Systematic Failures in Collective Reasoning under Distributed Information in Multi-Agent LLMs" (ICML 2026)
- Choi, Zhu, Li, "Debate or Vote: Which Yields Better Decisions in Multi-Agent Large Language Models?" (NeurIPS 2025)
- Mao et al., DeLM, "Decentralized Multi-Agent Systems with Shared Context" (arXiv 2606.10662)
- Subramaniam et al., "Multiagent Finetuning: Self Improvement with Diverse Reasoning Chains" (ICLR 2025)
- Zhao et al., SiriuS, "Self-improving Multi-agent Systems via Bootstrapped Reasoning" (NeurIPS 2025)

## TODO

- [ ] Try the interactive playground (lixuan27.github.io/RCI/playground) and check whether it exposes per-task records
- [ ] Read HiddenBench to see how its decoy design makes pass@n low
