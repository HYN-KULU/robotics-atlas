---
title: Physical Intelligence
group: company
affiliation: Robot foundation models (π0, π0.5)
works:
- id: agentic-robotics-behind-schedule
  note: Kevin Black, writing personally
models_in:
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
