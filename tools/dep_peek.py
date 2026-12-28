"""Probe: test Pittsburgh collector fix (no commit of data)."""
import subprocess, sys
r = subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "pittsburgh-allegheny"], capture_output=True, text=True, timeout=3000)
out = r.stdout + r.stderr
print("\n".join(l for l in out.splitlines() if "Planning Commission" in l or "Development Activities" in l or "[pittsburgh" in l or "!" in l)[:20000])
