---
title: Qwen
group: company
sector: ai-lab
affiliation: Alibaba's Qwen team
models_in:
- id: flashreinforce
  note: Qwen2.5-Math-1.5B, Qwen2.5-7B-Instruct and Qwen3-30B-A3B are the trained models (math, Python tool use, ALFWorld)
- id: demo2skill
  note: Qwen 27B is the downstream robot-use agent that calls the generated thin-rim bowl skill (full task 1/11 → 8/11)
- id: spar
  note: "Unmodified Qwen3.5-9B is the base model (no action head): ~45B-token embodied CPT, Co-SFT, then multi-turn RL; PEAR's Qwen3.8-27B is the main baseline"
- id: pyrua-coder
  note: "Qwen3.8-27B (vision encoder frozen) is the base model: SFT on GPT-6 Astra traces, then multi-sim GRPO; same base as PEAR and Fast-RUA"
- id: insync
  note: Qwen3.5-4B is the System 2 planner RL-trained with InSync (EB-ALFRED 83.7%, RoboLab-120 vague 30.3% / 40.8%)
- id: simsure
  note: Qwen3.8 (served locally) is the joint-authoring agent and classifies each asset's rest type; Qwen2.5-VL-7B (LoRA) is the image-to-3D layout model
- id: self-adaptive-vla
  note: Qwen-3.5-0.8B is the VLM encoder of the base VLA (with a 340M DiT action expert)
- id: x-harness
  note: Quantized local Qwen3.6-35B/27B for zero-API edge rescue on RoboCasa365 (compiled Offline code still beats local rescue, 65.6 vs 57.3)
- id: dexforesight
  note: QwenVLA is the real-robot base policy (30.0% → 58.3% on three Sharpa-hand tasks)
- id: sala
  note: Qwen3-VL-4B is the VLM backbone; Qwen3-Embedding-4B scores language similarity for the real-world tokenizer
- id: shape
  note: Qwen3-VL-4B is the VLM backbone
- id: fast-rua
  note: Qwen3.8-27B is the base model
- id: pear
  note: Qwen3.8-27B is the base model
- id: captain
  note: Qwen 27B base model
- id: agenticroborl
  note: Qwen3.8-27B as teacher
- id: democratizing-rua
  note: Qwen3.8 open models in a unified harness
- id: zap
  note: Qwen 3.6 27B base model
- id: code-as-world
  note: 27B Qwen reasoning variant
- id: dapo
  note: Qwen2.5-32B base model
- id: sft-grpo-primer
  note: Explains the Qwen3.8-27B post-training in Fast-RUA and PEAR
- id: robota-rsi
  note: PEAR (Qwen3.8-27B) as a transfer controller
- id: worldlabs-atlas
  note: Qwen3-4B-FP8 as the text encoder
- id: rci
  note: Qwen3.5/3.6/3.8 models as the agent team
- id: spatialtom
  note: Qwen3.8-27B evaluated
- id: t-rex
  note: Qwen3VL-2B backbone for the latent and action experts
- id: flashrobo
  note: Qwen3.8-27B (PEAR) post-trained for shorter reasoning, with a Qwen3.8-27B DFlash2 drafter
- id: opendexgrasp
  note: Qwen3-VL-4B-Instruct is the vision-language backbone; replacing it with CLIP costs 14.4 SR points
added: '2026-12-09'
---

## My Notes
