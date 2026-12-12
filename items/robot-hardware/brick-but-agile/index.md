---
type: paper
title: "Brick But Agile: A Compact, Modular Anthropomorphic LEGO Dexterous Hand for Education and Research"
short: Brick But Agile
authors: [Renjun Gao, Cheng Li, Yuhang Hu, Xiaolei Ren, Guyue Zhou]
year: 2026
venue: arXiv
arxiv: https://arxiv.org/abs/2611.39594
website: https://bba.renjun.one/
code:
categories: [robot-hardware, dexterous-manipulation]
keywords: [dexterous hand, robot hand hardware, LEGO, tendon-driven, underactuation, open-source hardware, teleoperation, MuJoCo, GRASP taxonomy, robotics education]
tldr: "A human-size (18.4 cm) five-finger hand built only from standard LEGO parts: 8 LEGO motors drive 18 joint axes through tendons, a geared thumb and a shared spread linkage, with passive PIP–DIP coupling and rubber-band return. It reproduces all 33 GRASP types, scores 10/10 on the Kapandji test and holds 2.35 kg, but fingertip force is only 3.30 N on average; single-RGB-camera teleop succeeds 10/10 on four grasp tasks, and a MuJoCo model takes the same 8 commands."
status: to-read
tier: B
tier_why: "Accessible hand hardware for teaching and cheap data collection; no new idea for manipulation learning, and 3.3 N fingertip force limits research use"
added: 2026-12-12
reviewed:
cover: figs/fig1-overview.webp
related:
  - id: water-hydraulic-hand
    note: The other hand-hardware paper added the same day, at the opposite end of the force range (144 N vs 3.3 N fingertip force)
  - id: do-as-i-do
    note: Both retarget monocular human hand video (MANO) to a robot hand; BBA does it live for teleoperation, Do as I Do offline for trajectories
  - id: dex-dagger
    note: Another way to drive a dexterous hand from a human hand, with a joint-matched force-feedback glove instead of a camera
---

## Summary

Open-source dexterous hands (LEAP, RUKA, ORCA, Aero Hand Open) still need 3D printing or custom parts. **Brick But Agile (BBA)** is built entirely from off-the-shelf LEGO: Technic mechanisms, System-brick enclosure, LEGO Powered Up motors and two SPIKE hubs running Pybricks. The authors call it the first LEGO dexterous hand.

The hard part is fitting a five-finger, human-size hand inside LEGO's discrete 8 mm geometry:

