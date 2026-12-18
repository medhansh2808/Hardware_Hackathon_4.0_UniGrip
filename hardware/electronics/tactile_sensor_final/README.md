# TriSense | One passive tactile fingertip

## What to submit today

Use one manufacturing route only. Do not send the outer project archive to CAM.

- If the shop accepts a single closed profile with two open-ended 2 mm routs, a fragile 0.8 mm × 2 mm solid web and a cut-off part, submit **CAM/Combined_Gerbers.zip** once. Confirm cutter diameter, inside corner radii, support during routing and separation policy. The web is solid FR4 with no perforations or scoring. Ask for it intact.
- Otherwise submit **CAM/Fixed_Gerbers.zip** and **CAM/Moving_Gerbers.zip**, one each. These are simple rectangles without a neck. Confirm the shop can handle a 12 × 20 mm piece. If the process is unknown this is the preferred route.

Each ZIP contains one .gbl (B.Cu), one .gm1 (profile) and one metric .drl (NPTH). Keep the files registered together, including the offset in the moving-only set. Do not independently centre or mirror layers. L2/Bot denotes underside. Require a single copper face, no plating, no mask, no paste, no legend and no unused foil. Preserve the annular lands at unplated wire holes. Do not let CAM automatically clear them. Nominal substrate 1.6 mm FR4 with 35 µm copper follows the source design. Confirm stock before designing the stops. Check bare copper flatness and finish. No conductive finish lumps on sensing surfaces.

**Release gates.** Local lab rules were unavailable. Confirm 0.44 mm pad separation, 0.50 mm minimum trace and nominal edge clearance, 1.0 and 2.2 mm tools, drill registration, wire fit and the above profile rules. Print Drawings/Fit-check.pdf at actual size. Confirm 35 mm assembled length plus wire relief and outboard spring frame before cutting PLA. The source's quoted 32.8 mm pad length would need overhang or a revised carrier. No physical fit or readout has been demonstrated.

## Files and checks

Open TriSense_Fingertip.kicad_pro in KiCad 10 with Tip.pretty, Tip.kicad_sym, the library tables and the .kicad_dru file in place. E1 and E2 are editable rounded copper pads, not components. The two alternate layouts share the libraries and are PCB-only manufacturing variants. Changes to the main board do not automatically update them. Regenerate both after edits.

KiCad retains its two outer layer definitions. The front contains no copper features. An actual F.Cu diagnostic plot was checked for draws and flashes and discarded. Only the bottom Gerber is supplied. B.Cu lands with separate concentric, unplated drills avoid the automatic front lands of plated pad stacks. A local rule permits zero hole clearance only between a J-footprint NPTH and a pad in that same footprint. Unrelated copper and tracks retain clearance checks. The ground wire is an assembly step, so GND and MOV_GND are deliberately distinct in the board netlist. J1.3 is the sole intentional unused land. Do not leave E2 floating in use.

Checks contains the original CLI reports, independent CAM checks and calculation CSV. Recheck after editing with these commands from the project directory.

```sh
kicad-cli sch erc TriSense_Fingertip.kicad_sch -o ERC.txt
kicad-cli pcb drc --all-track-errors --schematic-parity TriSense_Fingertip.kicad_pcb -o DRC.txt
kicad-cli pcb export gerbers -l B.Cu,Edge.Cuts -o plots/ TriSense_Fingertip.kicad_pcb
kicad-cli pcb export drill --excellon-separate-th -o plots/ TriSense_Fingertip.kicad_pcb
```

Only include the populated NPTH drill file with the bottom copper and profile. Drawings/Fingertip.pdf has the fabrication, exploded assembly and wiring views. The PNGs are KiCad visualizations with default green surface shading. The actual CAM order has no mask or text.

## Source audit and design decisions

The archived source Gerbers matched the loose files byte for byte. Their top layer carried the entire circuit. The original schematic treated the plates as a single capacitor. This revision separates the physical terminals so the external return is explicit. All coordinates below use the original top projection, origin lower left, in mm. KiCad Y equals 31 minus drawing Y.

| Feature | Verified original | Manufactured revision |
|---|---|---|
| Combined / fixed | 36 × 31 / 22 × 31 | Unchanged |
| Gap / web | 2 / y 15–15.8 | Unchanged, no copper across it |
| M2 centres | (3.5,3.5), (18.5,3.5) | Unchanged, Ø2.2 NPTH |
| J1 | x 8.46, 11, 13.54 at y 2.5, Ø1 plated | Same centres and pitch, Ø1 NPTH, Ø2.1 lands |
| Fixed electrode | 12 × 15 at (11,18) | Same size at (11,22.5), R1 corners |
| Moving body | 12 × 15 | 12 × 20 including a 5 mm ground tail |
| Moving copper | 11.4 × 14.4, 0.3 edge | 11 × 14, R1, 0.5 edge |
| Return | Solder inside plate | J2 at (30,26), J3 at (11,6), Ø1 NPTH in Ø2.4 lands |

Moving E1 upward trades 4.5 mm of trace length for solder clearance. The 0.5 mm wide sense trace runs straight to the plate. Once aligned, the J2 centre is at fixed-frame (11,33), 2 mm past the edge. Its 1.2 mm radius leaves 0.8 mm nominal joint margin. Keep the fillet inside the land and check guide play. The projected plate centres must coincide. The 1.2 mm grounded C-guard at 1 mm spacing was removed. It would add fixed coupling and divert fringe field. This may increase pickup, so test for hand and motor interference. No measured guard comparison is available.

## Assembly

