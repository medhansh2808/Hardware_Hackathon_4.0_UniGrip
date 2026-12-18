# Team 35 — ESP controller board (56 × 83 mm), editable KiCad project

**Open `ESP_Controller.kicad_pro` in KiCad 10.x.** The board file uses the KiCad 10 format (file version 2026-02-06), so older KiCad versions will refuse it. The schematic is in KiCad 7 format; KiCad 10 opens it and offers to upgrade it on the first save.

No KiCad? Open `PREVIEW/ESP_Controller_preview.pdf` (3 pages, vector, zoomable) or the PNGs. `PREVIEW/Schematic.pdf` and `ESP_Controller_Wiring.pdf` come from the original source.

## What is in the board file
| Item | Content |
|---|---|
| Board | 56 × 83 mm, R4 corners (Edge.Cuts), FR4 1.6 mm, **single-sided: bottom copper (B.Cu) only**, no solder mask, all holes non-plated |
| ESP32-S3 | PCB Cupid **Glyph S3 (GD004)** plugs into **J1 (16-pin) + J2 (12-pin)**; **J13 / J14** are breakout rows with the same nets. The Glyph's own outline is in the J1 footprint on `F.Fab`. |
| Power | J7 DC-022 jack (24 V), U1 and U2 = MP1584 modules (two separate 5 V servo rails), C1–C3 220 µF |
| I/O | J8 grasp servo, J9 wrist servo, J10/J11 optional CAP1203 modules, J12 fingertip (R5 470 Ω on GPIO13) |
| Holes | 4 × M2, 2.20 mm non-plated: H36 (3.0, 33.0), H55 (52.9, 3.0), H83 (3.5, 79.5), H132 (52.5, 79.5) |
| Antenna | keep-out rule area, x 45.5–56, y 50–74 |
| Coordinates | origin = board top-left, +x right, +y **down** (KiCad). In the Gerbers, Y = −y. |

## What was added so it is easy to read (nothing fabricated changed)
- Reference designators are now **visible** on `F.Fab` / `B.Fab` (they were hidden). The 4 mounting holes stay hidden.
- **Dimensions** on `Dwgs.User`: board 56.00 × 83.00, R4, the Glyph S3 envelope 50.84 × 22.86, J1–J2 row spacing 20.33, MP1584 22.0 × 17.0, hole crosshairs and the antenna keep-out. These are ordinary lines and text, **not KiCad dimension objects**, so they do not follow a part if you move it.
- **Notes** on `Cmts.User` (below the board) with the key coordinates.
- **3D:** `sockets/Glyph_S3.wrl` is a transparent envelope of the Glyph board on the J1 footprint (outline from your footprint, 1.6 mm thickness *assumed*, the ESP module/USB are not modelled). J13/J14 now reuse the J1/J2 socket models.
- Turn the layers on in the Appearance panel: `Dwgs.User`, `Cmts.User`, `F.Fab`, `B.Fab`.

## What I checked (computed, not by KiCad)
- The board file parses cleanly: balanced S-expressions, 496 unique UUIDs, all 24 footprints and 114 pads.
- Compared with the files sent to the factory (`Gripper_Panel.GBL`, controller at offset 0,0): all **114 pads match in position and size**, and all **112 tracks** appear as Gerber draws. The J2/J14 oval 1.8 × 2.2 pads are in the source.
- Structural diff against your original board file: after masking the reference labels and 3D-model entries, **every pad, net, track, zone, silkscreen, edge and hole is identical**. Only layers 17/19/33 and the drawings were added. The untouched original is in `ORIGINAL_unmodified_source/`.
- Schematic ↔ board: the 20 placed symbols match the 20 footprint paths and reference designators. The 4 M2 holes are board-only footprints with no symbol (expected).

## What I could NOT do — please do these in KiCad
1. **Open it.** KiCad 10 is not available in my environment (apt only has KiCad 7, which cannot read this file), so I have not seen it load in KiCad itself. The PREVIEW images are my own renders from the same file.
2. **Run DRC** (Inspect → Design Rules Checker) and ERC. Your J2/J14 pad and track edit was never DRC-checked in KiCad. Expect the narrow 0.3 mm necks between J2/J14 pins 6/7 and 9/10 to be covered by `ESP_Controller.kicad_dru`, and the NC pins to show as unconnected nets.
3. **Do not refill the zones and send new Gerbers without re-checking.** The stored GND pour is the one I compared with the factory file. Refilling (press B) may change it. The Gerber panel you ordered from is the master.
4. **Check the Glyph overhang.** Its F.Fab outline starts 0.36 mm left of the board edge (x = −0.36). Confirm against the real module.
