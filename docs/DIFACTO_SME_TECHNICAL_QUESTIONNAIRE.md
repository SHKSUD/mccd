# DiFacto Robotics — Technical & OEM Confirmation Sheet

**MoRo IMR Training Academy · SME Technical Sign-Off & Asset Checklist**  
*Note: All parameters below are framed as open confirmation questions. Do not assume unconfirmed draft values. Programme-owner decisions (pass rules, assessors, capstone, instructor criteria) are excluded for a separate call.*

---

## 1. Safety First: LOTO, E-Stop, Handshake Safety & Safety Interface

| ID | Topic | Open Confirmation Question / Details Needed | DiFacto SME Response |
| :--- | :--- | :--- | :--- |
| **SAF-01** | **Lockout/Tagout (LOTO) Procedure** | What are the exact step-by-step LOTO procedures, which maintenance/diagnostic tasks require full LOTO, and which tasks may be performed powered? | |
| **SAF-02** | **Handshake Safety & Stall Behavior** | Is the MoRo ↔ cell handshake a safety-rated function or standard control logic? What exact state is each side in when a handshake stalls, and is manual/software bypass ever permitted? | |
| **SAF-03** | **E-Stop Scope & Cell-Wide Reset** | What exact subsystems/motion does each E-Stop halt, who is authorized to actuate it, and what is the exact reset sequence after a cell-wide stop? | |
| **SAF-04** | **Safety Interface & Sign-Off** | What are MoRo's own safety inputs and outputs (e.g., STO/SS1, EDM, external E-stop/muting), their defined safe states, and who is authorized to sign off safety commissioning? | |
| **SAF-05** | **Approved Training Faults (L2)** | What is the approved list of safe, repeatable faults that instructors may trigger for the Level 2 operator practical assessment? | |

---

## 2. Hardware, Variants, CERT Configurations & Alarms

| ID | Topic | Open Confirmation Question / Details Needed | DiFacto SME Response |
| :--- | :--- | :--- | :--- |
| **HW-01** | **Variant Specs & Dimensions** | What are the official payload, max speed, unladen weight, runtime, charge time, L × W × H (mm), and minimum swept turning radius for **A-250**, **A-500**, and **A-1000**? (Confirm legacy A-1200 figures are retired.) | |
| **HW-02** | **CERT Configurations & Lift/Rotate** | Which payload/top-module configurations are included in the official CERT package? Confirm whether **Lift & Rotate**, towing, or cobot tops are included; if Lift & Rotate is included, specify rotate range, travel-with-raised-load rules, and people-in-swept-area rules. | |
| **HW-03** | **Audible Alarm Meanings** | What are all official audible alarm patterns/tones on MoRo and what does each sound mean for operators vs. floor staff? | |
| **HW-04** | **Chassis Status LED Codes** | What are the exact manufacturer LED colors and blink states for Ready, Warning Zone, Protective Stop / E-Stop, Charging, and Fault? | |
| **HW-05** | **E-Stop Locations & Physical Reset** | What is the exact count and physical position of E-Stop buttons on A-250 / A-500 / A-1000, and is a physical Safety Reset button required after twist-release? | |
| **HW-06** | **Charging Hardware & Docking Steps** | Do all production units use wireless inductive dock pads or contact-pad opportunity chargers, and what are the exact operator/automated docking and charging steps? | |
| **HW-07** | **Loaded vs. Unloaded Safety Zones** | How do dynamic safety-scanner zone sets (Warning / Protective Stop) and field-muting behave when carrying a load or approaching a dock marker? | |
| **HW-08** | **Manual Jog / Recovery Device** | What exact manual-drive hardware is used (wired pendant, wireless gamepad, or tablet/web joystick), what is the deadman-switch requirement, and what is the enforced manual speed limit? | |

---

## 3. Battery (BMS), Fault Codes & Preventive Maintenance

