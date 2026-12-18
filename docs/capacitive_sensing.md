# Capacitive Tactile Sensing

## Motivation

Tactile feedback provides information about physical interaction
that cannot be obtained reliably from commanded actuator position
alone.

UniGrip uses one instrumented fingertip alongside two passive
adaptive fingertips to investigate hardware-efficient,
contact-aware manipulation.

## Operating Principle

The tactile fingertip uses two conductive electrodes separated
by a mechanically variable gap.

Under ideal parallel-plate assumptions:

$$
C = \frac{\varepsilon_0 \varepsilon_r A}{d}
$$

For an initial electrode separation d₀ and a compression
displacement x:

$$
C(x) = \frac{\varepsilon_0 \varepsilon_r A}{d_0-x}
$$

The theoretical capacitance change is:

$$
\Delta C = \varepsilon_0 \varepsilon_r A
\left(\frac{1}{d_0-x}-\frac{1}{d_0}\right)
$$

This relationship is nonlinear. Capacitance sensitivity increases
as the electrode separation decreases.

Real measurements are additionally influenced by parasitic
capacitance, electrode alignment, fringing fields, wiring,
environmental conditions and mechanical tolerances.

## Electronic Architecture

```mermaid
flowchart LR
    A[Object Contact] --> B[Fingertip Compression]
    B --> C[Electrode Gap Change]
    C --> D[Capacitance Change]
    D --> E[ESP32-S3 Touch Peripheral]
    E --> F[Signal Filtering]
    F --> G[Compression Estimate]
    G --> H[Grasp Controller]
```

The ESP32-S3 native touch peripheral is intended to acquire
the sensing signal.

Raw peripheral readings must not be interpreted directly
as capacitance in picofarads without appropriate characterization.

## Calibration

The proposed calibration procedure consists of:

1. Record unloaded sensor readings.
2. Characterize baseline noise.
3. Apply known fingertip displacements.
4. Record loading and unloading responses.
5. Repeat measurements with servos powered and moving.
6. Determine reliable contact detection thresholds.
7. Establish safe compression targets.
8. Verify repeatability across multiple contact cycles.

A normalized sensor response can initially be represented as:

$$
r = \operatorname{clip}
\left(\frac{s-s_0}{s_{\mathrm{ref}}-s_0},0,1\right)
$$

where s is the current sensor reading, s₀ is the unloaded
baseline and s_ref is a calibrated compressed reference.

This normalized response is not necessarily linear in
physical displacement or applied force.

A displacement calibration curve should be used if sufficient
characterization data is available.

## Grasp Control

The intended tactile-aware controller operates through:

- Unloaded baseline acquisition.
- Controlled grasp approach.
- Contact detection.
- Reduced closure speed after contact.
- Compression-target intervention.
- Hold and release.

Further closure is limited when the calibrated target is reached.
Opening commands remain permitted.

Mechanical travel limits and communication watchdogs provide
additional protection independently of the tactile threshold.

## Single-Sensor Architecture

Two passive adaptive fingers provide mechanical accommodation,
while the instrumented finger supplies local tactile information.

This reduces electronic complexity but introduces limitations:

- Contact must occur at the instrumented fingertip.
- Forces at the other fingertips are not directly observed.
- Absolute grasp force cannot be inferred without additional
  mechanical characterization.
- Stable grasp and slip cannot be guaranteed from local
  compression alone.

These limitations will be evaluated experimentally.

## Planned Experiments

| Experiment | Measurement |
| --- | --- |
| Displacement response | Raw sensor reading versus known compression |
| Repeatability | Variation across repeated contact cycles |
| Hysteresis | Loading versus unloading response |
| Electrical noise | Sensor variation during servo operation |
| Baseline drift | Unloaded signal variation over time |
| Contact detection | Detection success and false triggers |
| Grasp intervention | Requested versus limited closure commands |

## Design Resources

- [Editable PCB Design](../hardware/electronics/tactile_sensor/)
- [PCB Design Notes](../hardware/electronics/tactile_sensor/DESIGN_NOTES.md)
- [Geometry Verification](../hardware/electronics/tactile_sensor/geometry_checks.txt)

## Validation Status

The equations above describe the theoretical sensing principle.

Physical calibration and experimental measurements are pending.
No measured force accuracy, sensor repeatability or grasp success
rate is claimed at this stage.
