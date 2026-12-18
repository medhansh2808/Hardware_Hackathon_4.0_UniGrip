# Assembly and commissioning
1. Inspect prints, pivots, worm alignment and free travel with power disconnected. Confirm servo travel is sufficient; never force the worm.
2. Assemble guided sensor pad, springs and electrodes copper-to-copper, with insulation and hard stops. Verify no electrode short at full compression.
3. Inspect PCB soldering and polarity. Measure each buck at 5.0 V before attaching servos. Record readings. Keep wrist unplugged.
4. Flash UniGrip FW 0.2.0 using the team firmware instructions; probe USB, calibrate unloaded tactile baseline, verify contact response.
5. Test grasp servo unloaded within conservative limits. Test tactile stop on a soft dummy, then round object (~44 mm) and cube (~36 mm). Record each trial and release.
6. Commission wrist separately: inspect support, horn retention, cable slack, clearances and load path. Verify supply, enable only after checks, start with small unloaded motions and establish safe limits. Stop on binding, heating or unstable motion.
7. Record repeatability and faults. Never infer success from a render.
