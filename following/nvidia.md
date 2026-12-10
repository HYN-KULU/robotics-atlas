---
title: NVIDIA
group: company
affiliation: GEAR lab · Seattle Robotics Lab
works:
- id: gap
  note: NVIDIA GEAR/SRL co-authors (Yuke Zhu, Jim Fan) with UC Berkeley and Bosch
- id: robosimstudio
  note: NVIDIA Newton team (Heiden, Coumans, Macklin) with UC Berkeley; built on Newton
- id: aspire
  note: NVIDIA GEAR
- id: enpire
  note: NVIDIA GEAR
- id: pld
  note: NVIDIA GEAR
- id: cap-x
  note: NVIDIA with UC Berkeley, Stanford, CMU
- id: robolab
  note: NVIDIA Seattle Robotics Lab
- id: astranomy
  note: NVIDIA Seattle Robotics Lab
- id: robottt
  note: NVIDIA GEAR with Stanford, UT Austin
- id: robota-rsi
  note: NVIDIA (Song Han, Han Cai et al.)
- id: embodiverse
  note: NVIDIA co-affiliation; built on Newton and Isaac Sim
- id: t-rex
  note: NVIDIA GEAR co-authors (with UC Berkeley, Stanford)
- id: solve
  note: NVIDIA with Tsinghua University
- id: grail
  note: NVIDIA (with UCLA); builds on NVIDIA's SONIC controller and Isaac Lab
added: '2026-12-09'
models_in:
- id: robokit
  note: The whole solver is written in NVIDIA Warp (with MuJoCo Warp for physics); swapping Warp kernels for PyTorch makes IK 77× slower (1.82 → 139.59 ms)
- id: ode-policy
  note: GR00T N1.7 on a Unitree G1 with its action head replaced by a ~5M vector field (60% / 70% vs 35% / 30% on two loco-manipulation tasks)
- id: dexforesight
  note: GR00T N1.7 is the simulation base policy (49.4% → 60.5% on 11 DexJoCo tasks) and a real-robot baseline (48.3% vs 58.3%)
- id: sala
  note: GR00T N1.7 is a real-robot baseline (41.25% vs 72.50%)
- id: shape
  note: GR00T N1.7 (pretrained with ~20k h of egocentric human video) is a baseline (0.51 six-task score; 62.6% on RoboCasa GR-1)
- id: fp2
  note: GR00T N1.7 as a backbone
---

- id: vt-wm
  note: Cosmos tokenizer for the vision latents
- id: worldlabs-r2s2r
  note: GR00T N1.6 checkpoints ranked in sim vs real
- id: 3d-world-simulator
  note: Cosmos baseline and Cosmos Policy evaluated
## My Notes
