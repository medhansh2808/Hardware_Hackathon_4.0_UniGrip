# UniGrip UG6   /   Team 35   /   Fingertip print release

Send only UniGrip_UG6_PRINT_ONLY.zip to the shop. The engineering archive contains older reference geometry solely for reproducibility. All fabrication units are millimetres. Read ASSEMBLY.md before gluing. No firmware was flashed or changed.

## Files

- CAD/U6/print contains the exact vendor set including its quantity sheet.
- CAD/U6/step contains the passive replacement and sensor pad alternatives B and C. The unchanged carrier and standard pad A are the two UG1 STEP files in CAD/STEP. The UG5 STEP there is a rebuild input only.
- CAD/U6/assembly contains the near-contact distal assembly STEP, eight valid reimported solids with nominal pad A and board and spring envelopes. The three GLB files show the complete supplied mechanism with these parts at crank −11, +0.05 and +1 degrees in glTF metres. Two chains were copied by 120° symmetry. Palm and drive meshes serve as stationary references. The views omit servo, wrist, wires, fasteners and printed deformation. Never slice the assemblies.
- CAD/U6/report contains measured CAD sections, validation data, slicer logs and path plots. The numbers below are model results, with no physical test or vendor profile available.

## Design and limits

The direct C44 replacement retains the UG5 ribbed contact face, smooth spine, nominal Ø4.0 x 15.00 pitch joints, 15.7 wide hub, 4.3 fork, 0.8 floor and latch. The 87.2° contact angle is the previous UG5 face estimate, retained geometrically. It changes with crank. The tip remains curved and acts as a compliant bending beam. No inward Fin Ray wrapping is claimed.

A tapered back reinforcement replaces a local neck. Minimum horizontal X width across the root region Y 8–15 sampled every 0.005 mm rose from 0.815 to 1.757 mm. The main flexible strip remains nominally 1.6. Mesh difference adds 68.14 cubic mm. No material was removed. Interfaces and grip surface are unchanged. The nominal no-load sweep tests 81 positions every 0.5° from −25 to +15. No intersection volume was detected between the revised passive finger and the reference mechanism on its chain, or between it and other tips and adjacent links. Added material cleared the reference mechanism by at least 1.337 mm. This is clearance of the addition only. Pin fit is much tighter. This is a discrete test on the supplied mesh pose, excluding loaded bending and print errors.

FE.json compares the actual textured sections cropped and fixed at local Y 6, with width 15.7, quadratic triangles, isotropic plane stress and incremental geometry. For a 2 N normal patch at s 51.22 mm and E 2.3 GPa, old and revised local deflections are 2.426 and 0.982 mm, with estimated peak linear strains of 1.141% and 0.317%. At 4 N revised deflection is 2.072 mm, strain 0.634%. At 3.3 GPa and 2 N the revised result is 0.673 mm. Earlier UG5 results used a different clamped region. These are comparative estimates. They omit torsion, layer adhesion, fatigue and creep.

sensor.json checks plate gaps and interference with the pad pressed flat, in 0.10 mm steps to 0.40 mm. All variants reach the stops at 0.40 and intersect them at 0.41. Nominal rest / stop gaps A 0.80 / 0.40, B 1.00 / 0.60, C 1.20 / 0.80. B and C compensate only for a tight real stack. In 30,000 assumed uniform tolerance draws with correlated pad errors, one of the three options gave a minimum stop gap in 0.30–0.50 in 87.54% of draws. This is a sensitivity study, not a production yield. It omits rest, tilt under contact, cable load, spring rate and friction as acceptance checks. Inspect every build.

contacts.json uses 0.05° crank increments, E 2.3 GPa, nominal 0.564 N preload and a parallel pad. Translation is allowed in free cases. The model omits rotation, tilt, slip, lifting and dynamic overrun. The cylinder and cube are ideal solids. The egg is an ellipsoid. Rows stop at the first invalid force state or +1°. Early contacts at the start of the scan are left-censored. A row above 4 N in a passive finger is outside the force model. No force threshold is a shell safety guarantee.

| Case | Three contacts, crank degrees | 0.10 mm pad motion | Finding |
|---|---:|---:|---|
| Free 44 x 57 ellipsoid | +0.05 | +0.50 | Passive loads already 1.25 and 1.22 N |
| Held ellipsoid, centred | +0.15 | 0.00 | Detection can precede three contacts |
| Held ellipsoid, 1 mm toward passive | None in range | +0.50 | Outside model at detection |
| Fixed 36 cube face shifted 4.4 mm toward sensor | −0.60 | −0.45 | Presentation matters |
| Fixed centred 36 cube | None in range | None | Blind to side load |
| Free cylinder 44 | −0.30 | +0.05 | First dummy candidate |
| Free cylinder 60 | −8.75 | −8.45 | Verify actual opening first |

## Print evidence

All five print meshes passed positive volume, watertight single-body and STEP volume checks. Slic3r 1.3.0 with 1.75 PLA at 1.24 g/cm³ estimates 6.63 g per passive, 13.00 carrier including support, 1.38 / 1.31 / 1.30 for A / B / C. Four installed parts with A total 27.64 g, above the original 25 g aspiration. All seven printed parts total 36.89 g, INR 443 of INR 504 at INR 12/g. Shop charges may vary.

All 79 passive layers were screened with a nominal 0.42 mm path-width approximation. Minimum overall section coverage 97.53%, thin region 98.96%, no flagged blocked holes, cavity fill or disconnected regions. The 5.8 and 15.8 planes straddle section steps and were compared with both adjacent sections. Carrier and pad estimates come from slicing only. The shop must inspect actual bridging, supports, bore clearance and the pad seat ledges. No printer-specific G-code included.

## Reproduction

Use Python 3.12 with the packages in versions.txt. From CAD/source run prep.py, make6.py, extra6.py, fit6.py, fe6.py, sensor6.py, contact6.py, assembly6.py and view6.py in order using Python. The supplied UG5 STEP and build5_meta.json are the baseline. The earlier design modules supply the contact curve and coordinate system. For the slicer, set SLIC3R to the Slic3r 1.3.0 executable path and run bash slice6.sh in a scratch environment. Intermediate G-code goes to /tmp only. Reference attributions in the original UG5 notice are retained for provenance. Use privately within Team 35 and its fabrication service.
