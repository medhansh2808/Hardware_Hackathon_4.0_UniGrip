# Webcam -> sim -> real servo
1. ESP on USB, 24 V in, grasp servo on J8 (J9 empty).
2. bash START_REAL_GRIPPER.sh  -> open 127.0.0.1:8765, Ctrl+Shift+R, one tab only.
3. Orange panel: Guided calibration (if not cal 1) -> Arm -> Mirror ON.
4. Cylinder scene -> Start camera -> calibrate hand -> Follow. Close your hand: sim AND real servo close.
   Lift & release / 2x demo also drive the real servo.
5. Pad touched -> LIMIT, servo stops. No contact at full close -> NO_CONTACT fault: Disarm -> Arm -> Mirror ON.
Stop: Mirror OFF / Disarm / Space / pull 24 V.