1. Cut the bridge with both boards supported. Do not twist the vane. Remove stubs, clean off burrs and dust, inspect the 0.5 mm edge margins. Avoid breathing FR4 dust. Check continuity before soldering.
2. With J1 at the bottom, **looking at copper**, J1 goes left to right NC, GND, SENSE. The top projection is reversed. J1.1 is continuous with E1. J1.2 goes to J3. J1.3 stays empty. Pass wires from the plain side and solder on the copper side. Use short, flexible leads and strain relief on the plain side. No purchased connectors.
3. Connect J3 to moving J2 with an insulated slack loop routed around the frame. Verify J1.2 to E2 after soldering. Route the loop away from SENSE and the guide path. Recess J1, J3 and the J2 exit in PLA. Keep solder and epoxy off both active surfaces.
4. Seat the fixed board on flat PLA, fastened through M2 holes with the existing screws and nuts. Check total stack and actual thread engagement. Bond only the plain back of the moving piece to the sliding cap. Flip it left to right with J2 still at the top. Face the copper surfaces inward. Local moving coordinates (u,v) map to (17-u,15+v) in the fixed frame. Centre the moving 12 × 15 region over E1, not the full 20 mm board.
5. Use two parallel guide rails with a retaining lip and four flat stop shoulders. Put both SS304 springs in opposed, recessed PLA seats outside the board edges. Example seat axes at x = -3.5 and 25.5, y = 22.5 need 34 mm total bare spring width plus walls and guides. Check actual housing width. Sink the seats into the frame behind the fixed plane to accommodate 10 mm free length. Measure solid height and pocket depth. Choose small matched preload and verify no coil bind, lateral rubbing or wire tension throughout travel. Springs do not carry the ground connection.
6. Set the retainer for a measured 0.80 mm rest gap. Use four equal rigid PLA stop faces outside the electrodes. With the cap against the retainer, set shoulder travel to at most the smallest measured resting gap minus 0.30 mm minus a measured allowance for flex, tilt and print variation. Never exceed 0.50 mm. Initially limit travel to 0.40 mm or less and shim the stop faces with existing tape as needed. Test all corners with known-thickness nonconductive shims, including off-centre loading. Remove test shims. No point may approach closer than 0.30 mm. Check continuity under repeated compression with electronics disconnected. If there is contact, reduce travel before applying power. Tape or mask alone cannot serve as a stop.

## Readout

Controller unchanged. Verify the actual continuity from the intended controller terminal through the existing 470 Ω resistor to an unused ESP32-S3 touch-capable input. That path and GPIO were not verified within the fingertip-only scope. Do not assume any controller header is touch-enabled. Use short mechanically restrained sense wiring. Connect J1.2 to common GND. Start with raw native touch samples and log the untouched baseline. ESP32-S3 uses the V2 touch peripheral. Expect increasing raw counts with increasing capacitance, but confirm the sign in the chosen API. Avoid adaptive baseline tracking during sustained loads.

Alternative only after disconnecting the native input: use one verified, accessible CAP1203 CS input with the original slider electrode isolated as appropriate. Verify the module revision, baseline and noise. Do not attach SENSE to SDA, SCL, INT or supply. Never parallel the two readers.

## Expected response and calibration

Projected plate overlap is 11 × 14 minus (4 - pi) × 1² = 153.142 mm². The 0.70 mm return trace also overlaps E1 by 0.50 mm, adding 0.350 mm². Total projected copper overlap is 153.492 mm². For bare, parallel surfaces C in pF equals 0.00885419 × area in mm² divided by gap in mm. Fringing and surroundings make this a first-order estimate.

| Gap mm | Bare pF | Example coated pF | Example tilt pF |
|---|---|---|---|
| 0.8 | 1.699 | 1.675 | 1.701 |
| 0.7 | 1.942 | 1.910 | 1.945 |
| 0.6 | 2.265 | 2.223 | 2.270 |
| 0.5 | 2.718 | 2.657 | 2.727 |
| 0.4 | 3.398 | 3.303 | 3.415 |
| 0.3 | 4.530 | 4.364 | 4.573 |

- No mask in CAM. Coated example assumes the same remaining air gap plus two 20 µm films with relative permittivity 3.5. Effective separation is air plus the sum of each film thickness divided by its permittivity. If tape occupies part of a fixed copper separation, subtract its physical thickness from the air first.
- Tilt example uses a linear ±0.05 mm variation and rectangular averaging, replacing 1/d by ln((d+0.05)/(d-0.05))/0.10. The 0.30 mean tilt case would reach 0.25 at one edge and is mechanically unacceptable. An actual tilted assembly must stop earlier.
- The predicted swing is 2.83 pF. If leads, input, nearby screws, grounded pads and frame add 10 pF in total, the apparent baseline and endpoint become about 11.70 and 14.53 pF. This is illustrative. Actual geometry, fringe fields, wiring, humidity, spring movement and hand proximity can change both baseline and swing. Hold the plate fixed and flex the cable separately to quantify the artifact.
- The full swing is plausible for native touch detection, but the smallest 0.1 mm step is only about 0.24 pF. No count-to-pF or resolution guarantee follows from the model. Check for saturation and noise with final wiring. See [Espressif touch sensing](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/cap_touch_sens.html).

1. Record at least 200 raw samples at rest with motors off, then powered and moving. Save median and standard deviation for each case. Repeat while moving the harness with the gap held fixed.
2. Set known gaps with measured spacers at the stops outside the active area. Record the six rows above only where mechanically safe, in both directions over at least three cycles. Do not insert dielectric across the overlap. Without known shims use relative compression only.
3. Compare adjacent median changes against the worst noise and drift. As a practical screening test require separation above five times the larger standard deviation and above observed cable drift. Merge indistinguishable steps. Fit a monotonic lookup only within the tested range. Check release hysteresis and edge loading.
4. Rezero unloaded after installation. Calibrate force only with measured reference loads or a known mechanical response. No force range, accuracy or lifetime is claimed.
