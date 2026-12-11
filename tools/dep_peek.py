import sys
sys.path.insert(0, "collectors")
import civicplus as cp
m = [x for x in cp.MUNICIPALITIES if x["key"] == "girard-erie"][0] if hasattr(cp, "MUNICIPALITIES") else None
print("MUNI", m)
print("NEW", cp.collect(m))
