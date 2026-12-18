# TriSense F1 Rev A — passive capacitive fingertip

Editable KiCad 7-format schematic and PCB. Extract the complete ZIP to a single directory before opening the files so the local symbol and footprint libraries resolve. No active components on this PCB. Fabricate three identical units (one per finger), plus a spare if budget permits.

## Mechanical dimensions

- Fixed board: 22 × 31 mm. Nominal 1.6 mm FR4, 2 layers, 1 oz copper. Front copper carries the sensor; rear copper limited to connector and ground wire annular pads.
- E1 fixed electrode: 12 × 15 mm, soldermask covered.
- E2 moving coupon: 12 × 15 mm FR4, 11 × 14 mm active copper (154 mm²). Soldermask covered on sensing face. Rear solder pad for flexible ground lead.
- Total connected outline: 36 × 31 mm. A 2 × 2 mm copper-free sacrificial tab joins the parts for fabrication. Confirm contour milling and coupon rules with the fab. Have a suitable PCB cutting tool/operator separate the coupon; avoid hand snapping or breathing FR4 dust. Trim the remaining tab to fit the CAD.
- Mounting holes: 2.2 mm NPTH, 17 mm center spacing, 3 mm from connector-side edge and 2.5 mm from each lateral edge. M2 clearance. Verify against printed housing.
- J1: 1 × 3, 2.54 mm pitch, 1.0 mm plated drills. Generic wire/header footprint, NOT a validated JST footprint. Solder wires directly or use a verified mating header.
- J2: dedicated fixed-board ground wire pad. E2 rear ground pad: 0.9 mm PTH. Keep solder/wire on the rear; do not permit solder to protrude into the sensing gap.

## Electrical / schematic

J1.1 = SENSE → one touch-capable ESP32-S3 GPIO or isolated CAP1203 CS input.
J1.2 = GND → logic ground (and ground guard + J2).
J1.3 = NC → leave unconnected.
E2 = VANE_GND → after separation, solder a thin flexible wire from the rear pad to J2. VANE_GND is intentionally a different PCB net to avoid an unrouted connection in the CAD. It becomes GND during assembly. Do not connect any power to this passive sensor.

E1 and E2 face each other with an insulated variable air gap; do not permit contact/shorting, even at full travel. Keep the foil/coupon's ground wire slack. Set a mechanical stop independent of the PCB; align the plates. Proposed gap 0.8 mm unloaded, 0.3 mm loaded, to be adjusted by testing. The ideal air-only capacitance with 154 mm² overlap is about 1.70 pF → 4.55 pF. Real values differ due to soldermask, fringing, wiring, guard and input capacitance. Use calibration, not theoretical force estimates. No rear ground plane under E1.

## Controller compatibility

Direct ESP32-S3 touch GPIO is the uncomplicated electrical path; verify the Glyph exposes unused touch-capable pins. One CAP1203 IC has three CS channels but the bought G-Sense module has its own electrodes. Do not assume it exposes isolated CS inputs; inspect the board/schematic first. Avoid connecting both CAP1203 and ESP32 touch to the same electrode. Keep sense wires short and away from servo leads; tie the grounds together at the controller. If the module is unmodified, use its own onboard electrodes instead of this fixed PCB.

## Validation status and next actions

The files were generated programmatically; no KiCad executable was available to load or validate them. S-expression balance and intended copper geometry/connectivity were checked with Python/Shapely. These are not KiCad ERC/DRC checks, and there has been no fabrication, sensor measurement or CAD fit test. `geometry_checks.txt` records geometric clearances. The PNG is a conceptual top-copper preview, not a KiCad/Gerber render. The guard uses three touching same-net pads; review in DRC. Schematic intentionally models the electrodes as individual passive terminals; the variable capacitor is formed mechanically, not a purchased component.

Before submitting Gerbers: open schematic and PCB, run ERC and DRC, verify footprint/header and M2 fit, inspect Edge.Cuts and fab routing approval, and inspect the plotted Gerbers and separate PTH/NPTH drills. Resolve any file-open errors or DRC issues. Do not submit directly from this unverified source without these checks.

Optional commands on a machine with KiCad CLI installed:

```
kicad-cli sch erc TriSense_Fingertip.kicad_sch
kicad-cli pcb drc TriSense_Fingertip.kicad_pcb
```
