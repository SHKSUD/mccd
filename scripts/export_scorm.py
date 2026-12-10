import argparse
import html
import json
import os
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPORTS_DIR = os.path.join(ROOT, "exports")


def build_imsmanifest(mod):
    mid = mod["moduleId"]
    title = html.escape(f"{mid}: {mod['title']} — MoRo IMR Training Academy")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<manifest identifier="MORO-{mid}" version="1.2"
  xmlns="http://www.imsproject.org/xsd/imscp_rootv1p1p2"
  xmlns:adlcp="http://www.adlnet.org/xsd/adlcp_rootv1p2"
  xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <metadata>
    <schema>ADL SCORM</schema>
    <schemaversion>1.2</schemaversion>
  </metadata>
  <organizations default="ORG-{mid}">
    <organization identifier="ORG-{mid}">
      <title>{title}</title>
      <item identifier="ITEM-{mid}" identifierref="RES-{mid}">
        <title>{title}</title>
        <adlcp:masteryscore>{mod.get('quiz', {}).get('passingScore', 60)}</adlcp:masteryscore>
      </item>
    </organization>
  </organizations>
  <resources>
    <resource identifier="RES-{mid}" type="webcontent" adlcp:scormtype="sco" href="index.html">
      <file href="index.html"/>
      <file href="module.json"/>
    </resource>
  </resources>
</manifest>
"""


def build_sco_html(mod):
    mid = html.escape(mod["moduleId"])
    title = html.escape(mod["title"])
    mod_json = json.dumps(mod, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{mid}: {title} · MoRo Academy (SCORM 1.2)</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Inter',sans-serif;max-width:760px;margin:0 auto;padding:28px 20px 64px;color:#0A1D44;background:#F8FAFC;line-height:1.6}}
h1{{margin:0 0 8px;font-size:26px}} .meta{{color:#64748B;font-size:13px;margin-bottom:20px}}
.card{{background:#fff;border:1px solid #E2E8F0;border-radius:12px;padding:18px 20px;margin-bottom:16px}}
.badge{{display:inline-block;padding:2px 8px;border-radius:999px;background:#EFF6FF;color:#1E3A8A;font-size:11.5px;font-weight:700;margin-right:6px}}
.btn{{background:#0A1D44;color:#fff;border:none;border-radius:8px;padding:10px 18px;font-size:14px;font-weight:600;cursor:pointer}}
.q{{margin:14px 0}} label{{display:block;padding:6px 10px;border:1px solid #E2E8F0;border-radius:8px;margin:6px 0;cursor:pointer}}
#res{{margin-top:14px;font-weight:700}}
</style>
</head>
<body>
<div class="meta">MoRo IMR Training Academy &middot; SCORM 1.2 SCO &middot; {mid}</div>
<h1>{mid}: {title}</h1>
<div id="app"></div>
<script>
const MOD = {mod_json};
function findAPI(w){{let n=0;while(!w.API&&w.parent&&w.parent!==w&&n++<10)w=w.parent;return w.API||null;}}
const API = findAPI(window);
if(API){{try{{API.LMSInitialize("");API.LMSSetValue("cmi.core.lesson_status","incomplete");API.LMSCommit("");}}catch(e){{}}}}
const app=document.getElementById('app');
let html='';
if(MOD.complianceRefs&&MOD.complianceRefs.length){{
  html+='<div style="margin-bottom:14px">'+MOD.complianceRefs.map(c=>'<span class="badge">'+c.code+'</span>').join('')+'</div>';
}}
MOD.sections.forEach((s,i)=>{{
  html+='<div class="card"><h3>'+(i+1)+'. '+s.title+'</h3><p>'+s.content+'</p></div>';
}});
if(MOD.practicalLab){{
  const l=MOD.practicalLab;
  html+='<div class="card"><h3>Practical Lab: '+l.title+'</h3><ul>'+(l.steps||[]).map(x=>'<li>'+x+'</li>').join('')+'</ul></div>';
}}
if(MOD.quiz&&MOD.quiz.questions){{
  html+='<div class="card"><h3>Knowledge Check (Pass: '+MOD.quiz.passingScore+'%)</h3>';
  MOD.quiz.questions.forEach((q,qi)=>{{
    html+='<div class="q"><strong>Q'+(qi+1)+'. '+q.question+'</strong>'+q.options.map((o,oi)=>'<label><input type="radio" name="q'+qi+'" value="'+oi+'"> '+o+'</label>').join('')+'</div>';
  }});
  html+='<button class="btn" onclick="grade()">Submit &amp; Report Score</button><div id="res"></div></div>';
}}
app.innerHTML=html;
function grade(){{
  const qs=MOD.quiz.questions;let ok=0;
  qs.forEach((q,i)=>{{const c=document.querySelector('input[name="q'+i+'"]:checked');if(c&&Number(c.value)===q.correctAnswer)ok++;}});
  const pct=Math.round(100*ok/qs.length), pass=pct>=MOD.quiz.passingScore;
  document.getElementById('res').textContent='Score: '+pct+'% ('+ok+'/'+qs.length+') — '+(pass?'PASSED':'RETRY REQUIRED');
  if(API){{try{{API.LMSSetValue("cmi.core.score.raw",String(pct));API.LMSSetValue("cmi.core.lesson_status",pass?"passed":"failed");API.LMSCommit("");}}catch(e){{}}}}
}}
window.addEventListener('beforeunload',()=>{{if(API){{try{{API.LMSFinish("");}}catch(e){{}}}}}});
</script>
</body>
</html>
"""


def export_module(module_id, check=False):
    mod_path = os.path.join(ROOT, "modules", f"{module_id}.json")
    if not os.path.isfile(mod_path):
        print(f"ERROR: Module not found: {mod_path}")
        return 1
    with open(mod_path, "r", encoding="utf-8") as f:
        mod = json.load(f)

    os.makedirs(EXPORTS_DIR, exist_ok=True)
    zip_path = os.path.join(EXPORTS_DIR, f"MoRo_SCORM12_{module_id}.zip")
    manifest_xml = build_imsmanifest(mod)
    sco_html = build_sco_html(mod)
    mod_bytes = json.dumps(mod, indent=2, ensure_ascii=False)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("imsmanifest.xml", manifest_xml)
        zf.writestr("index.html", sco_html)
        zf.writestr("module.json", mod_bytes)

    if check:
        with zipfile.ZipFile(zip_path, "r") as zf:
            names = set(zf.namelist())
            assert {"imsmanifest.xml", "index.html", "module.json"}.issubset(names), f"Missing SCO files: {names}"
            ET.fromstring(zf.read("imsmanifest.xml"))
            html_out = zf.read("index.html").decode("utf-8")
            assert "LMSInitialize" in html_out and "cmi.core.score.raw" in html_out, "Missing SCORM 1.2 API hooks"
    print(f"[OK] Exported SCORM 1.2 package: {os.path.relpath(zip_path, ROOT)} ({os.path.getsize(zip_path)} bytes)")
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Export a MoRo module as a SCORM 1.2 LMS zip package")
    p.add_argument("--module", required=True, help="Module ID (e.g. L1-M1)")
    p.add_argument("--check", action="store_true", help="Validate XML manifest and SCO integrity")
    args = p.parse_args()
    sys.exit(export_module(args.module, check=args.check))
