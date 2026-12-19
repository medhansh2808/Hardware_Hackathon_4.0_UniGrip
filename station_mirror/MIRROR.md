# Real gripper mirrors the simulation (grasp only)

Install (Studio stopped), in ~/Downloads/UniGrip_Mirror_Studio:
    unzip -o ~/Downloads/UniGrip_Mirror_HW.zip

Before power: rail A (J8) measures 4.95-5.10 V with 24 V in and nothing plugged in.
Grasp MG995 on J8 only. J9 empty. Mechanism hand-cycled free.

Run:
    source ~/UniGrip_MuJoCo/.venv/bin/activate
    bash start.sh --port /dev/ttyACM0 --mirror --commissioned-grasp
Open 127.0.0.1:8765, Ctrl+Shift+R. Orange "Real gripper" panel appears.

1. Calibrate (servo may be powered, not armed): Cal start -> Cal rest (hands off 3 s)
   -> 3 x [Press, hold pad firmly 1 s, release, Press end] -> Cal accept. Panel shows cal 1.
2. Arm -> Mirror ON.
3. Run Lift & release, 2x demo, or webcam Follow. The real servo follows the simulated grip.
   ESP32 tactile limit, watchdog and g_max stay in charge. Lift is virtual. Wrist is NOT mirrored.
4. Stop: Mirror OFF, Space, Disarm, or pull the 24 V jack. Mirror auto-stops if the link drops.

Tested here only against the C firmware simulator (calibrate, arm, stream, LIMIT cap). Not yet on the real servo.
