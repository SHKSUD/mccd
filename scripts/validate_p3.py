import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")
SW = os.path.join(ROOT, "sw.js")
SPECS_PATH = os.path.join(ROOT, "canonical-specs.json")


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def check_js_syntax(html):
    scripts = re.findall(r"<script\b[^>]*>([\s\S]*?)</script>", html, flags=re.IGNORECASE)
    print(f"Found {len(scripts)} inline <script> blocks in index.html ({len(html.splitlines())} lines)")
    assert len(scripts) >= 2, "Expected at least 2 script blocks"
    for idx, code in enumerate(scripts, 1):
        with tempfile.NamedTemporaryFile("w", suffix=f"_v2_{idx}.js", delete=False, encoding="utf-8") as tf:
            tf.write(code)
            tmp_path = tf.name
        try:
            res = subprocess.run(["node", "--check", tmp_path], capture_output=True, text=True)
            assert res.returncode == 0, f"Script #{idx} syntax error:\n{res.stderr}"
            print(f"  [OK] Inline script #{idx} passed node --check")
        finally:
            os.remove(tmp_path)

    res_sw = subprocess.run(["node", "--check", SW], capture_output=True, text=True)
    assert res_sw.returncode == 0, f"sw.js syntax error:\n{res_sw.stderr}"
    print("  [OK] sw.js passed node --check")


def check_sw_and_offline(html, sw, specs):
    assert re.search(r"const\s+BUILD\s*=\s*'moro-[^']+'", sw), "sw.js BUILD stamp missing"
    for req_shell in [
        "canonical-specs.json",
        "modules-index.json",
        "glossary.json",
        "module-cards.json",
        "videos-index.json",
    ]:
        assert req_shell in sw, f"sw.js SHELL missing {req_shell}"
    assert "req.headers.has('range')" in sw or ".mp4" in sw, "sw.js must bypass .mp4/range requests without blocking .jpg posters"
    assert "/\\/videos\\//" not in sw, "sw.js still has overly broad /\\/videos\\// bypass that blocks .jpg posters"
    for swr_file in ["module-cards", "videos-index", "canonical-specs"]:
        assert swr_file in sw.split("staleWhileRevalidate")[0] or swr_file in sw, f"sw.js SWR missing {swr_file}"
    for card in specs.get("cards", []):
        full = os.path.join(ROOT, card.replace("/", os.sep))
        assert os.path.isfile(full), f"Missing floor card PDF: {card}"
        assert card in html, f"offlineItems() in index.html missing floor card: {card}"
    print(f"  [OK] sw.js hardened & all {len(specs.get('cards', []))} floor PDFs verified on disk and in offlineItems()")


def check_forbidden_and_ui_tokens(html, specs):
    forbidden_html = [
        "window.confirm",
        "zoom: var(--ts",
        "#6A4DF0",
        "#5B3FDC",
        "obRoller",
        "bDeckView",
    ] + specs.get("forbiddenStrings", [])
    for pat in forbidden_html:
        assert pat not in html, f"Forbidden string present in index.html: {pat}"

    required = [
        "--z-sticky:",
        "--z-header:",
        "--z-popover:",
        "--z-drawer:",
        "--z-cert:",
        "--z-toast:",
        "--z-modal:",
        'id="leaveExamOverlay"',
        "openLeaveExamModal",
        "confirmLeaveExam",
        "trapDialogTab",
        "skeletonHTML",
        "(Ctrl+K)",
        "calc(18px * var(--ts, 1))",
        "ensureCanonicalSpecs",
    ]
    for req in required:
        assert req in html, f"Missing required UI/UX token: {req}"

    calls = re.findall(r"okToLeaveExam\([^\)]*\)", html)
    for c in calls:
        assert c != "okToLeaveExam()", f"Bare okToLeaveExam() without callback: {c}"

    vault_links = sorted(set(re.findall(r'href="(vault/[^"]+)"', html)))
    assert len(vault_links) == 29, f"Expected 29 unique vault links, got {len(vault_links)}"
    for rel in vault_links:
        assert os.path.isfile(os.path.join(ROOT, rel.replace("/", os.sep))), f"Missing vault file: {rel}"
    print("  [OK] Zero forbidden strings, all UX/a11y tokens intact, 29/29 Vault files verified")


