"""Build cheatsheet.html (single offline file) from router.py + EXAM-PACK.md + console md files.
Run after any EXAM-PACK rebuild: python build_cheatsheet.py"""
import json, os, re, datetime
here = os.path.dirname(os.path.abspath(__file__))
from router import ROUTES
rd = lambda p: open(os.path.join(here, p), encoding="utf-8").read()
pack = rd("../EXAM-PACK.md"); mp = rd("MASTER-PROMPT-v2.md")
prompt = re.search(r"```\n(.*?)```", mp, re.S).group(1)
docs = {"Runbook": rd("RUNBOOK.md"), "Fallback": rd("FALLBACK.md"), "Pre-flight": rd("PREFLIGHT.md"), "Master prompt v2": mp}
js_data = "const ROUTES=" + json.dumps(ROUTES, ensure_ascii=False) + ";\nconst PACK=" + json.dumps(pack, ensure_ascii=False) + \
          ";\nconst DOCS=" + json.dumps(docs, ensure_ascii=False) + ";\nconst PROMPT=" + json.dumps(prompt, ensure_ascii=False) + ";"
html = rd("cheatsheet.template.html").replace("/*DATA*/", js_data.replace("</", "<\\/")).replace("{{BUILT}}", datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%MZ"))
open(os.path.join(here, "cheatsheet.html"), "w", encoding="utf-8").write(html)
print("cheatsheet.html", len(html) // 1024, "KB")
