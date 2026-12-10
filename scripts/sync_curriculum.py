import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LEVEL_ORDER = ["L1", "L2", "L3A", "L3B", "L4A", "L4B", "L5"]
LEVEL_RANK = {lv: i for i, lv in enumerate(LEVEL_ORDER)}

HOME_VIDEO_ENTRY = {
    "id": "V013",
    "title": "Your path in the Academy in 30 seconds",
    "level": "Start",
    "module": None,
    "moduleTitle": "",
    "section": 0,
    "sectionTitle": "",
    "duration": "0:30",
    "src": "videos/V013.mp4",
    "poster": "videos/V013.jpg",
    "placeholder": True,
    "transcript": (
        "Your path in the MoRo Academy. Seven levels, from awareness to master instructor. "
        "L1 Awareness: anyone on the floor. L2 Operator, then L3A Technician or L3B Programmer. "
        "L4A Systems Engineer or L4B Advanced Programmer. L5 Master Instructor trains others. "
        "From L2 up, you also show it in practice."
    ),
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def slugify_term(term):
    base = re.split(r"\s*\(", term, maxsplit=1)[0].strip().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    return slug or re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-")


def load_modules():
    mod_dir = os.path.join(ROOT, "modules")
    mods = []
    for fname in os.listdir(mod_dir):
        if not fname.endswith(".json"):
            continue
        data = load_json(os.path.join(mod_dir, fname))
        mods.append((fname, data))
    mods.sort(
        key=lambda item: (
            LEVEL_RANK.get(item[1].get("level", ""), 99),
            int(item[1].get("moduleNumber", 999)),
            item[0],
        )
    )
    return mods


def build_modules_index(mods):
    entries = []
    for fname, m in mods:
        entry = {
            "id": m["moduleId"],
            "title": m["title"],
            "level": m["level"],
            "duration": m.get("duration", ""),
            "file": f"modules/{fname}",
        }
        if m.get("scope"):
            entry["scope"] = m["scope"]
        entries.append(entry)
    return {"modules": entries}


def build_glossary(mods, version):
    by_key = {}
    for _, m in mods:
        mid = m["moduleId"]
        for sec in m.get("sections", []):
            for kt in sec.get("keyTerms", []):
                term = (kt.get("term") or "").strip()
                note = (kt.get("note") or "").strip()
                if not term:
                    continue
                key = slugify_term(term)
                if key not in by_key:
                    by_key[key] = {
                        "key": key,
                        "term": term,
                        "note": note,
                        "firstModule": mid,
                        "modules": [mid],
                        "others": [],
                    }
                else:
                    rec = by_key[key]
                    if mid not in rec["modules"]:
                        rec["modules"].append(mid)
                    if note and note != rec["note"] and not any(
                        o["module"] == mid and o["note"] == note for o in rec["others"]
                    ):
                        rec["others"].append({"module": mid, "note": note})
    terms = [by_key[k] for k in sorted(by_key.keys())]
    return {"version": version, "count": len(terms), "terms": terms}


def build_videos_index(mods):
    videos = []
    seen_ids = set()
    if os.path.isfile(os.path.join(ROOT, HOME_VIDEO_ENTRY["src"].replace("/", os.sep))):
        videos.append(HOME_VIDEO_ENTRY)
        seen_ids.add(HOME_VIDEO_ENTRY["id"])

    for _, m in mods:
        mid = m["moduleId"]
        for idx, sec in enumerate(m.get("sections", [])):
            v = sec.get("video")
            if not isinstance(v, dict) or not v.get("id") or not v.get("src"):
                continue
            vid = v["id"]
            src_abs = os.path.join(ROOT, v["src"].replace("/", os.sep))
            if not os.path.isfile(src_abs):
                continue
            if vid in seen_ids:
                continue
            seen_ids.add(vid)
            item = {
                "id": vid,
                "title": v.get("title", ""),
                "level": m.get("level", ""),
                "module": mid,
                "moduleTitle": m.get("title", ""),
                "section": idx,
                "sectionTitle": sec.get("title", ""),
                "duration": v.get("duration", ""),
                "src": v["src"],
                "poster": v.get("poster", ""),
                "placeholder": bool(v.get("placeholder", False)),
                "transcript": v.get("transcript", ""),
            }
            if v.get("card"):
                item["card"] = v["card"]
            videos.append(item)
    return {"videos": videos}


def sync(check_only=False):
    specs = load_json(os.path.join(ROOT, "canonical-specs.json"))
    version = specs.get("version", "2026-12-07")
    mods = load_modules()

    targets = {
        os.path.join(ROOT, "modules-index.json"): build_modules_index(mods),
        os.path.join(ROOT, "glossary.json"): build_glossary(mods, version),
        os.path.join(ROOT, "videos-index.json"): build_videos_index(mods),
    }

    drifted = []
    for path, payload in targets.items():
        rendered = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        rel = os.path.relpath(path, ROOT)
        current = None
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                current = f.read().replace("\r\n", "\n")
        if current != rendered:
            drifted.append(rel)
            if not check_only:
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(rendered)
                print(f"  [SYNC] Updated {rel}")
        else:
            print(f"  [OK] {rel} is up to date")

    if check_only and drifted:
        print(f"ERROR: SSOT drift detected in: {', '.join(drifted)}")
        print("Run: python scripts/sync_curriculum.py")
        return 1

    print(
        f"SSOT Summary: {len(mods)} modules, "
        f"{targets[os.path.join(ROOT, 'glossary.json')]['count']} glossary terms, "
        f"{len(targets[os.path.join(ROOT, 'videos-index.json')]['videos'])} indexed videos."
    )
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sync MoRo SSOT indexes from modules/*.json")
    parser.add_argument("--check", action="store_true", help="Fail if generated files differ from disk")
    args = parser.parse_args()
    sys.exit(sync(check_only=args.check))
