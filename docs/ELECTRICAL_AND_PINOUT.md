# Electrical and pinout
| Function | Connection |
|---|---|
| Grasp PWM | GPIO9 / J8 |
| Wrist PWM | GPIO10 / J9 |
| Tactile | GPIO13 TOUCH13 via R5 470 Ω / J12 |
| Host | Native USB Serial/JTAG |
| Servo supply | 24 V input, two separate 5 V buck outputs |
| Logic supply | USB |

Common ground; do not join the separate servo positive rails. Verify jack polarity, buck output and continuity before attaching electronics. Three single-layer boards: controller, fixed electrode and moving electrode. Fixed PCB 22 × 31 mm; moving PCB 12 × 20 mm. See fabrication archive and source provenance in hardware/pcb.
