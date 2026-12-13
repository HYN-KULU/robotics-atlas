---
title: NVIDIA
group: company
sector: robotics
affiliation: GEAR lab · Seattle Robotics Lab
works:
- id: adadex
  note: CMU + NVIDIA (Yuxuan Kuang, Yufei Ye, Umar Iqbal); Hybrid Dexterous Mimicking in Isaac Gym
- id: needlework
  note: NVIDIA co-author (Yifan Hou) on a Stanford REAL Lab paper (Juntao Ren, Shuran Song)
- id: flashreinforce
  note: "NVIDIA-led (Jian Hu, Yi Dong): critic-free single-rollout asynchronous RL recipe for agentic LLMs"
- id: pyrua-coder
  note: NVIDIA co-authors (Duomin Wang, Zhen Dong) on a Peking University DAGroup paper
- id: fewer-tokens
  note: PyRUA-Lean, Peking University DAGroup with NVIDIA co-authors
- id: recova
  note: NVIDIA-led (Sifei Liu, Linxi Fan, Yuke Zhu); agent-built digital twins discover recovery skills, then a VLM monitor runs real-robot DAgger with separate task and recovery π0.5 policies
- id: real2worlds2real
  note: NVIDIA co-authors (NVIDIA lead author Xiang Xiao) with UC Berkeley, UIUC, CMU; worlds simulated in PhysX/Newton and rendered with Omniverse RTX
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
- id: dex-dagger
  note: NVIDIA GEAR (with UC Berkeley, UT Austin); post-trains GR00T 2 with compliant glove corrections
added: '2026-12-09'
models_in:
- id: dexwm-bench
  note: "Cosmos3 is one of six world models evaluated; it ignores the commanded arm (arm-side accuracy 0.48) despite strong hand geometry (0.806), but does best on one real-robot task (6/10 Stack Cups, 5/10 Fruit)"
- id: e2rua
  note: "GR00T N1.7 is a RoboDojo-Sim leaderboard baseline in Table 6 (progress 1.7)"
- id: dream-what-i-can
  note: Frozen RADIO features encode observations and subgoals for both the reachability value and the 0.1B goal-conditioned policy
- id: omniact
  note: "DreamZero (DROID) is a baseline — 10.0% on unseen sim arms, 15/20 on a real Franka, unsupported on OpenYAM"
- id: insync
  note: Cosmos3-Nano-Policy (WAM) is the second System 1 (20.6% alone → 40.8% with an InSync planner); RoboLab-120 is the main benchmark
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
