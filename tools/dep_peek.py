"""Probe: Adams County line dates."""
import subprocess
print(subprocess.run(["python", "-u", "collectors/pagewatch.py", "adams-county"], capture_output=True, text=True, timeout=1500).stdout[-3000:])
