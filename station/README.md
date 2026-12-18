# UniGrip Station • Team 35
Ubuntu laptop simulation. From the extracted folder run `bash start.sh` and open http://127.0.0.1:8765 in one Brave or Chrome tab. Leave the terminal open. Ctrl+C exits. If make or cc is missing, run `sudo apt install build-essential python3`. WebGL is required for the 3D view. No ESP32 or USB connection required.

Wait about six seconds for three synthetic presses and READY. Close to contact asks for full closure. Watch the commanded closure stop near the virtual object setting. Test watchdog interrupts motion messages. Release opens. Space or Stop ends the simulator. Apply & recalibrate starts a new run with the selected contact point and trigger percentage of calibration span. Save CSV before resetting. Use one tab as all clients share a controller.

Drag to orbit and scroll to zoom. Enable camera optionally and allow access. Show one open hand facing the camera, press Follow hand and slowly curl four fingers. Tracking loss requests hold after 500 ms. Use Release to clear a latched contact. Turn off camera when finished. Processing runs locally. Camera frames are not uploaded. If permissions fail, use manual controls.

The bundled portable TriSense C controller runs on a simulated device. Sensor counts are synthetic. The 37 UG6 mesh components interpolate between supplied CAD poses using the grasp command. This is visualisation only. No collision physics, fingertip deformation, measured force, physical servo position, wrist actuation or hardware connection. Never use this dashboard as a hardware safety mechanism.

Three.js licence in THREE_LICENSE. MediaPipe Tasks Vision 0.10.22-rc.20250304 from jsDelivr, Apache licence in vision/LICENSE. Model from https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task . Keep project CAD private pending licence review.