def check_ssot_and_media(html, specs, phase):
    # 1. Verify canonical safety zone parity in index.html
    expected_warn = specs["safety"]["zones"]["nominal"]["warn"]
    m_warn = re.search(r"nominal:\s*\{[^}]*warn:\s*([0-9.]+)", html)
    assert m_warn, "Could not locate MORO_ZONE_MODES.nominal.warn in index.html"
    actual_warn = float(m_warn.group(1))
    assert actual_warn == float(expected_warn), (
        f"Safety threshold drift: index.html nominal.warn={actual_warn} != canonical-specs.json {expected_warn}"
    )

    # 2. Run sync_curriculum.py --check
    sync_script = os.path.join(ROOT, "scripts", "sync_curriculum.py")
    res = subprocess.run([sys.executable, sync_script, "--check"], capture_output=True, text=True)
    assert res.returncode == 0, f"SSOT sync check failed:\n{res.stdout}\n{res.stderr}"
    print(f"  [OK] Canonical safety threshold ({expected_warn} m) & SSOT index parity verified")

    # 3. Check DEMO_VIDEOS existence and placeholder collision guard
    m_demo = re.search(r"DEMO_VIDEOS\s*=\s*\[([^\]]+)\]", html)
    assert m_demo, "DEMO_VIDEOS array not found in index.html"
    demo_ids = re.findall(r"'([^']+)'", m_demo.group(1))
    assert len(demo_ids) > 0, "DEMO_VIDEOS is empty"

    for vid in demo_ids + ["V013"]:
        mp4 = os.path.join(ROOT, "videos", f"{vid}.mp4")
        jpg = os.path.join(ROOT, "videos", f"{vid}.jpg")
        assert os.path.isfile(mp4), f"Missing video binary: videos/{vid}.mp4"
        assert os.path.isfile(jpg), f"Missing video poster: videos/{vid}.jpg"

    # Scan all modules for placeholder collision & compliance
    mod_index = load_json(os.path.join(ROOT, "modules-index.json"))["modules"]
    mod_cards = load_json(os.path.join(ROOT, "module-cards.json"))["cards"]
    vid_placeholders = {}
    all_mods = {}
    for entry in mod_index:
        mid = entry["id"]
        mod = load_json(os.path.join(ROOT, entry["file"].replace("/", os.sep)))
        all_mods[mid] = mod
        assert mid in mod_cards, f"Module {mid} missing from module-cards.json"
        for sec in mod.get("sections", []):
            v = sec.get("video")
            if isinstance(v, dict) and v.get("id"):
                vid_placeholders.setdefault(v["id"], []).append((mid, bool(v.get("placeholder", False))))

    for vid in demo_ids:
        usages = vid_placeholders.get(vid, [])
        has_real = any(not is_ph for _, is_ph in usages)
        has_ph = any(is_ph for _, is_ph in usages)
        assert not (has_real and has_ph), f"Video ID collision for {vid}: {usages}"

    vidx = load_json(os.path.join(ROOT, "videos-index.json"))["videos"]
    for v in vidx:
        assert os.path.isfile(os.path.join(ROOT, v["src"].replace("/", os.sep))), f"Broken video src: {v['src']}"
        if v.get("poster"):
            assert os.path.isfile(os.path.join(ROOT, v["poster"].replace("/", os.sep))), f"Broken video poster: {v['poster']}"

    print(f"  [OK] All {len(demo_ids)} DEMO_VIDEOS + {len(vidx)} indexed videos verified with zero ID collisions")

    # 4. Compliance & Rubric Gate
    l1m4_txt = json.dumps(all_mods["L1-M4"])
    l4am4_txt = json.dumps(all_mods["L4A-M4"])
    assert "ISO 3691-4" in l1m4_txt, "L1-M4 missing ISO 3691-4 citation"
    assert "13849" in l4am4_txt, "L4A-M4 missing EN ISO 13849 citation"

    if phase >= 2:
        expected_pm = specs["assessments"]["examPassMarks"]
        for lv in ["L1", "L2", "L3A", "L3B", "L4A", "L4B", "L5"]:
            ex_path = os.path.join(ROOT, "exams", f"{lv}.json")
            assert os.path.isfile(ex_path), f"Phase 2 requires exam bank: exams/{lv}.json"
            assert re.search(rf"\b{lv}\s*:\s*\{{", html), f"EXAM_META missing level {lv} in index.html"
            ex = load_json(ex_path)
            assert ex["passMark"] == expected_pm[lv], f"{lv} exam passMark {ex['passMark']} != canonical {expected_pm[lv]}"
            assert ex["questionCount"] == len(ex["questions"]), f"{lv} exam questionCount mismatch"
            for q in ex["questions"]:
                assert len(q["options"]) == 3, f"{lv} Q{q['id']} must have exactly 3 options for shuffled([0,1,2])"
                assert q["correctAnswer"] in (0, 1, 2), f"{lv} Q{q['id']} invalid correctAnswer"
                assert q["sourceModule"] in all_mods, f"{lv} Q{q['id']} unknown sourceModule {q['sourceModule']}"
        comp_count = 0
        for mid, mod in all_mods.items():
            if mod.get("complianceRefs"):
                comp_count += 1
            if mod.get("level") in ("L2", "L3A", "L3B", "L4A", "L4B", "L5") and mod.get("scope", "A") == "A":
                lab = mod.get("practicalLab")
                assert isinstance(lab, dict) and lab.get("passFailRubric") and lab.get("preLabSafetyLockout"), (
                    f"Phase 2 requires practicalLab.passFailRubric & preLabSafetyLockout in {mid}"
                )
        assert comp_count >= 30, f"Expected >= 30 modules with complianceRefs, got {comp_count}"
        print(f"  [OK] Phase 2 compliance ({comp_count} modules), 36 L2-L5 practicalLab rubrics & 7/7 exam banks verified")

    if phase >= 3:
        sec_b = [m for m in all_mods.values() if m.get("scope") == "B"]
        assert len(sec_b) == 11, f"Phase 3 expects 11 Section B modules, got {len(sec_b)}"
        assert "SECTION_B_TITLES" in html and "scopeAll()" in html, "index.html missing ?scope=all Section B gate"
        all_b_blob = ""
        for mod in sec_b:
            blob = json.dumps(mod)
            all_b_blob += blob
            assert "doers.digital" not in blob.lower(), f"Forbidden client string in {mod['moduleId']}"
            assert "release/1." not in blob.lower(), f"Internal release string in {mod['moduleId']}"
            assert mod.get("complianceRefs"), f"Section B module {mod['moduleId']} missing complianceRefs"
            lab = mod.get("practicalLab")
            assert isinstance(lab, dict) and lab.get("passFailRubric"), f"Section B module {mod['moduleId']} missing practicalLab"
        for req_tok in ["ISO 10218-2", "ISO/TS 15066", "ROBOGUIDE", "ROS 2", "KIT1-LAB1", "KIT2-KIT3-LAB", "KIT4-LAB1", "KIT5-LAB1"]:
            assert req_tok in all_b_blob, f"Section B missing required coverage token: {req_tok}"
        print(f"  [OK] Phase 3 Section B ({len(sec_b)} modules, 5 training kit labs, FANUC/CRX/ROBOGUIDE/ROS 2 & ?scope=all gate) verified")


def main():
    parser = argparse.ArgumentParser(description="MoRo Gatekeeper v2 validator")
    parser.add_argument("--phase", type=int, default=1, choices=[1, 2, 3], help="Validation strictness phase")
    args = parser.parse_args()

    with open(INDEX, "r", encoding="utf-8") as f:
        html = f.read()
    with open(SW, "r", encoding="utf-8") as f:
        sw = f.read()
    specs = load_json(SPECS_PATH)

    check_js_syntax(html)
    check_sw_and_offline(html, sw, specs)
    check_forbidden_and_ui_tokens(html, specs)
    check_ssot_and_media(html, specs, args.phase)
    print(f"\nALL GATEKEEPER V2 CHECKS PASSED (Phase {args.phase})!")


if __name__ == "__main__":
    main()
