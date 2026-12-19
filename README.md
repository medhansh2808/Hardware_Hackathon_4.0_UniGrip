<div align="center">

# UniGrip

### Human Intent. Robotic Reflexes.

**A tactile-aware robotic gripper combining compliant mechanics, custom capacitive sensing and contact-aware embedded control.**

![ESP32-S3](https://img.shields.io/badge/ESP32--S3-Embedded_Control-black?style=for-the-badge)
![KiCad](https://img.shields.io/badge/KiCad-Custom_PCB-314CB0?style=for-the-badge)
![PLA](https://img.shields.io/badge/PLA-Compliant_Mechanics-orange?style=for-the-badge)
![Firmware](https://img.shields.io/badge/Firmware-114%2F114_Tests_Passed-green?style=for-the-badge)

### Team 35 - Schottky

Dhruva Likhite · Kartik Tagore · Medhansh Abhilash · Shreyas Punde

PCB Cupid Hardware Hackathon 4.0

[Overview](#overview) · [Hardware](#hardware) · [Build Guide](#build-instructions) · [Validation](#experimental-validation) · [FirmGen](#firmgen-assisted-development) · [Demo](#photos-and-demo)

</div>

---

## See the tactile stop in 60 seconds

[Watch the team’s demo videos on Google Drive](https://drive.google.com/drive/folders/1ZGRQu0-AdRTkCwOeKx6oTM4R-QOWLV50) · [Browse all 13 photos](docs/gallery/README.md)

**19 December 2026 · post-submission engineering update.** The operator requests closure. A single instrumented finger can limit further movement of the shared grasp command. Both passive fingers share that drive.

[Offline demonstration](station_mirror/reflex19/reflex.html) · [Controller trials](station_mirror/reflex19/trials.csv) · [Bench evidence](evidence/hardware/MEASURED_RESULTS.md) · [Reproduction guide](station_mirror/reflex19/README.md)

Download the HTML and open it locally. Select **Play cycle**, **Watchdog** and **Disarm**. To run a new simulation from the repository root on Linux with Python 3.9+, Make and a C compiler, run

```bash
make -B -C tests/firmware sim_device && python3 host/reflex_report.py
```

| Evidence | Observation | Scope |
|---|---|---|
| Loose PCB bench event at 11:57 IST | 7,617 counts against a 6,749 threshold | Internal LIMIT timing of 53 µs excludes sensor sampling and mechanics |
| C controller on a laptop | All ten recorded trials held at 307/1000 for a request of 800/1000 | Identical synthetic input settings. Timing can vary on a rerun. |
| MuJoCo egg comparison | 2.69 N peak with limiting, 3.31 N without | Summed model loads. The illustrative 3.2 N threshold lies between those peaks. |

The electrode measures one signal. Contact maps and loads come from the model. Physical shaft movement, safe egg handling and cap opening remain unverified.

---

## Overview

Traditional low-cost robotic grippers often close to a predetermined position without understanding whether they have contacted an object. This can result in excessive squeezing, unstable grasps and damage to delicate objects.

UniGrip addresses this problem through a mechanically adaptive three-finger gripper with a custom capacitive tactile fingertip. Its embedded controller uses tactile feedback to limit further closure once a calibrated contact threshold is reached.

The proposed vision interface allows an operator to communicate grasp intent through natural hand gestures, while the embedded controller regulates physical interaction.

> The human provides the intent. The robot regulates the interaction.

| 3 | 2 | 1 |
| :---: | :---: | :---: |
| Articulated fingers | Planned actuator axes | Tactile sensing channel |

### Target Users

- Robotics researchers and student laboratories.
- Educational institutions exploring manipulation and tactile sensing.
- Developers of low-cost robotic arms and end effectors.
- Prototype systems for handling objects of varying shapes and fragility.

### Key Contributions

- Underactuated three-finger mechanism driven by a shared grasp actuator.
- Two passive compliant fingertips that accommodate object geometry.
- A custom spring-loaded capacitive fingertip.
- Custom single-layer controller and tactile electrode PCBs.
- Embedded tactile-limit control, calibration and communication watchdogs.
- A webcam-based simulation interface for exploring shared autonomy.

## System Architecture

```mermaid
flowchart TD
    A[Human Operator] --> B[Webcam / Host Commands]
    B --> C[Motion Intent]
    C -->|USB Serial| D[ESP32-S3 Controller]
    D --> E[Grasp Control]
    D --> F[Wrist Control]
    E --> G[Grasp Servo]
    F --> H[Wrist Servo]
    G --> I[Three-Finger Mechanism]
    I --> J[Object Contact]
    J --> K[Capacitive Fingertip]
    K -->|Tactile Feedback| E
    D --> L[Telemetry]
```

The diagram represents the intended integrated architecture. The embedded control logic has been validated in simulation; complete physical integration requires commissioning.

## Hardware

### 1. Mechanical Design

<p align="center"><img src="docs/gallery/prototype.jpg" width="280" alt="Three-finger prototype on the bench"> <img src="docs/gallery/fingers.jpg" width="280" alt="Linkages around the transparent palm"></p>

The transparent palm sits between the three linked fingers. These photos document assembly. The team positioned the mechanism by hand.

UniGrip uses a coupled transmission to drive three articulated fingers from a single grasp servo.

Two fingertips employ passive compliance, while the third incorporates a guided, spring-loaded sensing surface.

An additional actuator is intended to provide independent wrist rotation.

| Mechanical Resource | Link |
|---|---|
| Mechanical design overview | [Documentation](hardware/mechanical/README.md) |
| UG6 fingertip design | [Engineering notes](hardware/mechanical/UG6/README.md) |
| Assembly instructions | [Assembly guide](hardware/mechanical/UG6/ASSEMBLY.md) |
| Printable components | [STL files](hardware/mechanical/stl/) |
| Transmission components | [STL downloads](hardware/mechanical/stl/transmission/) |
| Wrist mechanism | [Design notes](hardware/mechanical/wrist/README.md) |

Native STEP files are not included in this repository revision and require redistribution clearance.

### 2. Controller PCB

<img src="docs/gallery/controller.jpg" width="560" alt="Wired controller PCB">

*The wired controller on the bench. [See the USB connection and wiring](docs/gallery/README.md#electronics).*

<div align="center">
<img src="hardware/electronics/controller/PREVIEW/01_all_layers_top_view.png" width="750" alt="UniGrip controller PCB layout">
<p><em>Custom ESP32-S3 controller PCB - design preview.</em></p>
</div>

The controller board integrates the microcontroller, servo connections, regulated power distribution and tactile sensing interface.

| Design Resource | Direct Link |
|---|---|
| KiCad project | [ESP_Controller.kicad_pro](hardware/electronics/controller/ESP_Controller.kicad_pro) |
| PCB layout | [ESP_Controller.kicad_pcb](hardware/electronics/controller/ESP_Controller.kicad_pcb) |
| Schematic | [ESP_Controller.kicad_sch](hardware/electronics/controller/ESP_Controller.kicad_sch) |
| Schematic PDF | [View PDF](hardware/electronics/controller/PREVIEW/Schematic.pdf) |
| Wiring diagram | [View PDF](hardware/electronics/controller/PREVIEW/ESP_Controller_Wiring.pdf) |
| Submitted Gerber archive | [Download Gerbers](hardware/electronics/fabrication/Team35_Gerber_UPLOAD.zip) |

The submitted fabrication archive is retained separately from the editable review source, which predates the final annular-ring correction.

### 3. Capacitive Tactile Fingertip

<img src="docs/gallery/pad.jpg" width="240" alt="Loose tactile board held for inspection">

*Loose fingertip board during inspection. [Compare the two plates with the earlier Rev A design](docs/gallery/README.md#fingertip).*

<div align="center">
<img src="hardware/electronics/tactile_sensor_final/Drawings/bottom.png" width="650" alt="Final capacitive tactile fingertip PCB">
<p><em>Final tactile electrode PCB - bottom copper view.</em></p>
</div>

The sensor consists of a stationary sensing electrode and a moving grounded electrode separated by a variable air gap.

When the fingertip compresses against an object, the electrode separation decreases and capacitance increases.

$$
C = \frac{\varepsilon_0 \varepsilon_r A}{d}
$$

The ESP32-S3 monitors this change through its native capacitive touch peripheral. The measured signal provides a relative indication of fingertip compression after calibration, rather than an absolute force measurement.

| Parameter | Design Specification |
|---|---|
| Fixed PCB | 22 x 31 mm |
| Moving PCB | 12 x 20 mm |
| Nominal resting gap | 0.80 mm |
| Nominal compressed gap | 0.40 mm |
| Copper layers | Single-sided bottom copper |
| Tactile channels | One |

| PCB Deliverable | Direct Link |
|---|---|
| Final KiCad project | [Open project](hardware/electronics/tactile_sensor_final/TriSense_Fingertip.kicad_pro) |
| Fixed electrode PCB | [KiCad source](hardware/electronics/tactile_sensor_final/Fixed.kicad_pcb) |
| Moving electrode PCB | [KiCad source](hardware/electronics/tactile_sensor_final/Moving.kicad_pcb) |
| Combined Gerbers | [Download ZIP](hardware/electronics/tactile_sensor_final/CAM/Combined_Gerbers.zip) |
| Fixed Gerbers | [Download ZIP](hardware/electronics/tactile_sensor_final/CAM/Fixed_Gerbers.zip) |
| Moving Gerbers | [Download ZIP](hardware/electronics/tactile_sensor_final/CAM/Moving_Gerbers.zip) |
| Fabrication drawings | [View PDF](hardware/electronics/tactile_sensor_final/Drawings/Fingertip.pdf) |
| Design verification | [Engineering checks](hardware/electronics/tactile_sensor_final/Checks/) |
| Sensor operating principle | [Documentation](docs/capacitive_sensing.md) |

Select only one of the documented manufacturing routes. Refer to the [final fabrication instructions](hardware/electronics/tactile_sensor_final/README.md).

## Bill of Materials

| Component | Quantity | Function |
|---|---:|---|
| Glyph ESP32-S3 | 1 | Embedded controller |
| MG995 servo | 2 | Grasp and wrist actuation |
| MP1584 buck converter | 2 | Independent regulated servo supplies |
| 24 V, 2 A adapter | 1 | Main servo supply input |
| 220 uF, 50 V capacitor | 3 | Power supply filtering |
| 470-ohm resistor | 1 | Tactile sensing interface |
| Custom controller PCB | 1 | Electronics integration |
| Capacitive electrode PCBs | 2 | Fixed and moving sensing surfaces |
| PLA printed components | As required | Mechanical assembly |
| Springs, fasteners and wiring | As required | Compliance and assembly |

Recorded component orders total **INR 4,995** against the INR 5,000 component budget. Fabrication costs are tracked separately and await final reconciliation.

[Complete BOM and budget breakdown](docs/BOM_AND_BUDGET.md)

## Wiring

| Function | ESP32-S3 Connection | PCB Interface |
|---|---|---|
| Grasp servo PWM | GPIO9 | J8 |
| Wrist servo PWM | GPIO10 | J9 |
| Tactile sensing | GPIO13 / TOUCH13 | J12.1 via R5 |
| Moving electrode | GND | J12.2 |
| Host communication | Native USB Serial/JTAG | USB-C |
| Servo power | Independent regulated 5 V rails | Controller PCB |
| Logic power | USB | ESP32-S3 |

Use a common ground. Do not connect the 24 V input directly to the servos or ESP32-S3, or join the separate servo positive rails.

[Complete wiring diagram](hardware/electronics/controller/PREVIEW/ESP_Controller_Wiring.pdf) · [Electrical documentation](docs/ELECTRICAL_AND_PINOUT.md)

## Build Instructions

### Mechanical Assembly

1. Manufacture the required PCB assemblies and print the approved mechanical components.
2. Assemble the transmission, finger pivots and compliant fingertips.
3. Mount the fixed and moving electrodes with the copper surfaces facing each other.
4. Install the springs and mechanical stops.
5. Verify unobstructed movement, electrode isolation and safe minimum electrode clearance.

See the [complete assembly and commissioning guide](docs/ASSEMBLY_AND_COMMISSIONING.md).

### Firmware Setup

The embedded firmware uses ESP-IDF 6.1.1 and targets the ESP32-S3.

Open an ESP-IDF terminal and run the following from the repository root with servo power disconnected:

```sh
cd firmware
idf.py set-target esp32s3
idf.py build
```

After identifying the correct serial port and verifying the board configuration:

```sh
idf.py -p COM5 flash
```

Replace COM5 with the actual device port. Flashing replaces the existing firmware.

Complete USB probing, tactile calibration and conservative actuator-limit configuration before connecting the assembled mechanism.

[Full firmware instructions](firmware/README.md) · [Communication protocol](docs/firmware/protocol.md) · [Hardware bring-up](docs/firmware/bringup.md)

## Software

### Photos and Demo

[Watch the team’s demo videos on Google Drive](https://drive.google.com/drive/folders/1ZGRQu0-AdRTkCwOeKx6oTM4R-QOWLV50) · [Full build gallery](docs/gallery/README.md)

| Cylinder | Contact maps | Bottle cap |
|---|---|---|
| <img src="docs/gallery/cylinder.jpg" width="230" alt="Simulated cylinder grasp"> | <img src="docs/gallery/maps.jpg" width="230" alt="Simulated contact maps for the three fingers"> | <img src="docs/gallery/bottle.jpg" width="230" alt="Bottle and cap simulation"> |

Studio computes contact locations and loads in simulation. The physical fingertip provides one capacitive signal.

| Module | Responsibility | Source |
|---|---|---|
| ESP32-S3 firmware | Embedded sensing and servo control | [Firmware](firmware/) |
| Controller core | Calibration, filtering, grasp arbitration | [TriCore](firmware/components/tricore/) |
| Host utilities | Serial commands and diagnostics | [Host tools](host/) |
| Vision station | Interactive simulation and hand tracking | [Station](station/) |
| Regression tests | Controller and protocol verification | [Tests](tests/firmware/) |

### Contact-Aware Control

The firmware monitors calibrated tactile readings during grasp closure.

When the compression threshold is reached, it latches a tactile limit and holds the commanded grasp position instead of continuing to close.

The controller also implements communication watchdogs, motion limits, release handling and fault monitoring.

The vision station currently operates using synthetic sensor data. Its local runtime assets and physical hardware interface require further integration.

## Experimental Validation

The portable controller has been tested using host-side regression tests and a simulated device.

| Test | Recorded Result |
|---|---|
| Firmware regression checks | 114 passed, 0 failed |
| JSONL protocol validation | 2,987 valid messages |
| Simulated control cycle | PASS |
| Controller update rate | 100 Hz |
| Requested grasp command | 800 |
| Grasp command after simulated contact | 309 |

The simulated contact response demonstrates that the controller can override a requested closure command when the tactile threshold is reached.

These figures represent simulation and normalized control commands, not measured physical grasp force or servo position.

[Validation log](evidence/firmware/reproduced/validation.log) · [Simulation data](evidence/firmware/reproduced/unigrip_simulation.csv) · [Build evidence](evidence/firmware/)

### Reproduce the Tests

On Linux or WSL, with Python 3, Make and a C compiler installed:

```bash
make -C tests/firmware test sim_device
python3 host/check_sim.py
python3 host/probe.py --sim tests/firmware/sim_device
```

## FirmGen-Assisted Development

CraftifAI FirmGen was used to explore the firmware architecture, generate implementation tasks and plan validation for tactile sensing, servo control, communication and safety features.

The following screenshots document the development workflow.

<div align="center">

| Firmware workspace | Initial task plan |
| :---: | :---: |
| <img src="firmgen/evidence/docs/firmgen/01_firmware_workspace.png" width="420"> | <img src="firmgen/evidence/docs/firmgen/02_initial_task_plan.png" width="420"> |

| Continued task planning | Validation plan |
| :---: | :---: |
| <img src="firmgen/evidence/docs/firmgen/03_task_plan_continued.png" width="420"> | <img src="firmgen/evidence/docs/firmgen/04_validation_plan.png" width="420"> |

</div>

[Full-resolution FirmGen screenshots](firmgen/evidence/docs/firmgen/)

The submitted UniGrip firmware is maintained separately in the [firmware directory](firmware/).

The exported FirmGen conversation is pending addition.

## Future Development

- Calibrated tactile sensing across all fingertips.
- Improved compliant mechanisms and sensor repeatability.
- Physical integration of vision-based teleoperation.
- Contact-conditioned manipulation skills.
- Evaluation on objects with diverse shapes, stiffness and fragility.

## Technical Documentation

| Resource | Link |
|---|---|
| Documentation index | [View](docs/README.md) |
| System architecture | [View](docs/ARCHITECTURE.md) |
| Assembly and commissioning | [View](docs/ASSEMBLY_AND_COMMISSIONING.md) |
| BOM and budget | [View](docs/BOM_AND_BUDGET.md) |
| Hardware files | [View](hardware/) |
| Firmware and host utilities | [View](firmware/) |
| Experimental evidence | [View](docs/TEST_EVIDENCE.md) |
| Attribution and licensing | [View](ATTRIBUTION_AND_LICENSES.md) |

---

<div align="center">

## Team Schottky - Team 35

<img src="docs/gallery/team.jpg" width="600" alt="Team Schottky with the prototype">

**Dhruva Likhite · Kartik Tagore · Medhansh Abhilash · Shreyas Punde**

Developed for PCB Cupid Hardware Hackathon 4.0.

**UniGrip - See. Feel. Adapt.**

</div>

## Hardware status — 19 Dec 2026 (measured)
- Physical ESP32-S3 flashed with FW 0.2.0; HELLO verified (GPIO13 touch, GPIO9 grasp, GPIO10 wrist).
- Capacitive fingertip: baseline ≈30,200 counts, press response to ≈41,000–47,000; calibration accepted on hardware (thr 5,488).
- Real tactile stop: firmware LIMIT event during a mirrored close (7,617 vs threshold 6,749).
- Grasp command chain verified on the board: `host/servo_direct_test.py` ramps cm_g 0→500→0 and the board tracks it exactly.
- Servo motion on the assembled gripper, wrist and object grasps: not yet verified.
- Details: `evidence/hardware/MEASURED_RESULTS.md`, `docs/hardware/`, `station_mirror/` (simulation → real grasp mirror). Simulation results are labelled separately.
