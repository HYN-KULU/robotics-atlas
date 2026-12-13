---
title: OpenAI
group: company
sector: ai-lab
models_in:
- id: adadex
  note: "Codex with GPT-6 Astra generates the wrist/object waypoints that drive the learned skills in the downstream tasks"
- id: natura-1
  note: "GPT-6 Astra is a baseline (16.7 with grippers; no score with hands within the 60-minute per-task limit)"
- id: e2rua
  note: "GPT-6.1 Sol tops the benchmark (overall 45.6) and GPT-6 Luna is last (24.8); GPT-6 Astra (max) is the agentic evaluator that rewrites the harness"
- id: spar
  note: "GPT-6 Astra and GPT-6.1 Sol are LIBERO reference baselines (80.6% / 76.2% at max effort, numbers copied from PEAR)"
- id: pyrua-coder
  note: "GPT-6 Astra writes the 2,048 SFT trajectories and is the EEF-as-Action reference (77.5% LIBERO, 73.1% LIBERO-PRO); GPT-6.1 Sol and GPT-6.2 Astra appear in the perception ablation"
- id: articraft
  note: GPT-5.4 and GPT-5.5 are the coding backends that wrote nearly all of Articraft-10K (9,731 of 10,018 kept assets); plain Codex (GPT-5.5) is a baseline
- id: omniact
  note: GPT-6 Astra (max thinking) is a zero-shot baseline driving unseen arms; trails OmniAct 41.1% vs 64.7% at 500 steps
- id: pixel-code-policy
  note: GPT-6.1 Sol (Ultra mode; GPT-6.2 Sol for Knot Tying, Toast, full Coffee) is the coding agent that writes every no-neural-network policy from demos
- id: real2worlds2real
  note: GPT-6 Astra is the coding agent inside the harness that builds twins/cousins, calibrates physics, and develops the policies
- id: code-as-dagger
  note: Codex with GPT-6 Astra (xhigh) writes each task's perturbation-and-recovery program ($1k–3k per task); also the ~$20-per-rollout direct-agent alternative it is costed against
- id: simsure
  note: GPT 6.1 Sol second-reviews every kept authored joint (48,505 calls) and is one of two blind joint judges; GPT 6 Astra is also tested as a PhysX-Bench judge
- id: x-harness
  note: GPT-6 Astra evolves code in the RoboDojo selection-gate study and contributes candidates to the three-VLM pool
- id: robosimstudio
  note: GPT-6 Astra in Codex builds the sponge-wiping multi-physics sim from a phone video (one of two agents, about 1 h)
- id: stage
  note: GPT-6 Astra (low effort) as the stage planner
- id: solve
  note: GPT-6 Astra and GPT-6.1 Sol as the keypose-writing robot agent
- id: astranomy
  note: GPT-6 Astra as the robot policy
- id: galbot-astra-policies
  note: GPT-6 Astra as the robot policy
- id: unexpected-robot-policy
  note: GPT-6 Astra as the robot policy
- id: fast-rua
  note: GPT-6 Astra as the SFT teacher
- id: cleo
  note: GPT-6 Astra as the robot-dev agent
- id: rax
  note: Codex as the coding agent
- id: enpire
  note: Codex as a coding agent
- id: aspire
  note: Codex as a coding agent
- id: agentic-robotics-behind-schedule
  note: Essay on GPT-6 Astra controlling robots
- id: robota-rsi
  note: GPT-6.2 Astra as a transfer controller
- id: embodiverse
  note: GPT-6.2 Astra / Sol and GPT-6 Astra evaluated (Codex CLI)
- id: exploratory-midtraining
  note: GPT-6.2 Astra run directly as a robot policy for motivation
- id: string
  note: Codex as the agent; GPT-6 Astra as a baseline
- id: rci
  note: gpt-oss-120b evaluated
- id: spatialtom
  note: GPT6-Astra evaluated; also proposed dataset routes
- id: agentic-real2sim2real
  note: GPT-6 Astra as the coding agent building the sim and training the policy
- id: roboagentlab
  note: GPT-6 Astra as the planner in the platform's ManiSkill runs
- id: touchwam
  note: GPT-6 Astra / GPT-6.2 Astra / GPT-6 leaderboard results quoted as agent baselines (Bench2Dex, HandsOn)
- id: opendexgrasp
  note: A GPT model labels OpenDex-Scale grasps (functional yes/no, descriptions, instructions); GPT-5 scores grasp-task alignment
- id: dex-s0
  note: GPT-6 Astra (effort high) is the main behavior policy sending skill tokens and coarse paths, in sim and on the real Sharpa hand (spray 0/5 alone vs 4/5 through Dex-S0)
added: '2026-12-09'
---

## My Notes
