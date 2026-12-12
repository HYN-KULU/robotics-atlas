---
type: paper
title: "A Water-Hydraulic, Electronics-Free Robotic Hand for Remote Manipulation with Adjustable Transmission-path Compliance"
short: Water-Hydraulic Hand
authors: [Yuki Nakamura, Tomoyuki Noda, Yoshihiro Nakata]
year: 2026
venue: Humanoids 2026
arxiv: https://arxiv.org/abs/2611.39716
website:
code:
categories: [robot-hardware, dexterous-manipulation]
keywords: [robot hand hardware, hydraulic actuation, remote manipulation, compliance control, variable stiffness, electronics-free, hazardous environments, teleoperation]
tldr: "A three-finger, 7-DoF hand with no electronics at all: a remote pump pushes water through 1 mm-bore tubes up to 50 m long into piston–cylinder joints. Injecting air into the line upstream softens it: at 0.5 MPa initial pressure, High air cuts the pressure gradient ~7× (0.0279 → 0.00377 MPa/mm on 50 m), but only ~1.7× at 1.5 MPa. Fingertip force reaches 144 N at 7.5 MPa; bolt, power-tool and 10 kg toolbox demos and an unbroken egg under High air are qualitative."
status: to-read
tier: B
tier_why: "Niche hardware for hazardous remote handling; the 'air as a compliance knob' idea is neat but evaluated on one finger joint, with manual valves"
added: 2026-12-12
reviewed:
cover: figs/fig1-hand.webp
related:
  - id: brick-but-agile
    note: The other hand-hardware paper added the same day; BBA optimizes access and size, this one force and robustness (144 N vs 3.3 N fingertip force)
  - id: adaptive-compliance-policy
    note: Both make compliance a tunable quantity; ACP sets stiffness in software per action step, here it is set physically by air volume in the hydraulic line
  - id: force-modulated-dexterity
    note: Compliance for teleoperated dexterous hands, done in the controller with force sensing; this hand gets compliance with no sensors at all
---

## Summary

Remote manipulation in hazardous sites (the motivating example is Fukushima Daiichi) needs a hand that can both **grip hard** (tools, bolts, handles) and **give way** when the object or environment pushes back. It must also survive water, debris and contamination, which argues against putting motors, sensors or circuits in the hand.

The hand uses **hydrostatic transmission (HST)**:

- A pump and valve unit sit in a safe location.
- Pressure travels through long, thin water tubes (OD 2 mm, ID 1 mm; 20 m or 50 m) to piston–cylinder joints in the hand.
- A return spring extends each joint.

There are **no electronics in the hand**.

The new knob is **compliance via air in the line**. Air is injected upstream of the water (Low = a 2 m air front, High = 4 m, ~9.8 / 19.6 mL nominal), separated from the actuator by a length of tube. Compressed air makes the transmission softer; flushing it out with water makes it stiff again.

![Paper Fig. 1: the electronics-free water-hydraulic hand](figs/fig1-hand.webp)

## Method

| Component | Design |
|---|---|
| Hand | 3 fingers in a 1-vs-2 opposing layout; 7 actuated DOFs (3/3/1); 0.51 kg (Fig. 2) |
| Finger base joint | 101° flexion, 21° extension; designed 9.2 N·m → 110 N fingertip force at 5 MPa (83 mm lever) |
| Transmission | Water, design operating point up to 5 MPa; one tube per joint |
| Compliance | Air injected through valve V3 / V4 into a 10 m larger-bore (ID 2.5 mm) section; removed by flushing via V6. All valves are operated by hand |

