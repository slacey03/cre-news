"""Dry run: new CivicPlus towns (collect only; nothing loaded, no AI)."""
import subprocess, sys
subprocess.run([sys.executable, "-u", "collectors/civicplus.py", "abington-montgomery", "norristown-montgomery", "lower-providence-montgomery",
                "limerick-montgomery", "upper-providence-montgomery", "whitpain-montgomery", "lansdale-montgomery", "pottstown-montgomery",
                "bristol-bucks", "buckingham-bucks", "hanover-york"])
