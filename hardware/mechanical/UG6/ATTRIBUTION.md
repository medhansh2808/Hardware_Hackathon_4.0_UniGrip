# Attribution and licences

| Source | Use in this package | Licence / status |
|---|---|---|
| **dpanman, "Fin Ray Tongs: Print-in-Place Gripper, PLA/PETG"** (MakerWorld) | The selected mechanism topology: rigid ribs on print-in-place pivots with a mid-height flange, 2-line walls, and studded pads on stems. Re-implemented from scratch in parametric CAD at a different size and joint scale. **No dpanman files are included.** | MakerWorld **Standard Digital File License** (as shown with the model). This generally allows personal, non-commercial use. **Private educational use by Team 35 does not automatically authorise redistribution.** Do not publish, share publicly or sell the derived finger STL/STEP without checking the licence terms and the designer's permission. Credit: "Adaptive finger mechanism derived from dpanman's Fin Ray Tongs". UG4 no longer uses the dpanman-derived articulated insert: the UG4 finger is an original bonded Fin Ray-type structure. "Fin Ray Effect" is a Festo trademark and related patents may exist; this is private, non-commercial educational use. The caveat for the UG1 finger still applies if UG1 is printed. |
| Printables "Print-in-place flexure Fin Ray Gripper" (V10) | Compared only. Not used. | Licence not stated in the supplied files. Check the Printables page. |
| MakerWorld fin_ray_gripper (model 3615358 / 3621243) | Compared only. Not used. | Licence not stated in the supplied files. Check the MakerWorld page. |
| Black Ram finger | Historical comparison only | — |
| onlyscrews.in spring listing | Nominal spring data (k 2.822 N/mm, OD 5, free 10, wire 0.6, solid 4.2) | Supplier data, unverified: measure. |
| Team 35 Punde.stl and frozen PCBs | Baseline geometry. The mechanism bodies are included in `CAD/reference` for reproducibility. | Team 35's own files. |
| MG995 | Datasheet-class travel and torque values | Nominal only: measure. |

Reference STL and 3MF files are deliberately **not** included. The vendor print order (UniGrip_PRINT_ONLY.zip) contains the derived finger STL for private printing only.

## UG4 note

The UG4 passive finger does **not** use the dpanman-derived articulated insert. It is an original bonded Fin Ray-type structure, re-modelled parametrically in `unigrip4_cad.py`.

- "Fin Ray Effect" is a Festo trademark, and related patents may exist. This is private, non-commercial educational use only.
- The dpanman caveat above still applies to the UG1 files if those are printed.
- The UG1 tactile carrier and pad are Team 35's own design and unchanged.

## UG5 note (18 Dec 2026)
UG5 changes only the passive finger (replacement C44, two identical copies). The rest is used unchanged, with the same attribution as above:
- the measured mechanism (Punde.stl / Punde.step);
- the frozen joint-block code (unigrip_cad / trisense_cad);
- the UG1 tactile carrier and pad, byte-identical STL files;
- the PCB records.

New UG5 source files:
- design: `ug5_opt.py`, `unigrip5_cad.py`, `ug5_build.py`, `angles_ug5.py`, `angles_report5.py`, `screening5/*`;
- analysis: `fe5_*.py`, `contact5.py`, `grasp_lp5.py`, `sensor5.py`, `validate_ug5.py`, `tol_oversize5.py`, `overhang5.py`, `check_toolpaths5.py`;
- output: `export_ug5.py`, `render_ug5.py`.

They use the following open-source libraries:
- CadQuery/OCCT
- trimesh
- manifold3d
- shapely
- SciPy (HiGHS LP)
- scikit-fem
- Triangle
- matplotlib
- Slic3r 1.3.0 (AGPL, used as an external tool only)
