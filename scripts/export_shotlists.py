import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_PATH = os.path.join(ROOT, "docs", "WP3_Video_Shot_Lists.md")


def main():
    mod_index = json.load(open(os.path.join(ROOT, "modules-index.json"), encoding="utf-8"))["modules"]
    rows = []
    seen = set()
    for entry in mod_index:
        mod = json.load(open(os.path.join(ROOT, entry["file"].replace("/", os.sep)), encoding="utf-8"))
        for idx, sec in enumerate(mod.get("sections", [])):
            v = sec.get("video")
            if not isinstance(v, dict) or not v.get("id"):
                continue
            key = (v["id"], mod["moduleId"])
            if key in seen:
                continue
            seen.add(key)
            status = "Live Footage" if not v.get("placeholder", True) else "Placeholder (Needs Shoot)"
            on_disk = os.path.isfile(os.path.join(ROOT, v.get("src", "").replace("/", os.sep)))
            rows.append({
                "id": v["id"],
                "module": mod["moduleId"],
                "section": f"Sec {idx + 1}: {sec['title']}",
                "title": v.get("title", ""),
                "duration": v.get("duration", "0:30"),
                "status": status,
                "on_disk": "Yes" if on_disk else "Not yet",
                "transcript": v.get("transcript", "").replace("\n", " ").strip(),
            })

    rows.sort(key=lambda r: r["id"])
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    lines = [
        "# MoRo IMR Training Academy — WP3 Video & Photo Shot-Lists",
        "",
        f"Auto-generated from `modules/*.json` ({len(rows)} video slots across the curriculum).",
        "",
        "| Video ID | Module | Section | Title | Duration | Status | File on Disk |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for r in rows:
        lines.append(
            f"| `{r['id']}` | `{r['module']}` | {r['section']} | {r['title']} | {r['duration']} | {r['status']} | {r['on_disk']} |"
        )
    lines.append("")
    lines.append("## Narration & Caption Scripts")
    lines.append("")
    for r in rows:
        lines.append(f"### `{r['id']}` — {r['title']} (`{r['module']}` · {r['duration']})")
        lines.append(f"- **Production Status:** {r['status']}")
        lines.append(f"- **Script / Captions:** {r['transcript'] or '[TBD: DiFacto Input]'}")
        lines.append("")

    with open(OUT_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print(f"[OK] Generated {os.path.relpath(OUT_PATH, ROOT)} ({len(rows)} video slots)")


if __name__ == "__main__":
    main()
