---
type: paper
title: "Improving Robotic Generalist Policies via Flow Reversal Steering"
short: FRS
authors: [Andrew Tang, Andrew Chen, Andrew Wagenmaker, Chelsea Finn, Sergey Levine]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2606.13675
website: https://flow-reversal-steering.github.io
code:
categories: [foundation-model, reinforcement-learning]
keywords: [flow reversal, noise-space steering, flow matching, frozen VLA, VLA post-training, pi0.5, behavior cloning, reinforcement learning, LIBERO, DROID]
tldr: A human or VLM gives only a coarse directional action; FRS runs the frozen π0.5 flow ODE backward from that action to find its noise, then denoises it forward, so the VLA outputs a nearby action it actually knows how to do. Zero-shot it lifts 11 of 42 near-zero LIBERO tasks by ≥10 points (vs 4 for partial noising), and the recovered noises can be distilled by plain BC (DSBC) or used to seed DSRL. On a real Franka, DSBC from 10 human-steered successes raises the 6-task average by 60 points.
status: to-read
tier: B
tier_why: "Snap a coarse action to the VLA's nearby mode by flow reversal"
idea: steer-frozen-vla
added: 2026-12-10
reviewed:
cover: figs/fig1-teaser.webp
related:
  - id: anchorq
    note: Builds directly on FRS — flow-reverses the same six Cartesian directions into noise "anchors" every step and does Q-learning over them; compares against DSRL rather than using reversal only for prefill
  - id: pld
    note: The residual-RL baseline in FRS's LIBERO RL experiment is "PLD-like"; both keep the VLA frozen and learn a small policy, but PLD corrects in action space
  - id: cfgrl
    note: Cited as a guidance-based way to steer a diffusion/flow policy at sampling time; FRS steers through the starting noise instead
  - id: fp2
    note: Another frozen-π0.5 adaptation that adds a small learned layer, on the control side rather than in noise space
  - id: harness-vla
    note: Also uses a frontier model to guide a frozen VLA, but by orchestrating it through code; FRS lets the VLM speak only in coarse ±x/y/z directions
  - id: galbot-astra-policies
    note: GPT-6 Astra supervising π0.5 in its Hybrid mode — the same premise that the VLM reasons and a frozen policy produces the fine actions
  - id: forcevla
    note: Changes the π0 architecture and fine-tunes it; the opposite end from FRS's "never touch the weights"
  - id: libero
    note: Main simulation benchmark (Spatial, Object, Goal and a hard LIBERO-90 subset)
  - id: cap-x
    note: Zero-shot coding-agent control; FRS's motivation is that VLMs alone can't emit precise low-level actions
---

## Summary

**Problem.** Generalist flow VLAs (π0.5) already "know" many reasonable motions, but on a new task they rarely sample the right one. VLMs and humans know *what* to do, but can only express it coarsely ("move left, then down").

**Idea.** A flow policy is a deterministic ODE from noise to action, so it can be run **backward**. Give it a coarse reference action $a_1$, integrate its own velocity field from $t=1$ to $t=0$ to get a noise $\hat a_0$, then denoise $\hat a_0$ forward as usual. The output $\hat a_1$ is *not* the reference: integration error pushes it toward actions the VLA considers likely, so it lands on a nearby, in-distribution behaviour that keeps the reference's general direction.

**Contribution.** FRS ("flow reversal steering") is that round trip, plus three ways to use it:

| Use | What is learned | Data |
|---|---|---|
| **Zero-shot FRS** | Nothing | A human or Gemini-ER-1.6 picks a Cartesian direction every chunk |
| **DSBC** (Diffusion Steering via BC) | Small policy that outputs FRS noises | 10–18 successful steered rollouts per task, or reversed teleop demos |
| **DSRL + FRS** | DSRL noise policy | FRS rollouts prefill the replay buffer + auxiliary BC loss |

The VLA's weights are never changed.

