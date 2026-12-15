"""Probe: build a sample retail update and print it (gz+b64)."""
import os, sys, subprocess, gzip, base64
here = os.path.dirname(__file__)
subprocess.run([sys.executable, os.path.join(here, "retail_letter.py"), "7"], check=True)
b = base64.b64encode(gzip.compress(open("retail_letter.html", "rb").read())).decode()
for i in range(0, len(b), 3000):
    print("T B", b[i:i+3000])
