import sys, os, subprocess
sys.path.insert(0, "tools")
r = subprocess.run([sys.executable, "tools/plan_sheets.py", "--assign-only"], capture_output=True, text=True)
print("LOG", r.stdout[-300:].replace("\n", " | "), r.stderr[-300:])