| ID | Topic | Open Confirmation Question / Details Needed | DiFacto SME Response |
| :--- | :--- | :--- | :--- |
| **PM-01** | **BMS Replacement Thresholds** | What are the exact State of Health (SoH %) cutoff, maximum cell-voltage delta (mV) alarm/replacement limit, and cycle-count threshold? | |
| **PM-02** | **Thermal Quarantine Limit** | What is the exact battery pack over-temperature cutoff (°C) requiring immediate LOTO and quarantine? | |
| **PM-03** | **PM Intervals, Torques & CMMS** | What are the operating-hour / km / calendar intervals for wheel replacement, caster checks, LiDAR cleaning, chassis fastener torque values (N·m), and any CMMS integration/logging requirements? | |
| **PM-04** | **Main DC Isolator & Bleed Time** | Where is the main DC breaker located on A-250 / A-500 / A-1000 and what is the required capacitor bleed-down wait time (s) before a 0 V DC check? | |
| **PM-05** | **Camera Calibration & Field Scope** | What camera/sensor calibration is field-serviceable vs. factory-locked, what is the field-serviceable scope, and what return-to-service checks are required after repair? | |
| **PM-06** | **OEM Fault & Alarm Code Table** | Provide the official MoRo / ANT fault-code dictionary (code IDs, severity, operator-clearable vs. maintenance-escalation split, and log export path). | |

---

## 4. ANT Software Suite, Mapping & IT/OT Integration

| ID | Topic | Open Confirmation Question / Details Needed | DiFacto SME Response |
| :--- | :--- | :--- | :--- |
| **ANT-01** | **ANT Lite vs. ANT Server & Toolset** | What is the exact functional split between **ANT Lite** and **ANT Server**, and which tools (ANT Fleet Manager, ANT monitor, ANT lab, ANT server Simulation) does each role use? | |
| **ANT-02** | **Map Update vs. Full Remap & Calibration** | What are the exact criteria for a partial map update vs. a full remap, and what are the official LiDAR/odometry calibration tolerances? | |
| **ANT-03** | **API Endpoints, Auth & OPC-UA** | What are the production REST API endpoints, authentication method, JSON payload keys, and OPC-UA data points / security policy? | |
| **ANT-04** | **PLC Handshake, Pins & Watchdog** | What are the exact terminal/pin numbers, voltage level, PLC data-block/tag naming, heartbeat frequency, and timeout values for MoRo ↔ cell handshakes? | |
| **ANT-05** | **ISO 10218 & R15.08 Architecture** | How does MoRo's safety architecture align with **ISO 10218** and **ANSI/A3 R15.08** (in addition to ISO 3691-4 / EN ISO 13849-1), and what performance level/category applies? | |
| **ANT-06** | **Wi-Fi Roaming & Plant Infrastructure** | What are the minimum Wi-Fi RSSI / AP roaming handoff thresholds (ms), VLAN/firewall ports, and standard I/O or API workflows for automatic doors and freight elevators? | |

---

## 5. Section B (L3B–L4B), Media Rights & Training Lab

| ID | Topic | Open Confirmation Question / Details Needed | DiFacto SME Response |
| :--- | :--- | :--- | :--- |
| **SECB-01** | **FANUC CRX & Cell Integration** | For Section B (`L3B`–`L4B`): confirm the exact **FANUC CRX** model, sample TP program, UOP mapping, EtherNet/IP configuration, **ROBOGUIDE** / **IMR Path Generator** workflow, and **ROS 2** interface details. | |
| **LAB-01** | **Primary Academy Training Unit & SAT** | Which unit is the standard hands-on Academy training unit, and what are the official Site Acceptance Testing (SAT) sign-off criteria? | |
| **MED-01** | **Media Rights & Real Floor Assets** | Confirm written **rights/permission** to use DiFacto photos, 3D renders, and shop-floor videos in the Academy, and provide real A-250/A-500/A-1000 chassis callout photos and live ANT UI screenshots. | |
