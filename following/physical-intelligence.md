---
title: Physical Intelligence
group: company
sector: robotics
affiliation: Robot foundation models (π0, π0.5)
works:
- id: agentic-robotics-behind-schedule
  note: Kevin Black, writing personally
models_in:
- id: hint
  note: "π0.5 is the base policy for all HiNT real-world RL runs"
- id: natura-1
  note: "π0.5 fine-tuned on gripper demos is a baseline (13.5 with grippers; no score with 20-DoF hands)"
- id: focus4dex
  note: "Built on π0.5 (reference policy for AVR discovery and the base of the action policy); π0.5 and π0 are the main baselines (38.0% and 32.0% vs 50.5%)"
- id: demo2skill
  note: π0.5 fine-tuned on 500 simulated trajectories per task with no real data (real success 8/11, 5/11, 6/11)
- id: rt2c
  note: "Frozen π0 with training-time RTC is the main backbone; the RTM is also attached to π0.5 (Tables 4, 8)"
- id: e2rua
  note: "π0 and π0.5 are RoboDojo-Sim leaderboard baselines in Table 6 (progress 6.3 and 13.2 vs 27.1 for GPT-6.1 Sol + H5)"
- id: spar
  note: "π0.5 is a LIBERO baseline (96.9% LIBERO, 53.3% LIBERO-Pro); SPAR-9B beats it by 25.9 pp on LIBERO-Pro, and π0.5 cannot answer VLM benchmarks"
- id: pyrua-coder
  note: π0 (0.1%) and π0.5 (1.2%) are RoboTwin 2.0 randomized baselines, copied from Open-HumanWAM
- id: flomo
  note: π0.5 (fine-tuned end-to-end) is the VLA baseline on RoboTwin (44.8% avg vs FloMo 63.6%)
- id: recova
  note: Real-robot task and recovery policies are both fine-tuned from the π0.5 base checkpoint; π0 / π0-FAST / π0.5 are simulation baselines
- id: omniact
  note: "π0.5-DROID is a baseline — 17.8% on unseen sim arms, 28.2% on the Franka sim benchmark, 13/20 on a real Franka"
- id: insync
  note: Frozen π0.5 (DROID joint-position) is System 1 on RoboLab and LIBERO-PRO; the RL-trained 4B planner lifts it from 13.9% (zero-shot planner) to 30.3% on RoboLab-120 vague
- id: pixel-code-policy
  note: π0.5 is the neural baseline, fine-tuned per task on the same 50 demos (41.7% vs 84.7% real) and co-trained on RoboTwin (70.7% vs 78.2%)
- id: code-as-dagger
  note: π0.5 is both the failing policy whose rollouts guide the code teacher and the shared student fine-tuned on recovery data (RoboDojo 25.7 → 59.3%)
- id: x-harness
  note: Six frozen π0.5 fine-tunes and π0 are base policies the harness calls as a tool (π0.5 VLABench 25.5 → 68.3, LIBERO-PRO 58.6 → 95.4)
- id: tempo
  note: π0.5 is the backbone of all compared policies, and PI's Real-Time Chunking (RTC) is a baseline; adding TEMPO's two temporal inputs lifts Bottle Handover π0.5 26 → 56%, RTC 44 → 80%
- id: gap
  note: LIBERO-finetuned π0.5 as baseline (0.20 on "mixed all") and staged by a GaP pre-grasp move (0.39)
- id: robocodeverse
  note: π0.5 LoRA-fine-tuned on MimicGen demos over generated assets, 0.3% → 45.4% on held-out RoboCasa fixtures (10 → 100 assets per task)
- id: ode-policy
  note: π0.5's 430M flow-matching action expert replaced by a 13.7M ODE head (96.0% vs 88.0% / 75.5% on LIBERO after one epoch)
- id: dexforesight
  note: π0.5 is a DexJoCo baseline (35.1% vs 60.5%)
- id: sala
  note: π0.5 is the strongest robot-pretrained RoboTwin 2.0 baseline (58.7% vs 64.4% average)
- id: shape
  note: π0.5 fine-tuned on the same 65-d joint actions is the main baseline (0.63 vs 0.80 six-task score; 64.8% vs 72.2% on RoboCasa GR-1); SHAPE's auxiliary FAST tokens use PI's FAST tokenizer
- id: dap
  note: π0.5 fine-tuned on SharpaDex is the VLA baseline (0/50); π0.5 is also the student trained on DaP's own runs (9/10)
- id: frs
  note: π0.5-LIBERO and π0.5-DROID are the frozen flow VLAs steered by reversing their flow
- id: anchorq
  note: π0.5 (LIBERO / RoboTwin) and DROID π0.5 (real Franka) are the frozen flow policies steered through their noise
- id: stage
  note: πRLinf (RLinf π0.5 checkpoint) is the frozen LIBERO-PRO executor
- id: pld
  note: π0 is a base VLA
- id: ctrl-world
  note: π0 / π0.5 policies rolled out in the world model
- id: cleo
  note: π0.5 is the student policy
- id: harness-vla
  note: Frozen π0.5 called as a primitive
- id: exploratory-midtraining
  note: π0.5 is the base policy that is mid-trained
- id: string
  note: Fine-tuned π0.5 as a baseline
- id: fp2
  note: π0 and π0.5 as frozen foundation-policy backbones
- id: omnitactune
  note: π0.5 as one of the frozen base policies
- id: forcevla
  note: π0 fine-tuned with a force-aware MoE
- id: worldlabs-r2s2r
  note: π0.5 checkpoints ranked in sim vs real
- id: real2sim-eval
  note: Pi-0 checkpoints evaluated in the Gaussian-splatting sim
- id: interactive-world-sim
  note: π0 / π0.5 policies trained and evaluated in the simulator
- id: 3d-world-simulator
  note: π0.5 among the evaluated policies
- id: dex4d
  note: π0.5-DROID is a zero-shot real-world reference baseline on a parallel gripper (20/80 vs 45/80)
- id: opendexgrasp
  note: Action expert follows the π0-style VLM + flow-matching architecture
added: '2026-12-09'
---

## My Notes
