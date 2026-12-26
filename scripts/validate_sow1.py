#!/usr/bin/env python3
"""
SOW 1 Sign-Off Gatekeeper Validator for release/1.2.1 (41 SOW 1 Modules).
Zero external dependencies (Python 3 stdlib + node --check).
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ERRORS = []
WARNINGS = []


def err(msg):
    ERRORS.append(msg)
    print(f"  [FAIL] {msg}")


def ok(msg):
    print(f"  [PASS] {msg}")


def check_js_syntax():
    print("\n1. JS Syntax Check (index.html inline scripts + sw.js)")
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>", html, flags=re.S | re.I)
    if not scripts:
        err("No inline <script> blocks found in index.html")
        return
    for idx, body in enumerate(scripts, 1):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(body)
            tmp_path = tf.name
        try:
            res = subprocess.run(["node", "--check", tmp_path], capture_output=True, text=True)
            if res.returncode != 0:
                err(f"index.html inline script #{idx} syntax error: {res.stderr.strip()}")
        finally:
            os.unlink(tmp_path)
    res_sw = subprocess.run(["node", "--check", str(ROOT / "sw.js")], capture_output=True, text=True)
    if res_sw.returncode != 0:
        err(f"sw.js syntax error: {res_sw.stderr.strip()}")
    if not any("syntax error" in e for e in ERRORS):
        ok(f"All {len(scripts)} inline <script> blocks in index.html + sw.js pass node --check")


def check_modules():
    print("\n2. SOW 1 Module Inventory, 80% Pass Mark, Safety-Critical & Practical Labs")
    mod_dir = ROOT / "modules"
    files = sorted(mod_dir.glob("*.json"))
    if len(files) != 41:
        err(f"Expected exactly 41 SOW 1 modules in modules/, found {len(files)}")
    else:
        ok("Exactly 41 SOW 1 modules present (zero Section B mixing)")

    sec_b = [f.name for f in files if f.name.startswith(("L3C-", "L4C-"))]
    if sec_b:
        err(f"Section B modules found on release/1.2.1: {sec_b}")

    sc_modules = 0
    lab_modules = 0
    l2_to_l5_count = 0
    widget_count = 0
    banned_global = [
        "A-500",
        "A-1000",
        "Lift & Rotate",
        "Material Movement Trolley",
        "once multi-plant case examples are available",
        "anthropomorph",
    ]

    for f in files:
        raw = f.read_text(encoding="utf-8")
        data = json.loads(raw)
        mid = data.get("id", f.stem)
        lvl = data.get("level", "")

        for b in banned_global:
            if b.lower() in raw.lower():
                err(f"{mid}: contains banned legacy string '{b}'")
        if mid == "L4B-M3" and re.search(r"\btrolleys?\b", raw, flags=re.I):
            err("L4B-M3: still contains legacy term 'trolley(s)'")

        quiz = data.get("quiz") or {}
        if quiz.get("passingScore") != 80:
            err(f"{mid}: quiz.passingScore is {quiz.get('passingScore')}, expected 80")
        qs = quiz.get("questions") or []
        if len(qs) < 5:
            err(f"{mid}: quiz has only {len(qs)} questions, expected >= 5")
        if any(q.get("safetyCritical") for q in qs):
            sc_modules += 1

        if lvl != "L1":
            l2_to_l5_count += 1
            lab = data.get("practicalLab")
            if not isinstance(lab, dict):
                err(f"{mid}: missing structured practicalLab")
            else:
                for k in ("labCode", "title", "preLabSafetyLockout", "steps", "passFailRubric"):
                    if not lab.get(k):
                        err(f"{mid}: practicalLab missing '{k}'")
                lab_modules += 1

        for sec in data.get("sections") or []:
            if sec.get("widget"):
                widget_count += 1
            vid = sec.get("video")
            if isinstance(vid, dict) and vid.get("src"):
                if not (ROOT / vid["src"]).exists():
                    err(f"{mid}: missing video asset {vid['src']}")
                if vid.get("poster") and not (ROOT / vid["poster"]).exists():
                    err(f"{mid}: missing video poster {vid['poster']}")

    if sc_modules < 10:
        err(f"Expected >= 10 modules with safetyCritical quiz flags, found {sc_modules}")
    else:
        ok(f"Safety-critical must-pass flags active across {sc_modules} core modules")

    if lab_modules == l2_to_l5_count == 36:
        ok("All 36/36 L2-L5 modules have structured practicalLab cards")
    else:
        err(f"Practical labs coverage: {lab_modules}/{l2_to_l5_count} (expected 36/36)")

    ok(f"Declarative interactive widgets wired: {widget_count}")


def check_exams_and_specs():
    print("\n3. Canonical Specs & All 7 Level Exams (L1-L5)")
    specs = json.loads((ROOT / "canonical-specs.json").read_text(encoding="utf-8"))
    if specs.get("assessments", {}).get("modulePassMark") != 80:
        err("canonical-specs.json assessments.modulePassMark != 80")
    else:
        ok("canonical-specs.json modulePassMark == 80")

    expected_levels = ["L1", "L2", "L3A", "L3B", "L4A", "L4B", "L5"]
    exam_pass_marks = specs.get("assessments", {}).get("examPassMarks", {})
    for lv in expected_levels:
        p = ROOT / "exams" / f"{lv}.json"
        if not p.exists():
            err(f"Missing exam file: exams/{lv}.json")
            continue
        ex = json.loads(p.read_text(encoding="utf-8"))
        if ex.get("passMark") != exam_pass_marks.get(lv):
            err(f"exams/{lv}.json passMark is {ex.get('passMark')}, expected {exam_pass_marks.get(lv)}")
        qs = ex.get("questions") or []
        if len(qs) < 5:
            err(f"exams/{lv}.json has only {len(qs)} questions")
        for i, q in enumerate(qs):
            opts = q.get("options") or []
            if len(opts) != 4:
                err(f"exams/{lv}.json Q{i+1} has {len(opts)} options (expected 4)")
            ca = q.get("correctAnswer")
            if not isinstance(ca, int) or not (0 <= ca < len(opts)):
                err(f"exams/{lv}.json Q{i+1} invalid correctAnswer {ca}")
        if lv == "L2":
            prac = (ex.get("practical") or "").lower()
            if "dock" not in prac or "charg" not in prac:
                err("exams/L2.json practical prompt must cover docking and charging")
    if not any("exams/" in e for e in ERRORS):
        ok("All 7/7 Level Exams (L1, L2, L3A, L3B, L4A, L4B, L5) valid with 4-option MCQs & canonical passMarks")


def check_assets_and_scrub():
    print("\n4. Legacy Leak Scrub, Media Assets & Service Worker Hardening")
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    for b in ("Lift & Rotate", "Material Movement Trolley"):
        if b.lower() in html.lower():
            err(f"index.html contains banned legacy string '{b}'")

    vi = (ROOT / "videos-index.json").read_text(encoding="utf-8")
    for b in ("towing", "cobot"):
        if re.search(rf"\b{re.escape(b)}\b", vi, flags=re.I):
            err(f"videos-index.json contains banned legacy string '{b}'")

    for lv in ("L1", "L2", "L3A", "L3B", "L4A", "L4B", "L5"):
        ex_raw = (ROOT / "exams" / f"{lv}.json").read_text(encoding="utf-8")
        for b in ("Lift & Rotate", "Material Movement Trolley"):
            if b.lower() in ex_raw.lower():
                err(f"exams/{lv}.json contains banned legacy string '{b}'")

    mc_raw = (ROOT / "module-cards.json").read_text(encoding="utf-8")
    for b in ("Lift & Rotate", "Material Movement Trolley", "to be confirmed", "not yet confirmed", "Assessment Framework"):
        if b.lower() in mc_raw.lower():
            err(f"module-cards.json contains banned/draft string '{b}'")

    gl_raw = (ROOT / "glossary.json").read_text(encoding="utf-8")
    for b in ("Lift & Rotate", "Material Movement Trolley"):
        if b.lower() in gl_raw.lower():
            err(f"glossary.json contains banned legacy string '{b}'")

    m_demo = re.search(r"DEMO_VIDEOS\s*=\s*\[([^\]]+)\]", html)
    if not m_demo:
        err("DEMO_VIDEOS array not found in index.html")
    else:
        vids = re.findall(r"'(V\d+)'", m_demo.group(1))
        if "V048" not in vids:
            err("V048 (CNC walkthrough) not listed in DEMO_VIDEOS")
        missing_media = []
        for vid in vids:
            if not (ROOT / "videos" / f"{vid}.mp4").exists():
                missing_media.append(f"videos/{vid}.mp4")
            if not (ROOT / "videos" / f"{vid}.jpg").exists():
                missing_media.append(f"videos/{vid}.jpg")
        if missing_media:
            err(f"Missing DEMO_VIDEOS assets on disk: {missing_media}")
        else:
            ok(f"All {len(vids)} DEMO_VIDEOS (.mp4 + .jpg, incl. V048) verified on disk")

    cards = list((ROOT / "cards").glob("*.pdf"))
    if len(cards) < 4:
        err(f"Expected >= 4 reference card PDFs in cards/, found {len(cards)}")
    else:
        ok(f"{len(cards)} printable reference cards verified in cards/")

    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    if "v121" not in sw:
        err("sw.js BUILD version does not include 'v121'")
    if "range" not in sw or "mp4" not in sw or "webm" not in sw:
        err("sw.js missing narrowed video range/mp4/webm bypass")
    else:
        ok("sw.js hardened (v121 cache key + range/.mp4/.webm bypass)")


def check_sync():
    print("\n5. Curriculum Metadata Sync Check")
    res = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_curriculum.py"), "--check"], capture_output=True, text=True)
    if res.returncode != 0:
        err(f"sync_curriculum.py --check failed: {res.stdout.strip()} {res.stderr.strip()}")
    else:
        ok(f"sync_curriculum.py --check passed ({res.stdout.strip()})")


def check_hardening_and_ios():
    print("\n6. Hardening, Regression Guardrails & iOS Readiness")
    # 1. Integer sectionId check across all 41 modules
    bad_sids = []
    for p in sorted((ROOT / "modules").glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        for idx, s in enumerate(d.get("sections", []), 1):
            if not isinstance(s.get("sectionId"), int):
                bad_sids.append(f"{p.stem}-S{idx}:{s.get('sectionId')}")
    if bad_sids:
        err(f"Non-integer sectionId values found: {bad_sids}")
    else:
        ok("All module sections use integer sectionId schema")

    # 2. canonical-specs.json self-contradiction check
    specs = json.loads((ROOT / "canonical-specs.json").read_text(encoding="utf-8"))
    variants = set((specs.get("variants") or {}).keys())
    forbidden = set(specs.get("forbiddenStrings") or [])
    clash = variants & forbidden
    if clash:
        err(f"canonical-specs.json variants also in forbiddenStrings: {sorted(clash)}")
    else:
        ok("canonical-specs.json variants and forbiddenStrings are consistent")

    # 3. Orphan video file check
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    vidx = (ROOT / "videos-index.json").read_text(encoding="utf-8")
    orphans = [p.name for p in sorted((ROOT / "videos").iterdir()) if p.is_file() and p.name not in html and p.name not in vidx]
    if orphans:
        err(f"Unreferenced orphan files in videos/: {orphans}")
    else:
        ok("Zero unreferenced orphan files in videos/")

    # 4. Hidden-module progression guard + iOS & Vercel Vault framing
    if "HIDDEN_MODULES" not in html or "activeLevelCount" not in html:
        err("index.html missing HIDDEN_MODULES / activeLevelCount deadlock guard")
    elif "viewport-fit=cover" not in html or "isIOSDevice" not in html:
        err("index.html missing iOS viewport-fit=cover or isIOSDevice speech guard")
    else:
        ok("HIDDEN_MODULES deadlock guard & iOS Safari optimizations verified")

    vj = (ROOT / "vercel.json").read_text(encoding="utf-8")
    if '"DENY"' in vj or "frame-ancestors 'none'" in vj:
        err("vercel.json blocks same-origin DiFACTO Vault iframe")
    else:
        ok("vercel.json allows SAMEORIGIN framing for DiFACTO Vault")


def main():
    print("=== MoRo SOW 1 Sign-Off Validator (release/1.2.1) ===")
    check_js_syntax()
    check_modules()
    check_exams_and_specs()
    check_assets_and_scrub()
    check_sync()
    check_hardening_and_ios()
    print("\n" + "=" * 52)
    if ERRORS:
        print(f"FAILED: {len(ERRORS)} error(s) found.")
        sys.exit(1)
    print("ALL SOW 1 SIGN-OFF GATES PASSED (0 errors).")


if __name__ == "__main__":
    main()