{{video: https://flow-reversal-steering.github.io/static/videos/section_vids/0_Preview.mp4 caption="Project page: preview"}}

![Paper Fig. 1: semantic reasoners steer a generalist flow policy by passing coarse actions through the flow in reverse.](figs/fig1-teaser.webp)

## Method

![Paper Fig. 2: (1) a human or VLM picks a coarse reference, (2) flow reversal + denoising projects it onto the generalist's actions, (3) the expert noises feed DSBC or DSRL.](figs/fig2-overview.webp)

### Flow reversal: the core trick

A flow VLA samples actions by Euler steps $a_{t+h} = a_t + v_\theta(a_t, t \mid o)\,h$ from noise ($t=0$) to action ($t=1$). FRS runs the **same** network the other way:

$$a_{t-h} \leftarrow a_t - v_\theta(a_t, t \mid o)\,h, \quad t \in \{1, 1-h, \dots, h\}$$

giving $\hat a_0 = \mu_\theta^{-1}(a_1, o)$, then $\hat a_1 = \mu_\theta(\hat a_0, o)$.

- With $h \to 0$ the round trip reconstructs $a_1$ exactly. With the 10 steps used in the paper ($h = 0.1$, OpenPi's default), it doesn't, and that's the point.
- **Not partial noising.** Forward diffusion mixes $a_1$ with fresh Gaussian noise and "rapidly destroys the information"; reversal finds the specific noise that deterministically maps to the reference (paper Fig. 4).
- No extra compute beyond a second denoising pass; nothing is trained.

{{viz: viz/flow-reversal-toy.html height=820 caption="Interactive toy of flow reversal on a three-mode 2D policy (Illustrative · not paper data)"}}

### The coarse-action interface

![Paper Fig. 3: arrows are directional references, dots the steered π0.5 actions; black are unsteered samples. Steered actions bend toward scene affordances (e.g. toward the bowls).](figs/fig3-cardinal-steering.webp)

| | Human | VLM (Gemini-ER-1.6) |
|---|---|---|
| Input | W/A/S/D/Q/E keys | Third-person image with a plumb line |
| Output | One direction per chunk | JSON: reasoning, `fine` flag, direction in {−1, 0, 1}³, "more"/"less" |
| "Defer" | Yes | `fine` = true → use base policy |
| Reference chunk | Direction via IK, repeated 5×, tiled to 15 steps; the tiled tail's noise is replaced by N(0, I) | same |

The direction itself is useless if executed directly (Sec. 5.2). It's only a hint for the VLA's own action prior.

### From steering to learning

- **DSBC.** Treat $(o, \hat a_0)$ pairs from successful FRS rollouts as expert data and run BC on a small noise policy. At test time it works like a DSRL actor: output a noise, let the frozen VLA denoise it. In LIBERO it predicts a single 7-D noise, repeated along the chunk, tanh-clipped to [−5, 5].
- **Offline DSBC.** Reverse *existing* teleop actions into noises and train on those. No online check that the noises reconstruct well.
- **DSRL + FRS.** Add a DSBC loss on successful FRS rollouts to the DSRL actor loss, and put FRS rollouts in the replay buffer.

{{video: https://flow-reversal-steering.github.io/static/videos/section_vids/1_ZeroShot_FRS.mp4 caption="Project page: zero-shot FRS"}}

## Key Results

Setup: π0.5-LIBERO on LIBERO-90 (not trained on it); π0.5 trained only on LIBERO-90 (Jain et al.) for Spatial / Object / Goal; π0.5-DROID on a real Franka. 50 trials per task in sim, 20 on the robot, Wilson intervals.

| Experiment | Result (stated in text) |
|---|---|
| Zero-shot, 42 tasks where base ≤2% | FRS lifts **11** by ≥10 pts; partial noising 4, sample-and-rank 3 |
| Executing the VLM's directions directly | "Ineffective" |
| Oracle-steered FRS, LIBERO-90 | 30.8% → **50%** (oracle itself 93.9%) |
| Same, 62-task hard subset | 4.5% → **33.7%** (VLM steering: 11.1%) |
| Offline DSBC, 89 LIBERO-90 tasks | 30% → **40%** |
| DSBC (15 tasks) | Matches zero-shot FRS, beats standard BC on the same data |
| DSRL + FRS, 10 hard tasks | Naive DSRL ends ~30%; DSRL + FRS "significantly higher" from **one** FRS success (no number given) |
| Real, 6 DROID tasks | DSBC from 10 human-FRS successes: **+60 pts** average; standard BC "completely fails" |
| Real, hang towel | 5% → 50% (DSBC) → **80%** (2 rounds × 10 rollouts of policy-gradient RL) |
| Cost | DSBC: ~1 GB GPU memory, under a minute of training |

{{viz: viz/results.html height=560 caption="Every number the paper states in its text, by experiment"}}

![Paper Fig. 8: real-world results on six DROID tasks (base π0.5, standard BC, zero-shot human FRS, DSBC).](figs/fig8-real-droid.webp)

{{video: https://flow-reversal-steering.github.io/static/videos/section_vids/2_DSBC.mp4 caption="Project page: DSBC"}}

{{video: https://flow-reversal-steering.github.io/static/videos/section_vids/3_DSRL-FRS.mp4 caption="Project page: DSRL + FRS"}}

## What Noise Space Looks Like (App. B–C)

The appendix is the most useful part for understanding *why* this works.

- **Unlikely actions → large noises.** Reversing LIBERO-90 ground-truth (out-of-distribution) actions gives noise norms of 8.793 at 10 steps, vs 3.733 for the policy's own samples. Zero-shot VLM-FRS noises sit at 9.774 ± 2.785.
- **Steps trade fidelity for plausibility.** More steps → lower reconstruction MSE but a larger, less likely noise (OOD: 6.542 at 5 steps → 11.895 at 100). The 7-D toy in App. B.1 shows fewer steps also move actions further and raise their log-density more. The authors conjecture integration error is what pushes actions toward high density.
- **Good noise regions are wide.** Adding σ = 0.1 Gaussian noise to the FRS noise changes nothing; σ = 1 or 2 *substantially boosts* success.
- **Structure barely matters.** Averaging the noise (or the reference action) across the chunk and repeating it is fine; padding-dimension noises can be resampled.

## Limitations (per the authors)

There is no limitations section; the discussion only says "some parts are limited". Scattered caveats:

- The VLM interface is a simple axis-aligned direction plus "more/less"; precise tasks (hang tape) need offline DSBC from teleop instead.
- Offline DSBC doesn't guarantee the reconstructed actions are free from error.
- Querying a human or VLM every chunk is expensive, which is why they distil.
- On the hardest tasks zero-shot FRS gets only 8%, and one success can take up to 50 trials.

## Claude's Take

> [!claude] The "snap to a nearby mode" is a property of the learned field, not of reversal itself
> In an exact flow (the toy above), reversal plus the same number of forward steps would reproduce the reference. Displacement comes only from Euler error at finite K, and what it does depends on the field's shape. In my toy, a reference far from the data is pulled in, but one sitting in the gap between two modes drifts toward the gap. The paper's Fig. 3 shows real π0.5 bending toward affordances, so the learned field does more of the work than the math alone guarantees. That makes K a real hyperparameter, and the paper only ever uses 10.

> [!claude] The σ = 1–2 result undercuts "finds the exact right noise"
> If adding unit-variance noise to the FRS noise *improves* success (App. C.3), FRS mostly picks a *region* of noise space, and the VLA's prior does the rest. That's consistent with DSBC predicting a single averaged 7-D noise and still working, and with the large norms (≈9–10) of VLM-FRS noises. A cheaper baseline — sample several noises around the reversed one and pick by the reference — would be worth seeing.

> [!claude] The headline numbers are the RL and real-world ones, and some aren't in the text
> Zero-shot FRS is a modest lift on average (the 42-task count is the strong stat). The large gains come after distillation or RL: +60 points real-world, 5 → 80% on towel. But Fig. 5–7 values aren't written out, and the abstract's "up to 95%" has no matching sentence in the body.

> [!claude] Where the steerer's quality caps you
> Even a 93.9% oracle only gets FRS to 50% on LIBERO-90. Coarse references lose information, and reversal can't add it back. FRS is best read as a cheap way to get the *first* successes on a task, which is exactly what [[anchorq]] then exploits by keeping the anchors as its RL action space.

> [!question] Which result is the abstract's "up to 95%"?
> The abstract says DSBC gives "up to 95% absolute task success rate boosts". No sentence in the body states a 95-point gain; it presumably comes from one real-world task's bar in Fig. 8 (bread or plate?).

> [!question] Final numbers for DSRL + FRS
> On the 10 hard tasks the text only says "significantly higher" than DSRL's ~30% (3 seeds each; the Robometer baseline has 1). The final success rate itself is only in the Fig. 7 plot.

## Discussion Log

- **2026-12-10**: Initial write-up.

## My Notes

## Related Work to Read

- **DSRL** — Wagenmaker et al. 2025, "Steering Your Diffusion Policy with Latent Space Reinforcement Learning" (arXiv 2506.15799). The noise-policy RL that DSBC and DSRL + FRS build on. Not in the library yet.
- **UniSteer** — concurrent work that also inverts human actions to noise for RL.
- **GenPO** — inverts actions through the flow to estimate likelihoods for policy gradients.
- **Yoneda et al., "To the Noise and Back"** and **Wang et al., "Inference-Time Policy Steering through Human Interactions"** — the partial-noising (forward diffusion) steering baselines.
- **Robometer** — the VLM reward model used as the dense-reward RL baseline.

## TODO

- [ ] Read the Fig. 5–7 bar values off the PDF to resolve the two questions above
- [ ] Add DSRL to the library and link it from here and [[anchorq]]
