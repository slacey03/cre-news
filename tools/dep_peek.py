"""Dry run of the improved project linker: counts before/after, statuses, sample merges. Saves nothing."""
import os, runpy, sys
os.environ["LINK_DRY"] = "1"
sys.argv = ["link_projects.py"]
runpy.run_path("tools/link_projects.py", run_name="__main__")
