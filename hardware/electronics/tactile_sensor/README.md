# Capacitive Tactile Fingertip PCB

Custom capacitive sensing electronics for the instrumented
fingertip of UniGrip.

![PCB Preview](../../../assets/renders/tactile_sensor_pcb.png)

## Design Files

| File | Description |
| --- | --- |
| [KiCad Project](TriSense_Fingertip.kicad_pro) | Native project configuration |
| [Schematic](TriSense_Fingertip.kicad_sch) | Electrical schematic |
| [PCB Layout](TriSense_Fingertip.kicad_pcb) | Physical board design |
| [Symbol Library](TriSense.kicad_sym) | Custom schematic symbols |
| [Footprint Library](TriSense.pretty/) | Custom PCB footprints |
| [Design Notes](DESIGN_NOTES.md) | Original design documentation |
| [Geometry Checks](geometry_checks.txt) | Existing geometry verification |

## Opening the Project

1. Install KiCad.
2. Clone the UniGrip repository.
3. Open `TriSense_Fingertip.kicad_pro` using KiCad.
4. Inspect the schematic and PCB layout.
5. Verify that the project-local libraries resolve correctly.

The original internal TriSense project and library names
are intentionally preserved to maintain compatibility.

## Custom Footprints

| Footprint | Purpose |
| --- | --- |
| Ground_Guard | Ground guard geometry |
| Ground_Wire_Pad | Ground wire connection |
| Header_1x03_P2.54_Wire | Electrical interface |
| MountingHole_2.2mm | Mechanical mounting |
| Moving_Plate_12x15 | Moving electrode footprint |
| Sense_Plate_12x15 | Sensing electrode footprint |

Refer to the actual PCB geometry for authoritative dimensions.

## Validation Status

Existing geometry verification records are included.

Electrical bring-up, mechanical integration, sensor calibration
and physical repeatability testing remain to be completed.

## Further Reading

- [Capacitive Sensing](../../../docs/capacitive_sensing.md)
- [Hardware Overview](../../README.md)
- [Project Overview](../../../README.md)
