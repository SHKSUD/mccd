import glob
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPECS = json.loads((ROOT / "canonical-specs.json").read_text(encoding="utf-8"))

LEVEL_MICRO_DECISIONS = {
    "L1": {
        "scenario": "{name}, you are walking down an aisle and see MoRo pause 0.8 m in front of a pallet while its status light pulses amber. What do you do next?",
        "options": [
            "Push MoRo slightly to the side so you can squeeze past.",
            "Stay outside the 2.0 m warning zone, keep the path clear, and let MoRo's LiDAR safety scanner hold or resume safely.",
            "Step directly over MoRo's deck to save time."
        ],
        "correctIndex": 1,
        "consequences": [
            "Incorrect: Never push or lean on a live MoRo unit; manual force can trigger a drive fault or unexpected recovery.",
            "Correct: Staying outside the 2.0 m zone respects ISO 3691-4 safety zones and lets MoRo resume or hold safely.",
            "Incorrect: Stepping over MoRo violates floor safety rules and risks injury if motion resumes."
        ]
    },
    "L2": {
        "scenario": "{name}, MoRo finishes a transfer but stops 4 cm short of the charging dock target, outside the ±1 cm docking tolerance. What is your next step?",
        "options": [
            "Switch to Manual mode (<= 0.25 m/s), back MoRo out to 1.5 m clear space, and trigger a clean auto-dock.",
            "Leave MoRo at 4 cm and force-start the next mission from ANT Fleet Manager.",
            "Kick the rear caster to align it with the dock."
        ],
        "correctIndex": 0,
        "consequences": [
            "Correct: Backing out 1.5 m in <= 0.25 m/s Manual mode lets MoRo re-acquire the dock marker within ±1 cm.",
            "Incorrect: Charging and handoff alignment require ±1 cm tolerance; forcing a mission risks a dock collision.",
            "Incorrect: Never apply physical force to align MoRo; always use <= 0.25 m/s Manual recovery."
        ]
    },
    "L3A": {
        "scenario": "{name}, you are called to inspect a MoRo unit with an intermittent drive-wheel fault. Before opening the chassis service panel, what must you verify first?",
        "options": [
            "Open the panel while powered so you can watch the motor controller LEDs.",
            "Execute OSHA 1910.147 LOTO: press E-Stop, open the main DC isolator, apply your personal lock/tag, and verify 0 V DC after capacitor bleed-down.",
            "Simply pause the mission in ANT Fleet Manager and begin unbolting."
        ],
        "correctIndex": 1,
        "consequences": [
            "Incorrect: Opening the chassis without LOTO exposes you to live DC bus energy and unexpected motion.",
            "Correct: Full OSHA 1910.147 LOTO and 0 V DC verification are mandatory before internal mechanical or electrical work.",
            "Incorrect: A software pause is not an energy-isolation state under OSHA 1910.147."
        ]
    },
    "L3B": {
        "scenario": "{name}, a new storage rack was added along a 12% section of an existing shop-floor map. How should you update the ANT Server map?",
        "options": [
            "Perform a <= 0.6 m/s guided SLAM pass of the changed area and run a partial-map merge (<= 20% change), then verify localization.",
            "Drive at maximum speed to remap the entire plant from scratch.",
            "Disable the safety LiDAR so the new rack does not trigger obstacles."
        ],
        "correctIndex": 0,
        "consequences": [
            "Correct: Changes <= 20% qualify for a <= 0.6 m/s partial-map merge in ANT Server without a full plant remap.",
            "Incorrect: A full remap is unnecessary for a 12% local change and mapping must stay <= 0.6 m/s.",
            "Incorrect: Never disable safety LiDAR; safety zones are mandatory under ISO 3691-4."
        ]
    },
    "L4A": {
        "scenario": "{name}, an MES/WMS order retry arrives with the same idempotency_key after a brief Wi-Fi drop. How should the ANT Server integration handle it?",
        "options": [
            "Dispatch a second MoRo unit immediately so the line never waits.",
            "Deduplicate using idempotency_key and return the existing order_id / correlation_id state without creating a duplicate mission.",
            "Drop the message silently and wait for an operator to notice."
        ],
        "correctIndex": 1,
        "consequences": [
            "Incorrect: Dispatching a duplicate mission causes traffic deadlocks and double-pickups.",
            "Correct: Idempotent handling via idempotency_key prevents duplicate dispatches during network retries.",
            "Incorrect: Silent drops break MES/WMS state synchronization."
        ]
    },
    "L4B": {
        "scenario": "{name}, during a 24V MoRo <-> FANUC cell handshake, the PLC watchdog heartbeat stops toggling for > 2.0 s. What state must the cell interface enter?",
        "options": [
            "Hold the last motion command and wait 60 seconds before alerting.",
            "Freeze the handshake state machine immediately, inhibit cell entry/handoff, and require an operator/integrator fault-clear.",
            "Bypass the watchdog bit in the PLC so the FANUC robot keeps tending."
        ],
        "correctIndex": 1,
        "consequences": [
            "Incorrect: Holding motion on a stale watchdog risks a collision between MoRo and the FANUC cell.",
            "Correct: A watchdog timeout must freeze the handshake and inhibit entry until safely cleared.",
            "Incorrect: Never bypass a PLC watchdog; it is a core cell-synchronization safeguard."
        ]
    },
    "L5": {
        "scenario": "{name}, a trainee scores 84% on a module quiz but misses one safetyCritical question about E-Stop recovery. How do you record their module result?",
        "options": [
            "Pass them because 84% is above the 80% module pass mark.",
            "Mark the module as Not Yet Passed and require remediation/retake until both >= 80% and 100% of safetyCritical items are passed.",
            "Override the score manually in the cohort log."
        ],
        "correctIndex": 1,
        "consequences": [
            "Incorrect: Missing any safetyCritical question blocks progression regardless of overall percentage.",
            "Correct: Academy policy requires >= 80% overall AND 100% accuracy on all safetyCritical questions.",
            "Incorrect: Manual overrides violate Master Instructor certification governance."
        ]
    }
}

def extract_sop_steps(sec):
    pl = sec.get("practicalLab")
    if isinstance(pl, dict) and isinstance(pl.get("steps"), list) and len(pl["steps"]) >= 2:
        return [str(s).strip() for s in pl["steps"][:5] if str(s).strip()]
    steps = []
    for p in sec.get("content", []):
        for m in re.finditer(r"(?:^|\s)(?:Step\s+)?(\d+)[\.\)]\s+([^.;]+[.;]?)", str(p)):
            txt = m.group(2).strip()
            if len(txt) > 12:
                steps.append(txt)
    return steps[:5] if len(steps) >= 2 else []

updated = 0
for path in sorted((ROOT / "modules").glob("*.json")):
    data = json.loads(path.read_text(encoding="utf-8"))
    level = data.get("level", "L1")
    sections = data.get("sections", [])
    has_md = any("microDecision" in s for s in sections)
    changed = False

    for idx, sec in enumerate(sections):
        if "sopSteps" not in sec:
            steps = extract_sop_steps(sec)
            if steps:
                sec["sopSteps"] = steps
                changed = True
        if not has_md and idx == len(sections) - 1:
            sec["microDecision"] = LEVEL_MICRO_DECISIONS.get(level, LEVEL_MICRO_DECISIONS["L1"])
            has_md = True
            changed = True

    if changed:
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        updated += 1

print(f"Enriched {updated} module files across all 41 modules.")
