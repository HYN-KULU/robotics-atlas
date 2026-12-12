---
title: Yanjiang Guo
group: researcher
affiliation: Tsinghua University · RobotEra
keywords: [researcher, world action model, video prediction, world model, robot-use agent]
tldr: Final-year Tsinghua PhD student (advisor Jianyu Chen; visited Chelsea Finn at Stanford Mar 2025 – Jan 2026), also at RobotEra. His line of work runs from video-prediction policies to a controllable world model to robot-use agents and agent-written recovery data; five papers in the library, read in chronological order.
added: 2026-12-07
related: [vpp, ctrl-world, vpp2, fast-rua, code-as-dagger]
---

## Who

- Final-year PhD student in Computer Science at **Tsinghua University**, advised by **Jianyu Chen**; BEng in EE, Tsinghua (2022).
- Visiting researcher at **Stanford** with **Chelsea Finn** (Mar 2025 – Jan 2026).
- Papers are with **RobotEra** (Jianyu Chen's company), where code is released under `github.com/roboterax`.
- Homepage project links: [VPP](https://video-prediction-policy.github.io/), [Ctrl-World](https://ctrl-world.github.io/), [VPP2](https://robert-gyj.github.io/video-prediction-policy-2/), [Fast-RUA](https://roboterax.github.io/Fast-RUA/).

## The arc

1. **Video models as the policy backbone**: video-diffusion features already encode how the world will move, so use them as the representation for action prediction (VPP, ICML 2025).
2. **A world model you can drive with actions**: generate multi-view robot video conditioned on action sequences, and use it to evaluate and improve a generalist policy (Ctrl-World, ICLR 2026, with Finn).
3. **Scale the world-action model**: continue pretraining a video foundation model on a large curated manipulation-video corpus, distill to a one-step visual planner, add an action module (VPP2, 2026).
4. **Bring LLM intelligence to the robot**: post-train an open 27B model into a real-time robot-use agent with a tool harness, SFT then sim RL (Fast-RUA, Dec 2026).

## Reading list (chronological)

- [ ] [[vpp]]: Video Prediction Policy (ICML 2025 Spotlight)
- [ ] [[ctrl-world]]: Ctrl-World, controllable generative world model (ICLR 2026)
- [ ] [[vpp2]]: Video Prediction Policy 2 (2026)
- [x] [[fast-rua]]: Fast-RUA, real-time robot-use agent (Dec 2026)
- [ ] [[code-as-dagger]]: Code as DAgger, agent-written programs that generate recovery data for π0.5 (Dec 2026, co-first author)

## Elsewhere in the library

- VPP2 appears as a baseline in [[rax]].
- Fast-RUA and [[pear]] post-train the same open base model into a robot-use agent from opposite directions: with a perception/motion tool harness versus harness-free.

## My Notes
