# UniGrip UG6 — CAD professional review

Open 01_ENGINEERING/README.md and ASSEMBLY.md first. Units: mm (GLB uses metres). Current revision UG6; older files are reference/rebuild inputs only.

## Open these models
- 01_ENGINEERING/CAD/U6/assembly/UG6_distal_assembly.step: editable/importable distal assembly, eight solids, nominal pad A.
- Same folder: UG6_open.glb, UG6_near_contact.glb, UG6_closed.glb: full mechanism visual assemblies (not manufacturing meshes).
- CAD/U6/step: current passive finger and pad B/C STEP. CAD/STEP: unchanged UG1 carrier and pad A STEP. CAD/source: parametric Python source.
- 02_ORIGINAL_REFERENCE/Punde.step and Punde.stl: original hand baseline, not the updated full assembly.

## Requested review
Preserve existing C41/C42 linkage, pivot locations, frozen PCB dimensions and two identical single-piece passive fingers. Check pin fit (nominal 4 mm bores, 15 mm pitch), reinforced root, fork bridge, ribbed inward grip, loaded clearance, sensor pad guidance and cable routing. The passive finger bends rather than demonstrating true Fin Ray wrapping; improve only if feasible without sacrificing reach or delaying manufacture. Check off-centre contact and sensor blind spots; one sensor cannot guarantee all contact forces. Verify spring preload <=1 N and actual electrode gap >=0.30 mm at stops, including tilt; choose one of A/B/C pads after measuring. Do not change PCBs. Servo coupling, wrist and housing are separate team work and are not validated in this package. Original mechanism is already submitted for printing.

## Printing
03_PRINT_ONLY is the current vendor set, not the entire gripper. Print 3 passive fingers, 1 carrier, 1 each pad A/B/C (7 pieces). Estimated 36.89 g / INR 443; hard cap 42 g / INR 504 including supports. Follow shop sheet exactly; request slicer preview before printing. If CAD changes, regenerate STLs and recheck geometry, motion, slicing and cost; do not mix revisions. Do not slice assemblies or old reference files.

## Evidence and limitations
Existing computational results are supplied, not physical validation. No native SolidWorks/Fusion assembly is supplied; STEP imports as solids, and Python source is provided. Full-hand GLBs use symmetry copies and omit servo, wrist, wires and fasteners. Egg safety, friction, fatigue and actual drivetrain performance remain unverified. Use dummy objects first.
