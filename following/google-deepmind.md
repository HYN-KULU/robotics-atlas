---
title: Google DeepMind (Gemini)
group: company
sector: ai-lab
works:
- id: x-harness
  note: Google-led harness study; Gemini 4 Argon, 3.8 Flash and 3.5 Flash-Lite are three of the six VLMs (Flash is the "weak coder" in most studies, Argon writes the real-robot code)
- id: code-as-policies
  note: Robotics at Google
models_in:
- id: articraft
  note: Gemini 3.1 Pro is the third coding backend (287 kept assets) and appears in the model ablation
- id: recova
  note: Gemini 3.8 Flash is the real-robot monitor (completion, intervention, restoration and requirement queries on four camera views)
- id: insync
  note: Gemma-4-E4B-it is the second System 2 planner (EB-ALFRED 55.7% SFT → 80.7% with InSync)
- id: abc
  note: ABC-VLA is built on Gemma 3 4B (SigLIP + Gemma decoder), finetuned end-to-end with a pooled-adaLN DiT head
- id: gap
  note: Gemini-3.1-Flash-Lite runs all GaP (and CaP-X baseline) agents; graph generation <30 calls, about $0.01
- id: robocodeverse
  note: Gemini 3.8 Flash and Gemini 4 Argon (plus Hydrogen/Neon/Carbon) write the articulated-asset programs and judge them (Argon 51.0% verified delivered assets)
- id: frs
  note: Gemini-ER-1.6 is the VLM that picks coarse directions for zero-shot steering
- id: solve
  note: Gemini 4 Argon as an alternative agent model (30/49 on the public RoboDojo subset, no changes)
- id: cap-x
  note: Gemini models evaluated on CaP-Bench
- id: code-as-world
  note: Gemini-3.1 Flash as a baseline
- id: embodiverse
  note: Gemini 4 Neon and Carbon evaluated
- id: spatialtom
  note: Gemini4-Argon evaluated
- id: force-policy
  note: Gemini 3 Pro labels the interaction-frame type from the first image
added: '2026-12-09'
---

## My Notes
