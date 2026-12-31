"""Probe: full collect test for new plan sources."""
import json, os, sys, tempfile
sys.path.insert(0, "collectors")
import pagewatch as pw
pw.DATA_DIR = tempfile.mkdtemp()
PC = "Planning Commission"
MJ_DEV = {"undated": True, "keep": True, "heading": r"mtjoytwp\.org/(?!events|category|our-township|wp-)[a-z0-9-]+/?$",
          "match": r"^(?!.*(minutes|review|letter|study|deed|petition|amendment|approval|traffic|report|memorandum|delineation|certification|owners|trip|volume|roadway|sound|electrical|application|scheduling|notice|limit.trucks|zoning.data)).*(plan|rendering|drawing)"}
sites = [
  ("mount-joy-lancaster", "Mount Joy Township", "Lancaster", [
     ("https://www.mtjoytwp.org/events/", None, {"follow": r"mtjoytwp\.org/events/(?!list|category|month|today|page|holiday)[a-z0-9-]+/?$", "undated_pages": 30}),
     ("https://www.mtjoytwp.org/category/development/", PC, MJ_DEV)]),
  ("hampden-cumberland-plans", "Hampden Township", "Cumberland", [
     ("https://www.hampdentownship.us/government/planning_commission/current_plans_and_proposed_text_amendments.php", PC,
      {"undated": True, "keep": True, "row": True, "row_chars": 200,
       "match": r"^(?!.*(cover l|amendment|ordinance|application\.pdf|request|chapter 22|exhibit 10)).*(site|plan|layout|grading|proposed development|rendering|sketch|subdivision|existing conditions|presentation)"})]),
]
for s in sites:
    try:
        n = pw.collect(s)
        idx = json.load(open(os.path.join(pw.DATA_DIR, s[0], "documents.json")))
        print("SITE", s[0], "saved", n, "index", len(idx))
        for k, d in sorted(idx.items(), key=lambda kv: kv[1].get("meeting_date", ""), reverse=True)[:40]:
            print("  D", d.get("meeting_date"), d.get("board"), d.get("kind"), (d.get("title") or "")[:90], d.get("pages"))
    except Exception as e:
        import traceback; traceback.print_exc()