| | BBA | Educational SoftHand-A (the earlier LEGO hand) |
|---|---|---|
| Digits | 5 | 4 |
| Finger module | 104 × 16 mm | 145 × 30 mm |
| Hand length | 18.4 cm (human 17.9–19.2) | ~29.4 cm (authors' estimate) |
| Actuators | 8 | 2 |

![Paper Fig. 1: assembly, teleoperation and the exploded architecture](figs/fig1-overview.webp)

## Method

**Actuation: 8 motors for 18 joint axes.**

| Input | Count | Mechanism |
|---|---|---|
| Finger flexion | 4 (one per non-thumb finger) | One primary tendon per finger drives MCP, PIP and DIP; a passive tendon couples PIP:DIP at ~1:1; LEGO rubber bands extend |
| Thumb | 3 | CMC opposition via a 20:12 gear pair; MCP and IP by tendons; IP axis inclined 60° toward the palm |
| Spread | 1 | A three-branch four-bar linkage abducts index (one way) and ring and little (the other); the middle finger is fixed |

- **Staged closing.** The MCP joint hits its ~90° stop first; further tendon take-up flexes PIP and DIP. When a segment is blocked by contact, the rest keep closing, so fingers wrap around objects.
- **Robust to pulling.** No LEGO connection in a finger is oriented along its long axis, so a pull doesn't separate the bricks.
- **Thumb gear.** The 12-tooth integral-axle gear (part 24014) is described as the only standard LEGO gear that fits the four-stud-thick hand.

![Paper Fig. 3: joint layout, spread and thumb motions, tendon routing (blue primary, purple PIP–DIP coupling, white return bands)](figs/fig3-mechanisms.webp)

**Software.**

- **Command space.** One 8-D vector, normalized to [0, 1], is calibrated to motor positions. The IP target compensates for MCP angle, because thumb MCP motion changes the IP tendon path.
- **Control rate.** The host sends targets every 20 ms over USB.
- **Teleoperation.** One RGB camera and HaMeR give MANO joint rotations. Four calibration poses (flat, fist, full spread, opposition) map finger curl, inter-finger spread and thumb posture to the 8 commands.
- **Simulation.** A MuJoCo model explicitly simulates the tendons, the passive coupling cables and the return bands (measured 27.45 N/m). It accepts the same 8 commands as the hardware.

## Key Results

| Test | Result |
|---|---|
| GRASP taxonomy | 33/33 types |
| Kapandji (thumb opposition) | 10/10 |
| Fingertip force (mean of max, 4 fingers) | 3.30 N (index 3.8, middle 3.3, ring 3.0, little 3.1) |
| Thumb–index pinch | 2.94 N max over 3 trials |
| Static payload (< 15° MCP opening) | 2.35 kg; exceeds 15° at 3.0 kg (Allegro Xella: 2.2 kg on the same test) |
| Repeatability (80 endpoints) | All encoder errors within ±2°; fingertip RMS scatter 0.24–1.21 px |
| Vision teleop: can, two-finger ball, power ball, 1×2 brick pinch | 10/10 each |

{{viz: viz/hand-comparison.html height=520 caption="BBA vs other hands: length, actuation and range of motion (paper Fig. 2, Tables I–II)"}}

![Paper Fig. 10: all 33 GRASP taxonomy grasps on the physical hand](figs/fig10-grasp-taxonomy.webp)

{{video: https://www.youtube.com/watch?v=5xISI4edtag caption="Project video"}}

## Limitations (per the authors)

- The paper has no explicit limitations section.
- Payload is limited by elastic deflection across brick connections: past 2.35 kg the MCP opens more than 15°.
- The middle finger has no lateral motion, and spread is shared across fingers: one motor drives index, ring and little together.

## Claude's Take

> [!claude] The contribution is access, not dexterity
> What's new is that a human-size five-finger hand can be built and modified from parts a school already owns, with editable BrickLink Studio files and a matched MuJoCo model. Nothing here changes how dexterous policies are learned. Read it as infrastructure for teaching and for very cheap prototyping.

> [!claude] 33/33 grasps and 10/10 Kapandji are posture tests, not strength tests
> Both measure whether the hand can *reach* a configuration. At 3.3 N per fingertip, many of the 33 grasps will only hold light objects. The 2.35 kg payload is a static hook on a bag strap, not a grip against slip. The paper compares payload with Allegro Xella but never compares force.

> [!claude] The "≈ Allegro payload" comparison is the number most likely to be misread
> Both hands were measured with the same bag-strap, 15°-MCP-opening criterion, but that test loads the structure and the tendon tension, not grip. It shows the bricks don't come apart; it doesn't show the hand can do what an Allegro does.

> [!claude] The teleop result is easy, by design
> Four grasps, base fixed, object initially supported, 10 trials each, with no arm motion and no dynamic task. The 1×2-brick pinch is the most informative of the four, since it requires fingertip-to-fingertip accuracy on a ~16 × 8 mm object.

> [!claude] Sim–real command parity is the most useful piece for learning
> The MuJoCo model reproduces the tendon transmission rather than position-controlling each joint. Combined with HaMeR teleop logging, that gives a full data loop: demos and sim in the same 8-D action space. Whether sim-trained policies transfer is not tested.

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## Related Work to Read

- Educational SoftHand-A (Lepora et al., IROS 2025): the earlier LEGO hand, built on soft synergies.
- RUKA / Ruka-v2, ORCA, Aero Hand Open: the 3D-printed open hands BBA compares against.

## TODO

- [ ] Check whether the BrickLink Studio files and the MuJoCo model are actually released (the project page links the paper and video, but no code repo was visible)
