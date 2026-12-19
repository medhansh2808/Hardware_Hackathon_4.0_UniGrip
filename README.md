<div align="center">

# UniGrip

### Human Intent. Robotic Reflexes.

**Tactile-aware robotic manipulation through compliant mechanics, capacitive sensing and vision-based shared autonomy.**

![ESP32-S3](https://img.shields.io/badge/ESP32--S3-Embedded_Control-333333?style=flat-square)
![KiCad](https://img.shields.io/badge/KiCad-Hardware_Design-314CB0?style=flat-square)
![OpenCV](https://img.shields.io/badge/OpenCV-Computer_Vision-5C3EE8?style=flat-square)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Hand_Tracking-0097A7?style=flat-square)

**Team 35 — Schottky**

Dhruva Likhite · Kartik Tagore · Medhansh Abhilash · Shreyas Punde

PCB Cupid Hardware Hackathon 4.0

[Overview](#overview) · [Architecture](#system-architecture) · [Hardware](#hardware) · [Software](#software) · [Documentation](#documentation) · [Development](#development-status)

</div>

---

## Overview

Humans rely on their sense of touch to manipulate objects of
different shapes, sizes and fragility. Conventional position-controlled
robotic grippers, however, often execute motion commands with limited
awareness of physical contact.

UniGrip explores an accessible approach to tactile-aware robotic
manipulation by combining underactuated mechanisms, passive mechanical
compliance, custom capacitive sensing and embedded shared autonomy.

A conventional laptop webcam captures the operator's hand gestures.
The embedded controller is designed to interpret tactile feedback
and regulate further grasp closure independently of the operator's
requested motion.

**The human provides the intent. The robot regulates the interaction.**

<div align="center">

| 3 | 2 | 1 |
| :---: | :---: | :---: |
| Articulated fingers | Servo actuators | Tactile fingertip |

</div>

## Design Philosophy

UniGrip is built around three complementary principles:

| Principle | Approach |
| --- | --- |
| Mechanical intelligence | Passive compliance and underactuation reduce mechanical and control complexity. |
| Tactile intelligence | Custom capacitive sensing provides local information about fingertip compression. |
| Shared autonomy | Human motion commands are combined with local contact-aware control. |

Rather than independently actuating and instrumenting every finger,
UniGrip investigates how useful manipulation can be achieved with
minimal sensing and actuation hardware.

## System Architecture

The following diagram describes the intended integrated system.

```mermaid
flowchart TD
    A[Operator Hand Gestures] --> B[Laptop Webcam]
    B --> C[OpenCV and MediaPipe]
    C --> D[Motion Retargeting]
    D --> E[USB Serial]
    E --> F[Glyph ESP32-S3]
    F --> G[Grasp Controller]
    F --> H[Wrist Controller]
    G --> I[Grasp Servo]
    H --> J[Wrist Servo]
    I --> K[Underactuated Mechanism]
    K --> L[Object Interaction]
    L --> M[Capacitive Fingertip]
    M --> G
    F --> N[Telemetry Dashboard]
```

Vision processing runs on the host laptop, while tactile acquisition,
motion limits and contact-aware intervention are designed to run
locally on the ESP32-S3.

This separation reduces dependence on host-side communication and
vision inference for physical interaction control.

## Hardware

### Mechanical Design

The mechanical architecture consists of three articulated fingers
driven by a shared grasp actuator.

Two passive adaptive fingertips accommodate object geometry, while
a third instrumented fingertip measures local compression through
a custom capacitive sensing mechanism.

A second actuator is dedicated to wrist rotation.

The first accepted manufacturing components are available
in the repository:

- [Large transmission gear](hardware/mechanical/stl/transmission/large_gear.stl)
- [Small transmission gear](hardware/mechanical/stl/transmission/small_gear.stl)
- [Gear support](hardware/mechanical/stl/transmission/gear_support.stl)

[Explore the mechanical design →](hardware/mechanical/README.md)

### Electronics

| Component | Function |
| --- | --- |
| Glyph ESP32-S3 | Embedded sensing and control |
| MG995 servo × 2 | Grasp and wrist actuation |
| MP1584 buck converter × 2 | Servo power regulation |
| Custom electrode PCBs | Capacitive tactile sensing |
| Adaptive PLA fingertips | Passive mechanical compliance |

### Capacitive Tactile Sensor

<div align="center">
<img src="assets/renders/tactile_sensor_pcb.png" width="750" alt="UniGrip capacitive fingertip PCB layout"/>
<br/>
<em>Custom capacitive fingertip PCB — KiCad design preview.</em>
</div>

The sensing mechanism uses two conductive electrodes separated by
a mechanically variable gap.

As the fingertip compresses during contact, the electrode separation
changes, producing a corresponding change in capacitance.

The ideal parallel-plate relationship is:

$$
C = \frac{\varepsilon_0 \varepsilon_r A}{d}
$$

where:

- C is capacitance.
- A is the effective overlapping electrode area.
- d is the electrode separation.
- ε₀ is the permittivity of free space.
- εᵣ is the relative permittivity of the dielectric.

The measured signal is intended to provide a calibrated indication
of local fingertip compression, rather than a direct measurement
of absolute grasp force.

The PCB design includes custom electrode geometry, dedicated sensing
and ground connections, mechanical mounting interfaces and
project-local KiCad libraries.

[Explore the PCB design files →](hardware/electronics/tactile_sensor/)

## Software

The planned software architecture consists of the following modules.

| Module | Responsibility |
| --- | --- |
| Embedded firmware | Sensor acquisition, filtering, PWM and motion limits |
| Vision teleoperation | Hand tracking and gesture retargeting |
| Calibration | Sensor baselines, actuator limits and grasp profiles |
| Shared autonomy | Contact-aware arbitration of motion commands |
| Skill replay | Contact-conditioned execution of recorded actions |
| Telemetry | Real-time visualization and experimental logging |

### Tactile-Aware Shared Autonomy

The implemented firmware controller limits further grasp closure when a calibrated
compression target is reached, even when the operator requests
additional closure.

This approach combines human intent with local tactile feedback,
rather than relying exclusively on position-based teleoperation.

## Documentation

The repository is organized to support engineering review,
reproduction, manufacturing and further development.

### Start Here

| Resource | Description |
| --- | --- |
| [Documentation Index](docs/README.md) | Central navigation for technical documentation |
| [Hardware Index](hardware/README.md) | Mechanical and electronic design resources |
| [Tactile Sensor PCB](hardware/electronics/tactile_sensor/) | Native KiCad project and custom libraries |
| [PCB Design Notes](hardware/electronics/tactile_sensor/DESIGN_NOTES.md) | Original fingertip PCB design documentation |
| [Geometry Checks](hardware/electronics/tactile_sensor/geometry_checks.txt) | Existing PCB geometry verification records |
| [Capacitive Sensing](docs/capacitive_sensing.md) | Operating principle, calibration and limitations |

### Engineering Resources

| Resource | Description |
| --- | --- |
| [Firmware](firmware/) | ESP32-S3 controller |
| [Host utilities](host/) | Control and diagnostics |
| [Vision station](station/) | Webcam teleoperation |
| [Controller PCB](hardware/electronics/controller/) | Editable KiCad source |
| [Final tactile PCB](hardware/electronics/tactile_sensor_final/) | Fixed and moving electrodes |
| [Fabrication](hardware/electronics/fabrication/) | Manufacturing files |
| [UG6 mechanics](hardware/mechanical/UG6/) | Mechanical engineering |
| [Wrist](hardware/mechanical/wrist/) | Wrist mechanism |
| [Test evidence](evidence/firmware/reproduced/) | Reproduced validation |
| [Technical documentation](docs/) | Engineering documentation |

## Experimental Evaluation

| Metric | Result |
| --- | --- |
| Firmware regression checks | 114 passed, 0 failed |
| JSONL validation | 2987 valid messages |
| Simulated control cycle | PASS |
| Telemetry probe | 60 samples |
| Controller frequency | 100 Hz |

The simulated tactile controller limited a requested grasp
command of 800 to 309 after detecting contact.

These are normalized controller commands, not measured
physical forces or servo angles.

To reproduce from the repository root:

    make -C tests/firmware test sim_device
    python3 host/check_sim.py
    python3 host/probe.py --sim tests/firmware/sim_device

Physical hardware validation remains pending.

## Development Status

| Subsystem | Status |
| --- | --- |
| Controller PCB | Source integrated |
| Tactile PCB | Final revision integrated |
| Fabrication files | Integrated |
| Mechanical design | UG6 documented |
| Wrist mechanism | Reinstated and submitted for printing |
| Firmware | v0.2.0 integrated |
| Firmware tests | 114/114 passed |
| Simulated tactile protection | Passed |
| Vision station | Application source integrated |
| Physical commissioning | Pending validation |
| Integrated manipulation | Pending validation |

CAD redistribution and third-party runtime assets
remain subject to licensing review.


---

<div align="center">

### Schottky — Team 35

**Dhruva Likhite · Kartik Tagore · Medhansh Abhilash · Shreyas Punde**

PCB Cupid Hardware Hackathon 4.0

**UniGrip — See. Feel. Adapt.**

</div>

## FirmGen-Assisted Firmware Development

FirmGen was used to iteratively develop ESP32-S3 firmware for UniGrip, including capacitive tactile sensing, servo control, communication watchdogs and safety interlocks.

| Deliverable | Link |
|---|---|
| Generated firmware | [Source](firmgen/unigrip_control/) |
| Firmware architecture | [Documentation](firmgen/unigrip_control/firmware/docs/overview.md) |
| Unit tests | [Tests](firmgen/unigrip_control/firmware/tests/) |
| Build verification | [Build report](firmgen/unigrip_control/.firmgen/verification/build.json) |
| Development evidence | [FirmGen evidence](firmgen/evidence/) |

ESP32-S3 target compilation was successful during initial validation. Physical commissioning remains pending for this implementation.