![Paper Figs. 2–3: hand and finger dimensions; one finger's HST loop (pump, control valves, long tube, finger cylinders)](figs/fig2-3-finger-and-hst.webp)

![Paper Fig. 4: air injection upstream of the water, separated from the actuator by the main tube](figs/fig4-air-injection.webp)

**Test protocol.**

- **Setup.** One finger's base joint; the line is sealed at an initial pressure of 0.5, 1.0 or 1.5 MPa.
- **Load.** A linear actuator pushes the fingertip 10 → 50 mm and back, logging force, tube pressure and position at 20 Hz.
- **Metrics.** Least-squares slopes over the whole loop: force slope <i>k</i><sub>F</sub> (N/mm) and pressure gradient <i>g</i><sub>P</sub> (MPa/mm), with <i>C</i><sub>P</sub> = 1/<i>g</i><sub>P</sub>.
- **Order.** Conditions were run in a fixed order (not randomized), one run each.

## Key Results

{{viz: viz/air-compliance.html height=560 caption="Pressure gradient and compliance across tube length, air setting and initial pressure (paper Fig. 7, Table III)"}}

| Tube | Air | Mean <i>g</i><sub>P</sub> (MPa/mm) | Mean <i>C</i><sub>P</sub> (mm/MPa) | <i>k</i><sub>F</sub> range (N/mm) |
|---|---|---|---|---|
| 50 m | No | 0.0277 ± 0.0005 | 36.1 | 0.409–0.568 |
| 50 m | Low | 0.0140 ± 0.0061 | 84.6 | 0.177–0.262 |
| 50 m | High | 0.0101 ± 0.0062 | 140.8 | 0.127–0.199 |
| 20 m | No | 0.0315 ± 0.0015 | 31.8 | 0.503–0.595 |
| 20 m | Low | 0.0167 ± 0.0079 | 73.5 | 0.193–0.337 |
| 20 m | High | 0.0115 ± 0.0070 | 126.9 | 0.125–0.237 |

(± is the spread over the three initial pressures, not repeat-trial uncertainty. Table III.)

- **Force.** 100 N at 5 MPa (91% of the 110 N design value); 144 N at 7.5 MPa.
- **Recovery.** After flushing the air out, no-air <i>C</i><sub>P</sub> on the 20 m line returns close to baseline (33.5 / 31.2 / 30.7 → 31.9 / 30.4 / 30.2 mm/MPa at 0.5 / 1.0 / 1.5 MPa). The authors call this a "recovery tendency" from one cycle.
- **Egg.** At 1.2 MPa, No air: the egg breaks at ~3 s (the force trace peaks just above 40 N). High air: the finger yields to the imposed motion and the egg survives. One run each, timings not matched.
- **Three-finger demos (No air, 50 m tube).** Pick up an M8 bolt, grip a 1.5 kg power tool, hook and hold a 10 kg toolbox handle. Qualitative.

![Paper Fig. 9: egg under No air (breaks) vs High air (finger yields); load-actuator force and position traces](figs/fig9-egg.webp)

![Paper Fig. 10: bolt pickup, power-tool grasp and toolbox-handle hook through a 50 m tube](figs/fig10-tasks.webp)

## Limitations (per the authors)

- **Unmeasured air.** Air amount and air–water interface position are set visually and change together. Mixing during pressurization isn't measured, which limits reproducibility.
- **Hysteresis.** Piston friction and hysteresis mean <i>k</i><sub>F</sub> is an empirical descriptor, not a stiffness. There is also no pressure–volume model separating air compression from tube expansion, water compressibility and dead volume.
- **Possible drawbacks of air.** Slower response, hysteresis, temperature sensitivity, and dependence on where the air sits in the tube.
- **No environmental testing.** Thermal behaviour, sealing, submersion, impact, radiation and dynamic transmission loss are untested, even though they motivate the design.
- **Manual operation.** Valves and air removal are manual; the max-force test's configuration and repeat variability aren't documented.

## Claude's Take

> [!claude] The knob is coupled to grip pressure, and that's the number to remember
> High air gives ~7× more compliance than No air at 0.5 MPa, but only ~1.7–1.8× at 1.5 MPa, because trapped air is already compressed at higher pressure. So you can't have "soft and strong" at the same time. The softest setting exists only at low grip pressure, and the 144 N headline is a No-air, 7.5 MPa number. The paper reports both facts but never puts them side by side.

> [!claude] One finger joint carries all the quantitative evidence
> Every number is from the base joint of one finger, one run per condition, in a fixed order. The three-finger hand appears only in qualitative demos, all under No air. Compliance is never shown on the full hand, which is the configuration where it would matter (conforming to a tool, the egg in a real grasp).

> [!claude] The honest framing is a strength
> The authors repeatedly decline to over-claim: <i>k</i><sub>F</sub> "is not a stiffness", the egg demo "does not quantify contact-force reduction", recovery is a "tendency". Table I also concedes that Miyamoto et al. already combined remote actuation, an electronics-free hand and fluid-path compliance. The contribution is integrating it with a high-pressure opposing hand and 50 m lines.

> [!claude] Why it is in this library
> It doesn't touch learning, but it is a clean reminder that compliance can live in the hardware rather than the policy. That is the opposite design choice to the force-as-output line ([[force-policy]], [[adaptive-compliance-policy]]), which needs sensors and a fast controller in the hand.

## Discussion Log

- **2026-12-12**: Initial write-up.

## My Notes

## Related Work to Read

- SHAPE (Nakamura et al., arXiv 2607.17054): sensorless position estimation of a remote water-hydraulic actuator through a long tube. This is the model the authors want for closed-loop compliance.
- Miyamoto et al. (2011): hydraulic laparoscopic retractor with clip-based compliance, the closest prior system.

## TODO

- [ ] If remote hydraulic hands come up again, check whether SHAPE's model makes the air setting controllable in closed loop
