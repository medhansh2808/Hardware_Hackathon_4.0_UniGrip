# UniGrip signal paths and build status

The intended system has two independent motor axes. Grasp couples the three fingers. Wrist turns the entire hand. The virtual test stage is a simulation fixture. The tested configuration is documented in [Studio](STUDIO.md).

```mermaid
flowchart TD
  C["Local camera"] --> M["Palm calibration and filtering"]
  M --> S["Simulation controls"]
  U["Operator dashboard"] --> S
  S --> V["MuJoCo V2"]
  V --> P["Simulated pad travel"]
  P --> L["Closure limit"]
  L --> V
  V --> D["Viewer and recorded traces"]
  U --> G["Explicit serial mode"]
  G -->|USB JSONL| F["ESP32-S3 firmware"]
  E["Electrode pair"] -->|GPIO13| F
  F -->|GPIO9| A["Grasp MG995 and worm"]
  A --> T["Three linked fingers"]
  F -->|GPIO10 gated| W["Wrist MG995"]
  F -->|Telemetry| D
```

The two dashboard paths are mutually exclusive at launch. In mock mode the portable controller runs in a local process with artificial counts in place of USB. Webcam input drives only the simulated stage and fingers. A simulation cutoff and a firmware threshold are two different experiments.

| Assembly | Intended configuration | Validation boundary |
| --- | --- | --- |
| Palm and fingers | Three four-bars, two passive ribbed PLA tips and one spring-return capacitive pad | Pin metadata checked, printed stiffness pending |
| Grasp | One MG995, horn, worm and coupled gearing | Nominal transmission used for simulation |
| Wrist | Second MG995, horn, 628ZZ bearing and final mount | Submitted to print. Fit, cable arc and rotation pending |
| Electronics | Glyph ESP32-S3, one single-layer controller PCB, two electrode PCBs, two working springs | USB bring-up and calibration pending |
| Power | USB logic, 24 V input to two separate MP1584 modules, common ground | Measure each servo rail independently before connecting |
| Optional | Spare converter, switches, CAP1203 slider | No additional channel assumed active |

The wrist print submission supersedes earlier fixed-wrist plans. A stationary demonstration remains the fallback. Never infer hardware state from a rendered pose. The custom tactile input is separate from the optional slider. All three simulated force readouts are diagnostic estimates. The prototype has one physical touch channel.

The component order total was ₹4,995 including delivery. The separate fabrication allocation was ₹3,000. A final print or laser cost requires receipts. No extra purchase or design change was included in this integration.
