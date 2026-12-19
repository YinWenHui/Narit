"""Render every ```mermaid block in the library to SVG (validates syntax). Needs: npm i @mermaid-js/mermaid-cli
python tools/check_mermaid.py [mmdc path]"""
import re, os, sys, glob, json, subprocess, tempfile
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mmdc = sys.argv[1] if len(sys.argv) > 1 else "mmdc"
cfg = tempfile.mktemp(suffix=".json"); json.dump({"executablePath": "/opt/pw-browsers/chromium", "args": ["--no-sandbox", "--headless"]}, open(cfg, "w"))
out = os.path.join(root, "tools", "mermaid_svg"); os.makedirs(out, exist_ok=True); bad = 0; n = 0
for f in sorted(glob.glob(os.path.join(root, "**", "*.md"), recursive=True)):
    for k, blk in enumerate(re.findall(r"```mermaid\n(.*?)```", open(f).read(), re.S)):
        n += 1; src = tempfile.mktemp(suffix=".mmd"); open(src, "w").write(blk)
        name = os.path.relpath(f, root).replace("/", "_").replace(".md", f"_{k}.svg")
        r = subprocess.run([mmdc, "-q", "-p", cfg, "-i", src, "-o", os.path.join(out, name)], capture_output=True, text=True)
        ok = r.returncode == 0; bad += not ok
        print(("OK   " if ok else "FAIL ") + os.path.relpath(f, root) + f" #{k}" + ("" if ok else "\n" + r.stderr[-400:]))
print(f"{n - bad}/{n} diagrams render"); sys.exit(1 if bad else 0)
