"""
ZoningTrack page watcher: for municipalities whose websites are custom-built (WordPress, Joomla, Wix, hand-coded...),
watch the specific pages where each board posts its agendas and minutes, and pick up new dated documents.

Each site lists one or more pages. A page either belongs to one board (Planning Commission, Zoning Hearing Board,
the governing body) or mixes boards, in which case the board is read from each link's text or file name. Only boards
that matter for development are kept (parks, environmental, library, pension and similar are skipped). A document needs
a meeting date in its link text or file name and must fall within LOOKBACK_DAYS; files already collected are skipped.

Robots-aware and paced per host (shared PoliteSession), keeps going if a site or a file fails, records health for the
daily health check. Output: data/<key>/documents.json and data/<key>/text/<doc_id>.txt (same format as civicplus).
"""
import hashlib, html as htmllib, io, json, os, re, sys, zipfile
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urljoin, urlparse, unquote

from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(__file__))
from civicplus import PoliteSession, pdf_text, ocr_text, FOUND, record_health, year_archive_pages

LOOKBACK_DAYS = int(os.environ.get("LOOKBACK_DAYS", "190"))
MAX_NEW = int(os.environ.get("MAX_NEW", "60"))   # new files fetched per town per run
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

PC, ZHB = "Planning Commission", "Zoning Hearing Board"
# (key, name, county, [(page url, board or None = read from each link)])
SITES = [
    ("reading", "City of Reading", "Berks", [
        ("https://www.readingpa.gov/planning-commission-1", PC),
        ("https://www.readingpa.gov/zoning-hearing-board", ZHB),
        ("https://www.readingpa.gov/council-meeting-minutes-and-agendas", "City Council")]),
    # ---- Lehigh Valley: more towns (Dec 2026) ----
    ("wilson", "Wilson Borough", "Northampton", [
        ("https://www.wilsonborough.org/boards-and-commissions/council/council-meeting-agendas/", "Borough Council", {"match": r"/uploads/20\d\d/"}),
        ("https://www.wilsonborough.org/boards-and-commissions/council/meetings-minutes/", "Borough Council", {"match": r"/uploads/20\d\d/", "kind": "minutes"}),
        ("https://www.wilsonborough.org/boards-and-commissions/planning-commission/agenda/", "Planning Commission", {"match": r"/uploads/20\d\d/"}),
        ("https://www.wilsonborough.org/boards-and-commissions/planning-commission/minutes/", "Planning Commission", {"match": r"/uploads/20\d\d/", "kind": "minutes"}),
        ("https://www.wilsonborough.org/boards-and-commissions/zoning-board/zoning-hearing-board/", "Zoning Hearing Board", {"match": r"/uploads/20\d\d/"})]),
    # ---- Lehigh Valley gap towns (Dec 18, 2026): each page tested with find_docs before adding ----
    ("lynn", "Lynn Township", "Lehigh", [
        ("https://www.lynntwp.org/bos-agendas/", None),
        ("https://www.lynntwp.org/calendar/meeting-minutes/", None, {"kind": "minutes"})]),
    ("lower-milford", "Lower Milford Township", "Lehigh", [
        ("https://www.lowermilford.org/bos-agenda-and-minutes", "Board of Supervisors"),
        ("https://www.lowermilford.org/planning-commission", PC)]),
    # Fountain Hill, Pen Argyl: each /document/... link serves the PDF itself (no page to follow)
    ("fountain-hill", "Fountain Hill Borough", "Lehigh", [
        ("https://www.fountainhill.org/government/council-minutes/", "Borough Council", {"doc": r"/document/council-(meeting-)?(minutes|agenda)"}),
        ("https://www.fountainhill.org/government/planning-zoning/", PC, {"doc": r"/document/planning-commi"}),
        ("https://www.fountainhill.org/government/planning-zoning/", ZHB, {"doc": r"/document/zoning-(hearing|board)"})]),
    ("bangor", "Bangor Borough", "Northampton", [
        ("https://bangorborough.org/government/borough-council-agenda/", "Borough Council"),
        ("https://bangorborough.org/government/council-minutes/", "Borough Council", {"kind": "minutes"}),
        ("https://bangorborough.org/planning-commission-agendas/", PC),
        ("https://bangorborough.org/zhb-agendas/", ZHB)]),
    ("hellertown", "Hellertown Borough", "Northampton", [
        ("https://hellertownborough.org/2026-planning-commission-agenda-and-minutes/", PC)]),
    ("north-catasauqua", "North Catasauqua Borough", "Northampton", [
        ("https://www.northcatasauqua.org/council-meeting-minutes", "Borough Council", {"kind": "minutes"})]),
    ("pen-argyl", "Pen Argyl Borough", "Northampton", [
        ("https://penargylborough.com/forms-documents/agendas-minutes/", "Borough Council", {"doc": r"/document/council-(agenda|minutes|meeting)"}),
        ("https://penargylborough.com/forms-documents/agendas-minutes/", PC, {"doc": r"/document/planning"}),
        ("https://penargylborough.com/forms-documents/agendas-minutes/", ZHB, {"doc": r"/document/zoning"})]),
    ("walnutport", "Walnutport Borough", "Northampton", [
        ("https://walnutportpa.org/meeting-minutes/", "Borough Council", {"match": r"/wp-content/uploads/20\d\d/"})]),
    ("west-easton", "West Easton Borough", "Northampton", [
        ("https://westeaston.gov/agenda-2/", "Borough Council"),
        ("https://westeaston.gov/meeting-minutes/", "Borough Council", {"kind": "minutes"})]),
    ("williams", "Williams Township", "Northampton", [
        ("https://www.williamstwp.org/board-of-supervisors/", "Board of Supervisors")]),
    ("upper-mount-bethel", "Upper Mount Bethel Township", "Northampton", [
        ("https://www.umbt.org/?page_id=15", "Board of Supervisors"),
        ("https://www.umbt.org/?page_id=16", "Board of Supervisors", {"kind": "minutes"})]),
    ("glendon", "Glendon Borough", "Northampton", [
        ("https://glendonboro.com/agenda/", "Borough Council"),
        ("https://glendonboro.com/minutes/", "Borough Council", {"kind": "minutes"})]),
    ("portland", "Portland Borough", "Northampton", [
        ("https://portlandboroughpa.com/borough-government/borough-council/monthly-meeting-agenda/", "Borough Council"),
        ("https://portlandboroughpa.com/borough-government/borough-council/council-minutes/", "Borough Council", {"kind": "minutes"})]),
    ("stockertown", "Stockertown Borough", "Northampton", [
        ("https://stockertown.org/council-minutes", "Borough Council", {"kind": "minutes"})]),
    ("nazareth", "Nazareth Borough", "Northampton", [
        ("https://www.nazarethboroughpa.com/council-minutes", "Borough Council", {"match": r"/minutes/", "kind": "minutes"})]),
    # ---- Berks corridor towns (Dec 2026) ----
    ("tilden-berks", "Tilden Township", "Berks", [
        ("https://tildentownship.com/category/agendas", "Board of Supervisors", {"match": r"/wp-content/uploads/"}),
        ("https://tildentownship.com/category/minutes/", "Board of Supervisors", {"match": r"/wp-content/uploads/", "kind": "minutes"}),
        ("https://tildentownship.com/category/planning-commission-minutes", "Planning Commission", {"match": r"/wp-content/uploads/", "kind": "minutes"})]),
    ("caernarvon-berks", "Caernarvon Township", "Berks", [
        ("http://www.caernarvon.org/government/board_of_supervisors/meeting_minutes.php", "Board of Supervisors", {"match": r"Board.of.Supervis"}),
        ("http://www.caernarvon.org/government/planning_commission/planning_commission_minutes.php", "Planning Commission", {"match": r"Planning.Commission.Meeting", "kind": "minutes"}),
        ("http://www.caernarvon.org/government/hearing_documents.php", "Hearings", {"match": r"Zoning|Hearing|Ordinance|Exhibit"})]),
    ("upper-bern-berks", "Upper Bern Township", "Berks", [
        ("https://upperberntownship.org/", "Board of Supervisors", {"match": r"BOS|Supervisor"}),
        ("https://upperberntownship.org/planning-commission/", "Planning Commission", {"match": r"pc-|planning"})]),
    ("west-reading-berks", "West Reading Borough", "Berks", [
        ("https://westreadingborough.com/borough-council/borough-council-meeting-agendas/", "Borough Council", {"match": r"/wp-content/uploads/"}),
        ("https://westreadingborough.com/borough-council/borough-council-meeting-minutes/", "Borough Council", {"match": r"/wp-content/uploads/", "kind": "minutes"}),
        ("https://westreadingborough.com/planning-commission/planning-commission-meeting-minutes/", "Planning Commission", {"match": r"/wp-content/uploads/", "kind": "minutes"}),
        ("https://westreadingborough.com/planning-commission/planning-commission-meeting-agendas/", "Planning Commission", {"match": r"/wp-content/uploads/"}),
        ("https://westreadingborough.com/zoning-hearing-board/zoning-appeal-hearing/", "Zoning Hearing Board", {"match": r"/wp-content/uploads/"})]),
    # Robeson: its files sit on a site-builder CDN whose robots.txt disallows collectors; not collected
    # Pittsburgh (Dec 2026): the meeting calendar is built with JavaScript and the Granicus portal's robots.txt bars
    # collectors, so meetings are found through the City's sitemap: one page per ZBA hearing / Planning Commission
    # meeting, plus one page per ZBA decision, each linking its PDF. Agendas list the permit (BDA-...) each case concerns.
    ("pittsburgh-allegheny", "City of Pittsburgh", "Allegheny", [
        ("https://www.pittsburghpa.gov/sitemap.xml", "Zoning Board of Adjustment",
         {"sitemap": True, "follow": r"/City-Planning-Meeting-Calendar/ZBA-Agendas/"}),
        # Dec 28, 2026: Planning Commission meeting pages sit under /PC-Agendas/ (the old pattern matched none of them).
        # Council public hearings filed there concern zoning text bills, not sites: left out.
        ("https://www.pittsburghpa.gov/sitemap.xml", "Planning Commission",
         {"sitemap": True, "follow": r"/City-Planning-Meeting-Calendar/(PC-Agendas|Planning-Commission)/(?!City-Council)"}),
        # Development Activities Meetings: the developer's presentation (site plan, renderings) shown to the neighborhood
        # before a Planning Commission / ZBA / HRC filing; one page per meeting, presentations and staff reports beneath it
        ("https://www.pittsburghpa.gov/sitemap.xml", "Development Activities Meeting",
         {"sitemap": True, "follow": r"/City-Planning-Meeting-Calendar/DAM-agendas/"})]),
    # Philadelphia (Dec 2026): City Planning Commission public-meetings page. Civic Design Review packets (the developer's
    # full design submission for large projects, "<address>_1st review <date>") stay up only for the current month, so
    # they must be caught each month; findings letters and PCPC agendas stay up longer. Zoning board cases and permits
    # come from City open data (tools/phl_zoning.py).
    ("philadelphia-city-philadelphia", "City of Philadelphia", "Philadelphia", [
        ("https://www.phila.gov/departments/philadelphia-city-planning-commission/public-meetings/", "Civic Design Review",
         {"match": r"review|CDR|Findings"}),
        ("https://www.phila.gov/departments/philadelphia-city-planning-commission/public-meetings/", "Planning Commission",
         {"match": r"PCPC-Agenda|Planning-Commission-Agenda"})]),
    ("ontelaunee-berks", "Ontelaunee Township", "Berks", [
        ("https://ontelauneetwp.net/blog/township-minutes/meeting-minutes-{y}/", "Board of Supervisors", {"match": r"/wp-content/uploads/", "kind": "minutes"})]),
    ("fleetwood-berks", "Fleetwood Borough", "Berks", [
        ("https://www.fleetwoodboro.com/officials-minutes/", "Borough Council", {"match": r"/wp-content/uploads/.*(agenda|minutes)"})]),
    ("richmond-berks", "Richmond Township", "Berks", [
        ("https://www.richmond-township.org/bos-minutes.html", "Board of Supervisors", {"match": r"/minutes/", "kind": "minutes"})]),
    ("oley-berks", "Oley Township", "Berks", [
        ("https://oleytownship.org/wrp/minutes/", "Board of Supervisors", {"match": r"/wp-content/uploads/", "kind": "minutes"})]),
    # ---- Montgomery / Bucks / York: largest towns not on CivicPlus ----
    ("horsham-montgomery", "Horsham Township", "Montgomery", [
        (f"https://www.horsham.org/list.aspx?categoryid={c}", "Township Meetings", {"doc": r"files\.municipalone\.com", "match": r"agenda|minutes"})
        for c in (11761, 11803, 11802)]),
    ("plymouth-montgomery", "Plymouth Township", "Montgomery", [
        ("https://www.plymouthtownship.org/videos/{y}-planning-agency-videos/", "Planning Agency", {"match": r"/download/.*(agenda|minutes|packet)"}),
        ("https://www.plymouthtownship.org/videos/{y}-zoning-hearing-board-videos/", "Zoning Hearing Board", {"match": r"/download/.*(agenda|minutes|packet)"}),
        ("https://www.plymouthtownship.org/videos/{y}-business-meeting-videos/", "Township Council", {"match": r"/download/.*(agenda|minutes|packet)"})]),
    ("bensalem-bucks", "Bensalem Township", "Bucks", [
        ("https://bensalempa.gov/meeting-agendas-and-minutes/council/", "Township Council", {"match": r"agenda|minutes"}),
        ("https://bensalempa.gov/zoning-hearing-board-agenda-archives/", "Zoning Hearing Board", {"match": r"agenda|minutes"})]),
    ("york-city-york", "City of York", "York", [
        ("https://www.yorkcity.org/government/city-council/agendas/", "City Council", {"match": r"agenda"}),
        ("https://www.yorkcity.org/government/authorities-boards-and-commissions/planning-commission-board/", "Planning Commission", {"match": r"agenda|minutes"}),
        # monthly agendas titled "December 2026 AGENDA_" (dated the 1st; the agenda text has the hearing date); skip Spanish copies
        ("https://www.yorkcity.org/government/authorities-boards-and-commissions/zoning-hearing-board/", "Zoning Hearing Board", {"match": r"^(?!.*spanish)(?=.*agenda)"})]),
    ("west-manchester-york", "West Manchester Township", "York", [
        ("https://westmanchestertownship.com/boards-committees/board-of-supervisors/", "Board of Supervisors", {"match": r"agenda|minutes"}),
        ("https://westmanchestertownship.com/boards-committees/planning-commission/", "Planning Commission", {"match": r"agenda|minutes"}),
        ("https://westmanchestertownship.com/boards-committees/zoning-hearing-board/", "Zoning Hearing Board", {"match": r"agenda|minutes"})]),
    # Dover Township (York): its project plans carry no readable dates yet; not collected
    ("windsor-york", "Windsor Township", "York", [
        ("https://windsortwp.com/board-of-supervisors-meeting-minutes-agenda/", "Board of Supervisors", {"match": r"agenda|minutes"}),
        ("https://windsortwp.com/planning-commission-meeting-minutes-agenda/", "Planning Commission", {"match": r"agenda|minutes|planning-commission"})]),
    ("penn-york", "Penn Township", "York", [
        ("https://penntwp.com/directory/meeting-agendas/", "Board of Commissioners", {"match": r"agenda"}),
        ("https://penntwp.com/board-of-commissioners-meeting-minutes/", "Board of Commissioners", {"match": r"minutes"}),
        ("https://penntwp.com/commissions/planning-commission/", "Planning Commission", {"match": r"planning"})]),
    ("newberry-york", "Newberry Township", "York", [
        ("https://newberrytwp.com/board-of-supervisors-info", "Board of Supervisors", {"doc": r"img1\.wsimg\.com", "match": r"agenda|minutes"})]),
    ("conewago-york", "Conewago Township", "York", [
        ("https://www.conewagotwp.com/bos-agendas-minutes-archive/", "Board of Supervisors", {"match": r"agenda|minutes"}),
        ("https://www.conewagotwp.com/planning-commission-agendas-minutes-archive/", "Planning Commission", {"match": r"agenda|minutes"})]),
    ("east-manchester-york", "East Manchester Township", "York", [
        ("https://emanchestertwp.com/boards-and-committees/meetings-archive/", "Township Meetings", {"match": r"agenda|minutes"})]),
    # Chester County Planning: monthly activity reports (every subdivision/land development plan reviewed; ordinance reviews)
    ("chester-county", "Chester County Planning", "Chester", [
        ("https://www.chescoplanning.org/PlanReview/Reports.cfm", "County Planning Review",
         {"match": r"/reports/20\d\d/\d\d-(SLDR|SDLD|Ordinances)", "ym": r"(?i)/reports/(20\d\d)/(0[1-9]|1[0-2])-", "kind": "review"})]),
    # Delaware County Planning Commission: monthly agendas of Act 247 reviews (page moved Dec 2026 from /planning/dev/agendas)
    ("delaware-county", "Delaware County Planning", "Delaware", [
        ("https://delcopa.gov/planning-department/planning-commission-agendas", "County Planning Commission",
         {"match": r"Agenda20\d{4}", "ym": r"(?i)agenda(20\d\d)(0[1-9]|1[0-2])", "kind": "agenda"})]),
    # County planning commissions (Dec 2026): each monthly agenda/minutes lists every subdivision and land development
    # plan the county reviews, including towns with no website. Projects are filed under their own town (link_projects).
    ("carbon-county", "Carbon County Planning", "Carbon", [
        ("https://www.carboncountypa.gov/government/boards_authorities___commissions_/planning_commission.php", "County Planning Commission", {"match": r"agenda|minutes"})]),
    ("tioga-county", "Tioga County Planning", "Tioga", [
        ("http://www.tiogacountypa.us/departments/planning-commission/planning-commission-agenda", "County Planning Commission", {"match": r"agenda"})]),
    ("wyoming-county", "Wyoming County Planning", "Wyoming", [
        ("https://wyomingcountypa.gov/documents/community-planning-minutes/", "County Planning Commission", {"match": r"minutes", "kind": "minutes"})]),
    ("venango-county", "Venango County Planning", "Venango", [
        ("https://www.venangocountypa.gov/government/agendas/planning_commission_.php", "County Planning Commission", {"match": r"planning"})]),
    ("erie-county", "Erie County Planning", "Erie", [
        ("https://eriecountypa.gov/open-government/boards-and-authorities/planning-commission/", "County Planning Commission", {"match": r"agenda|minutes"})]),
    ("crawford-county", "Crawford County Planning", "Crawford", [
        ("https://crawfordcountypa.net/government/planning/planning-commission/", "County Planning Commission", {"match": r"agenda|minutes"})]),
    ("montour-county", "Montour County Planning", "Montour", [
        ("https://www.montourcounty.gov/departments/planning-commission/meeting-agendas", "County Planning Commission", {"match": r"agenda"})]),
    ("monroe-county", "Monroe County Planning", "Monroe", [
        ("http://www.monroecountypa.gov/departments/planning/resources/agendas-and-minutes", "County Planning Commission", {"match": r"planning"})]),
    ("susquehanna-county", "Susquehanna County Planning", "Susquehanna", [
        ("http://www.susqco.com/departments/planning-and-development/meetings-and-agendas", "County Planning Commission", {"match": r"agenda"})]),
    ("northumberland-county", "Northumberland County Planning", "Northumberland", [
        ("https://northumberlandcountypa.gov/public-meetings-and-agends/", "County Planning Commission", {"match": r"_planning_|planning.commission"})]),
    ("elk-county", "Elk County Planning", "Elk", [
        ("https://countyofelkpa.gov/elk-county-offices/elk-county-planning-department/planning-dept-meeting-minutes-agendas/", "County Planning Commission", {"match": r"planning"})]),
    ("forest-county", "Forest County Planning", "Forest", [
        ("https://www.co.forest.pa.us/departments/2023_meeting_information.php", "County Planning Commission", {"match": r"agenda|minutes"})]),
    ("fulton-county", "Fulton County Planning", "Fulton", [
        ("https://www.co.fulton.pa.us/planning-commission.php", "County Planning Commission", {"match": r"agenda|minutes"})]),
    ("beaver-county", "Beaver County Planning", "Beaver", [
        ("http://www.beavercountypa.gov/departments/planning-commission/planning-commission", "County Planning Commission", {"match": r"agenda"})]),
    # Adams County Planning Commission: monthly agendas, minutes and meeting packets (packets carry plan sheets)
    ("adams-county", "Adams County Planning", "Adams", [
        ("https://www.adamscountypa.gov/departments/officeofplanninganddevelopment/panningcommission", "County Planning Commission",
         {"line_date": True})]),   # links say only "Packet": the date starts the line, the year is the heading above
    # Lock Haven links files without a .pdf ending (checked Dec 16, 2026)
    ("lock-haven-clinton", "City of Lock Haven", "Clinton", [
        ("https://www.lockhavenpa.gov/government/city-council/agenda-minutes", "Borough Council", {"doc": r"/public/download/files/\d+$"})]),
    ("north-coventry-chester", "North Coventry Township", "Chester", [
        # moved to a Revize site Dec 30, 2026 (old /meeting-minutes/ pages now 404)
        ("https://northcoventrytownship.com/government/board_of_supervisors/agendas_minutes.php", "Board of Supervisors", {}),
        ("https://northcoventrytownship.com/government/boards_commissions/planning_commission/agendas_minutes.php", PC,
         {"kind": "minutes", "ym": r"PC(?:%20| |-)(20\d\d)-(0[1-9]|1[0-2])"}),
        ("https://northcoventrytownship.com/government/boards_commissions/zoning_hearing_board/agendas_minutes.php", ZHB, {})]),
    # State College left CivicClerk mid-2026; its board pages now link files on CivicPlus's content server (no .pdf ending)
    ("state-college-centre", "State College Borough", "Centre", [
        ("https://www.statecollegepa.us/531/Planning-Commission-Agendas-Minutes", PC, {"doc": r"content\.civicplus\.com/api/assets/pa-statecollege/[0-9a-f-]{36}"}),
        ("https://www.statecollegepa.us/519/Zoning-Hearing-Board-Agendas-Minutes", ZHB, {"doc": r"content\.civicplus\.com/api/assets/pa-statecollege/[0-9a-f-]{36}"}),
        ("https://www.statecollegepa.us/606/Borough-Council-Agendas-Minutes", "Borough Council", {"doc": r"content\.civicplus\.com/api/assets/pa-statecollege/[0-9a-f-]{36}"})]),
    # Cumberland County Planning posts each plan review report (one PDF per project)
    ("cumberland-county-reviews", "Cumberland County Planning", "Cumberland", [
        ("https://www.cumberlandcountypa.gov/4891/SubdivisionLand-Development-Comments-Pla", "County Planning Review",
         {"doc": r"DocumentCenter/View/\d+", "match": r"Review[- ]Report", "kind": "review"})]),
    ("cumru-berks", "Cumru Township", "Berks", [
        # site moved to cumrutownship.org (Revize) in Dec 2026; the PC page also posts sketch plans and review letters
        ("https://www.cumrutownship.org/government/board_of_commissioners/agendas_minutes.php", "Board of Commissioners"),
        ("https://www.cumrutownship.org/government/boards_commissions/planning_commission.php", PC),
        ("https://www.cumrutownship.org/government/boards_commissions/planning_commission.php#plans", PC,
         {"undated": True, "keep": True, "match": r"sketch|drawing|review letter|site plan|land development plan"})]),
    ("spring-berks", "Spring Township", "Berks", [
        ("https://www.springtwpberks.org/planning-commission", PC),
        ("https://www.springtwpberks.org/zoning-hearing-board", ZHB),
        ("https://www.springtwpberks.org/board-of-supervisors", "Board of Supervisors")]),
    # batch 2
    ("bern-berks", "Bern Township", "Berks", [
        ("http://www.berntownship.org/newsite/township-of-bern/planning-commission/", PC),
        ("http://www.berntownship.org/newsite/township-of-bern/zoning-hearing-board/", ZHB),
        ("http://www.berntownship.org/newsite/board-of-supervisors/", "Board of Supervisors")]),
    ("birdsboro-berks", "Birdsboro Borough", "Berks", [
        ("https://birdsboropa.org/council/", "Borough Council"),
        ("https://birdsboropa.org/planning-commission/", PC)]),
    ("colebrookdale-berks", "Colebrookdale Township", "Berks", [
        ("https://colebrookdale.org/meeting-minutes", None, {"doc": r"download\.aspx\?downloadid=|\.pdf(\?|$)"})]),
    ("kutztown-berks", "Kutztown Borough", "Berks", [
        ("https://www.kutztownboro.org/elected-officials/meetings/", "Borough Council"),
        ("https://www.kutztownboro.org/commissions/pc/", PC),
        ("https://www.kutztownboro.org/elected-officials/committees/", "Community Development & Public Safety Committee",
         {"match": r"cdps"})]),
    ("lower-heidelberg-berks", "Lower Heidelberg Township", "Berks", [
        ("https://lowerheidelbergtownship.org/meeting-minutes/", None)]),
    ("shillington-berks", "Shillington Borough", "Berks", [
        ("https://shillingtonboro.com/minutes-reports/", None)]),
    # batch 3
    ("topton-berks", "Topton Borough", "Berks", [
        ("https://toptonborough.com/index.php/council-minutes/", "Borough Council", {"kind": "minutes"})]),
    ("mohnton-berks", "Mohnton Borough", "Berks", [
        ("https://mohntonboro.org/agenda-minutes/", None, {"default": "Borough Council"})]),
    ("mount-penn-berks", "Mount Penn Borough", "Berks", [
        ("https://mtpennborough.com/meeting-agendas", None, {"default": "Borough Council"}),
        ("https://mtpennborough.com/meeting-minutes", None, {"default": "Borough Council", "kind": "minutes"})]),
    ("centre-berks", "Centre Township", "Berks", [
        ("https://centretownship.com/meetings/", None, {"default": "Board of Supervisors", "kind": "minutes"})]),
    ("hereford-berks", "Hereford Township", "Berks", [
        ("https://www.herefordtownship.org/minutes-and-agendas", None, {"default": "Board of Supervisors"})]),
    ("albany-berks", "Albany Township", "Berks", [
        ("https://www.albanytwpberks.org/meeting-minutes", None, {"default": "Board of Supervisors", "kind": "minutes"})]),
    ("tulpehocken-berks", "Tulpehocken Township", "Berks", [
        ("https://tulpytwp.org/minutes/", None, {"default": "Board of Supervisors"})]),
    ("jefferson-berks", "Jefferson Township", "Berks", [
        ("https://jeffersontwpbc.com/meet-dates/", None, {"default": "Board of Supervisors"})]),
    ("north-heidelberg-berks", "North Heidelberg Township", "Berks", [
        # the agenda page comes and goes (404 again Jan 1, 2027); each agenda is also posted on the home page as its own
        # post ("Reorganization Agenda"), whose file carries the meeting date
        ("https://northheidelbergtwp.org/", None, {"default": "Board of Supervisors",
                                                   "follow": r"northheidelbergtwp\.org/[a-z0-9-]*agenda[a-z0-9-]*/?$", "undated_pages": 5}),
        ("https://northheidelbergtwp.org/board-of-supervisors-meetings/", None, {"default": "Board of Supervisors"}),   # old agenda page 404s (Dec 2026)
        ("https://northheidelbergtwp.org/planning-commission/", PC),
        ("https://northheidelbergtwp.org/zoning-hearing-board/", ZHB)]),
    # Plans-under-review pages that post full plan sets (Dec 2026). Their files carry no dates: first-seen date.
    ("peters-washington", "Peters Township", "Washington", [
        ("https://peterstownship.com/525/Plans-Under-Review", PC,
         {"undated": True, "doc": r"/DocumentCenter/View/\d+", "match": r"^(?!.*Municipal.Planning.Code).*(plan|narrative|dwg|drawing|subdivision|site|set)"})]),
    ("new-hanover-montgomery", "New Hanover Township", "Montgomery", [
        ("https://newhanoverpa.gov/departments/planning/active_plans.php", PC,
         {"undated": True, "match": r"plan|review|waiver|question|remand|resolution|authorization to post"}),
        # Approved Plans page posts each approved plan set (checked Dec 17, 2026)
        ("https://newhanoverpa.gov/departments/planning/approved_plans.php", PC,
         {"undated": True, "match": r"approved plan"})]),
    # Warrington Township, Bucks (Dec 2026): the Proposed Subdivision page is one table, a row per project with its
    # location, applicant and description; most plan sets are OneDrive folders (kept as the page's own description)
    ("warrington-bucks", "Warrington Township", "Bucks", [
        ("https://warringtontownship.org/departments/planning_development_zoning/proposed_subdivision.php", PC,
         {"undated": True, "keep": True, "row": True, "row_chars": 600, "doc": r"\.pdf$|1drv\.ms/|onedrive\.live\.com/",
          "link_only": r"1drv\.ms/|onedrive\.live\.com/", "match": r"^(?!.*(npdes|new resident|faq|waste management))"})]),
    ("bethel-delaware", "Bethel Township", "Delaware", [
        ("https://www.betheltwp.com/currentpcprojects", PC, {"undated": True})]),
    # Middletown Township, Bucks (Dec 2026): Kentico site; agenda links are file pages that serve the PDF (no .pdf in the URL).
    # The Land Developments page posts full plan sets for current projects (undated: first-seen date).
    ("middletown-bucks", "Middletown Township", "Bucks", [
        ("https://www.middletownbucks.org/Government/Board-of-Supervisors/Agendas-Minutes", "Board of Supervisors",
         {"doc": r"getattachment/Community/News-Events/Calendar/20\d\d/.*\.pdf"}),
        ("https://www.middletownbucks.org/Departments/Building-Zoning/Planning-Commission.aspx", PC,
         {"doc": r"/Planning-Commission/Agendas/[^/?#]+$"}),
        ("https://www.middletownbucks.org/Government/Boards-Commissions/Zoning-Hearing-Board", ZHB,
         {"doc": r"/Zoning-Hearing-Board-Meeting-Agendas/[^/?#]+$"}),
        ("https://www.middletownbucks.org/Community/Township-Info/Land-Developments", PC,
         {"undated": True, "doc": r"getattachment/.*\.pdf", "match": r"view the plans"})]),
    # Cranberry Township, Butler (Dec 2026): agendas on a Provox portal; each meeting page links its agenda PDF (/file/getfile/N)
    ("cranberry-butler", "Cranberry Township", "Butler", [
        ("https://agenda.cranberrytownship.org/agenda/cranberry/cranberry/meeting/list", "Board of Supervisors",
         {"follow": r"/meeting/details/\d+$", "follow_text": r"Board of Supervisors", "doc": r"/file/getfile/\d+$"}),
        ("https://agenda.cranberrytownship.org/agenda/cranberry/cranberry/meeting/list", PC,
         {"follow": r"/meeting/details/\d+$", "follow_text": r"Planning", "doc": r"/file/getfile/\d+$"}),
        ("https://agenda.cranberrytownship.org/agenda/cranberry/cranberry/meeting/list", ZHB,
         {"follow": r"/meeting/details/\d+$", "follow_text": r"Zoning Hearing", "doc": r"/file/getfile/\d+$"})]),
    # CivicPlus sites that post in the older Archive Center instead of the Agenda Center (Dec 21, 2026)
    ("manheim-lancaster", "Manheim Township", "Lancaster", [
        ("https://www.manheimtownship.org/Archive.aspx", None, {"archive": True})]),
    ("swarthmore-delaware", "Swarthmore Borough", "Delaware", [
        ("https://www.swarthmorepa.org/archive.aspx", None, {"archive": True})]),
    ("upper-uwchlan-chester", "Upper Uwchlan Township", "Chester", [   # Dec 26, 2026: Supervisors + Planning Commission
        ("https://www.upperuwchlan-pa.gov/Archive.aspx", None, {"archive": True})]),
    # Agenda Center is empty, but the Land Development page posts each current project's plans (undated: first-seen date)
    ("west-brandywine-chester", "West Brandywine Township", "Chester", [
        ("https://www.wbrandywine.org/254/Land-Development-Updates", PC,
         {"undated": True, "keep": True, "doc": r"/DocumentCenter/View/\d+", "match": r"^(?!.*(flyer|(opponents|supervisors) exhibits))"})]),
    # Lehigh Valley (Nov 2026)
    ("upper-saucon", "Upper Saucon Township", "Lehigh", [
        ("https://uppersaucon.org/events/category/township-calendar/board-of-supervisors/list/?eventDisplay=past", "Board of Supervisors"),
        ("https://uppersaucon.org/events/category/township-calendar/planning-commission/list/?eventDisplay=past", PC),
        ("https://uppersaucon.org/events/category/township-calendar/zoning-hearing-board/list/?eventDisplay=past", ZHB)]),
    ("whitehall", "Whitehall Township", "Lehigh", [
        ("https://www.whitehalltownship.org/boc-minutes", "Board of Commissioners", {"kind": "minutes"})]),
    ("bethlehem-city", "City of Bethlehem", "Northampton", [
        ("https://www.bethlehem-pa.gov/calendar-planning-zoning/?y={y}&m={m}", PC,
         {"follow": r"/meetings/20\d\d/planning-commission/"}),
        ("https://www.bethlehem-pa.gov/calendar-planning-zoning/?y={y}&m={m}", ZHB,
         {"follow": r"/meetings/20\d\d/zoning-hearing-board/"})]),
]

# Pages where a town posts the plans of its current projects, for towns whose meetings another collector reads.
# They save to their own folder (<town>-plans, so two jobs never write one folder); tools/load_supabase.py files them
# under the town itself. Found Dec 21, 2026 by scanning 667 town sites for plan pages.
_CPDOC = r"/DocumentCenter/View/\d+"
_NOT_REPORT = r"^(?!.*(traffic|erosion|environmental|fiscal|stormwater|investigation|act.2|settlement|appeal decision|withdrawal|geotech|zoning map|calendar|leaf))"
SITES += [
    ("uwchlan-chester-plans", "Uwchlan Township", "Chester", [
        ("https://www.uwchlan.com/311/Proposed-Subdivision-and-Land-Developmen", PC, {"undated": True, "keep": True, "row": True, "doc": _CPDOC, "match": _NOT_REPORT + r".*plan"})]),
    ("buckingham-bucks-plans", "Buckingham Township", "Bucks", [
        ("https://www.buckinghampa.org/210/Proposed-Development", PC, {"undated": True, "keep": True, "row": True, "doc": _CPDOC})]),
    ("red-hill-montgomery-plans", "Red Hill Borough", "Montgomery", [
        ("https://www.redhillborough.org/1233/Borough-and-Land-Development-Projects", PC, {"undated": True, "keep": True, "row": True, "doc": _CPDOC, "match": r"main|site plan|project plan"})]),
    ("patton-centre-plans", "Patton Township", "Centre", [
        ("https://twp.patton.pa.us/172/Land-Development-Plans", PC, {"undated": True, "keep": True, "doc": _CPDOC, "match": _NOT_REPORT})]),
    ("downingtown-chester-plans", "Downingtown Borough", "Chester", [
        ("https://www.downingtown.org/313/Proposed-Land-Developments-Subdivisions", PC, {"undated": True, "keep": True, "row": True, "doc": _CPDOC})]),
    ("limerick-montgomery-plans", "Limerick Township", "Montgomery", [
        ("https://www.limerickpa.org/437/Conditional-Use-Hearings", "Board of Supervisors", {"undated": True, "keep": True, "doc": _CPDOC, "match": r"\bCU\b"}),
        # each project's site plan, by application number (Dec 23, 2026); approved ones from 2024 on (24 months of history)
        ("https://www.limerickpa.org/337/Land-Development-Projects-Under-Review", PC, {"undated": True, "keep": True, "doc": _CPDOC, "match": _NOT_REPORT}),
        ("https://www.limerickpa.org/365/Land-Development-Projects-Approved", PC, {"undated": True, "keep": True, "doc": _CPDOC, "match": r"#2[4-9]-"})]),
    ("west-bradford-chester-plans", "West Bradford Township", "Chester", [
        ("https://www.westbradford.org/314/Subdivision-Land-Development-Plans---Und", PC, {"undated": True, "keep": True, "doc": _CPDOC, "match": _NOT_REPORT})]),
    # Each current project has its own page under Land Development Projects, with its plan sets (Dec 22, 2026)
    ("upper-providence-montgomery-plans", "Upper Providence Township", "Montgomery", [
        ("https://www.upperprovmcpa.gov/474/Planning-and-Land-Development-Projects", PC,
         {"undated": True, "keep": True, "doc": _CPDOC, "match": _NOT_REPORT, "undated_pages": 80,
          "follow": r"upperprovmcpa\.gov/(?!(?:474|480|493|503|513|516|517|529)/)(4[7-9]\d|[5-9]\d\d)/",
          "follow_text": r"^\s*(?!(about|permits|forms|fee|planning|zoning|departments|government|contact|home|news|calendar)\b)\S"})]),
    # Found Dec 23, 2026 by scanning CivicPlus site maps for current-project pages that post each project's plans
    # Whitpain's Archive Center: the Township Engineer's monthly report of pending applications (Dec 31, 2026)
    ("whitpain-montgomery-engineer", "Whitpain Township", "Montgomery", [
        ("https://www.whitpaintownship.org/Archive.aspx", None, {"archive": True, "archive_only": r"engineer"})]),
    ("whitpain-montgomery-plans", "Whitpain Township", "Montgomery", [
        ("https://www.whitpaintownship.org/162/PendingActive-Subdivision-and-Land-Devel", PC, {"undated": True, "keep": True, "doc": _CPDOC, "match": r"\b(LD|S)-\d+-(19|2\d)\b"})]),
    ("bristol-bucks-plans", "Bristol Township", "Bucks", [
        ("https://www.bristoltwppa.gov/420/Current-Land-Developments", PC, {"undated": True, "keep": True, "doc": _CPDOC, "match": _NOT_REPORT})]),
    ("whitemarsh-montgomery-plans", "Whitemarsh Township", "Montgomery", [
        ("https://www.whitemarshtwp.org/634/2025-Subdivision-Land-Development-List", PC, {"undated": True, "keep": True, "doc": _CPDOC, "match": _NOT_REPORT})]),
    ("upper-gwynedd-montgomery-plans", "Upper Gwynedd Township", "Montgomery", [
        ("https://www.uppergwynedd.org/1217/Subdivision-Land-Development", PC, {"undated": True, "keep": True, "doc": _CPDOC, "match": _NOT_REPORT})]),
    ("abington-montgomery-plans", "Abington Township", "Montgomery", [
        ("https://www.abingtonpa.gov/landuse", PC, {"undated": True, "keep": True, "doc": _CPDOC, "match": _NOT_REPORT + r"(?!.*guidance).*(application|plan)"})]),
    ("jenkintown-montgomery", "Jenkintown Borough", "Montgomery", [
        ("https://jenkintownboro.com/zoning-and-land-development-applications/", PC, {"undated": True, "keep": True, "match": r"^(?!.*(dropbox|photo|traffic|report|letter|review|stormwater|will-serve|calculation)).*(plan|sketch|drawing|application|hearing-request)"})]),
    # Schuylkill Township (Chester): Current Projects page with each project's concept design / presentation (Dec 26, 2026)
    ("schuylkill-chester-plans", "Schuylkill Township", "Chester", [
        ("https://schuylkilltwp.org/199/Current-Projects", PC,
         {"undated": True, "keep": True, "doc": _CPDOC, "match": r"^(?!.*(transportation|bridge|resolution|sedgley|final report)).*(design|presentation|plan)"})]),
    # Monroe Township (Cumberland): pending subdivision plans, each followed by its review letters (Dec 25, 2026)
    ("monroe-cumberland-plans", "Monroe Township", "Cumberland", [
        ("https://monroetwp.net/departments/planning_commission/pending_subdivision.php", PC,
         {"undated": True, "keep": True, "match": r"for.website\.pdf"})]),
    # Upper Allen (Cumberland): one panel per current project, each listing its site plan versions (Dec 25, 2026)
    ("upper-allen-cumberland-plans", "Upper Allen Township", "Cumberland", [
        ("https://www.uatwp.org/departments/community_development/development_projects.php", PC,
         {"undated": True, "keep": True, "heading": r"#collapse",
          "match": r"^(?!.*(traffic|parking.study|ordinance|notice|petition)).*(site.?plan|master.?plan|phasing.?plan|truck.?turning|fa.ade|height.drawing|sketch|subdivision.?plan)"})]),
    # Kennett Township (Chester): one page per current project under Subdivision & Land Developments, each with its
    # plan submittals (Dec 29, 2026)
    ("kennett-chester-plans", "Kennett Township", "Chester", [
        ("https://www.kennett.pa.us/233/Subdivision-Land-Developments", PC,
         {"undated": True, "keep": True, "doc": _CPDOC, "match": _NOT_REPORT + r"(?!.*(report|letter|narrative|study|minutes|email|decision))", "undated_pages": 40,
          "follow": r"kennett\.pa\.us/(?!(?:422|428)/)(3[89]\d|4\d\d)/",
          "follow_text": r"^\s*(?!(about|permits|forms|fee|planning|zoning|departments|government|contact|home|news|calendar|recycling|proposed police|subdivision &)\b)\S"})]),
    # Hampden Township (Cumberland): Current Plans page links each project's site plan (Revize; posted dates in the
    # file address). Meetings come from CivicClerk. Found Dec 31, 2026 by scanning town home pages for project pages.
    ("hampden-cumberland-plans", "Hampden Township", "Cumberland", [
        ("https://www.hampdentownship.us/government/planning_commission/current_plans_and_proposed_text_amendments.php", PC,
         {"undated": True, "keep": True, "row": True, "row_chars": 200,
          "match": r"^(?!.*(cover l|amendment|ordinance|application\.pdf|request|chapter 22|exhibit 10|comprehensive)).*(site|plan|layout|grading|proposed development|rendering|sketch|subdivision|existing conditions|presentation)"})]),
    # Lower Allen and Silver Spring (Cumberland): plan pages listing each project's plan set (Revize). Found Dec 31, 2026.
    ("lower-allen-cumberland-plans", "Lower Allen Township", "Cumberland", [
        ("https://www.latwp.org/departments/community_development/subdivision_land_development_plans.php", PC,
         {"undated": True, "keep": True, "row": True, "row_chars": 200, "match": r"SLD \d{4}-\d+"})]),
    ("silver-spring-cumberland-plans", "Silver Spring Township", "Cumberland", [
        ("https://www.sstwp.org/departments/community_development/current_plans.php", PC,
         {"undated": True, "keep": True, "match": r"^(?!.*(agreement|decision|map of)).*(plan|sd\b|ld\b|submission|rev |proposed|development|subdivision)"})]),
    # Mount Joy Township (Lancaster): each big project gets a post under Development with its plan sheets and renderings;
    # meeting agendas sit on each event page (minutes are on eCode360). Added Dec 31, 2026.
    ("mount-joy-lancaster", "Mount Joy Township", "Lancaster", [
        ("https://www.mtjoytwp.org/events/", None, {"follow": r"mtjoytwp\.org/events/(?!list|category|month|today|page|holiday)[a-z0-9-]+/?$", "undated_pages": 30}),
        ("https://www.mtjoytwp.org/category/development/", PC,
         {"undated": True, "keep": True, "heading": r"mtjoytwp\.org/(?!events|category|our-township|wp-)[a-z0-9-]+/?$",
          "match": r"^(?!.*(minutes|review|letter|study|deed|petition|amendment|approval|traffic|report|memorandum|delineation|certification|owners|trip|volume|roadway|sound|electrical|application|scheduling|notice|limit.trucks|zoning.data)).*(plan|rendering|drawing)"})]),
    # Middle Smithfield (Monroe): Plans & Projects lists current land development / subdivision plan sets (Dec 29, 2026);
    # files from 2025 on only (older plan sets on the page are long-settled projects)
    ("middle-smithfield-monroe-plans", "Middle Smithfield Township", "Monroe", [
        ("https://www.middlesmithfieldtownship.com/326/Plans-Projects", PC,
         {"undated": True, "keep": True, "row": True, "doc": r"/DocumentCenter/View/(2[0-9]{3}|[3-9]\d{3})\b",
          "match": r"^(?!.*(minutes|review letter|zoning change|right to know)).*(plan|map)"})]),
]

# Towns set up automatically by tools/auto_pages.py (reviewed, then copied here); hand-made entries above win.
_AUTO = os.path.join(os.path.dirname(__file__), "auto_sites.json")
if os.path.exists(_AUTO):
    _have = {x[0] for x in SITES}
    SITES += [(t["key"], t["name"], t["county"], [tuple(p) for p in t["pages"]])
              for t in json.load(open(_AUTO)) if t["key"] not in _have]
# Not yet: Palmer (agendas on Granicus, needs its own connector), Salisbury (no agendas/minutes found on its site).
# Not yet: Maidencreek (files on Dropbox, no year in links), West Reading (nothing posted since late 2025),
# Sinking Spring, Shoemakersville, Bernville, Bethel and Penn (no recent agendas/minutes online).
# Not collected: Robeson and Brecknock townships post their files on a host whose robots.txt disallows automated access
# (irp.cdn-website.com). Needs the township's permission or another source.
# Checked Dec 14, 2026 (0 found every run, nothing to fix on our side): arnold-westmoreland posts each agenda as a Google
# Drive file and Drive's robots.txt disallows downloads; tobyhanna-monroe has not posted any 2026 files yet (2025 ones
# are collected); north-heidelberg-berks, benner-centre pages carry no current agendas or minutes.
# Checked Dec 16, 2026: delaware-pike (own site), pocono-monroe (irp.cdn-website.com), east-goshen-chester (w3cloudcrm.com),
# punxsutawney-jefferson (website-files.com), new-hanover-montgomery (revize) list files on hosts whose robots.txt disallows
# them; those files are skipped (not flagged as errors) and whatever else the town posts is still collected.
# dickson-city-lackawanna posts its files on Google Drive (robots.txt disallows).

DOC = re.compile(r"\.(pdf|docx)(\?|$)", re.I)
# boards that aren't about development: never collected, whatever page they sit on
OFF_BOARD = re.compile(r"\beac\b|environmental|park|recreation|library|pension|police|fire|civil service|audit|emergency|"
                       r"shade tree|tree commission|veteran|youth|senior|arts?\b|human relations|blight|code.{0,12}appeal|"
                       r"building.{0,12}appeal|ag(ricultural)? security|redevelopment authority|water authority|board of health", re.I)
# non-meeting files that sit on the same pages
NOT_MEETING = re.compile(r"application|checklist|fee|schedule|calendar|manual|specification|ordinance section|map\b|"
                         r"newsletter|budget|form\b|instructions|guide|policy", re.I)
BOARD_FROM_TEXT = [(ZHB, re.compile(r"zoning hearing|\bzhb\b|zoning board", re.I)),
                   (PC, re.compile(r"planning commission|\bpc\b|planning", re.I)),
                   ("Governing Body", re.compile(r"supervisors|\bbos\b|commissioners|\bboc\b|council|re-?organi[sz]ation", re.I))]
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}


def _d(y, m, d):
    y = int(y); y = y + 2000 if y < 100 else y
    try:
        out = date(y, int(m), int(d))
    except ValueError:
        return None
    # meetings are posted at most a few months ahead; anything later is a typo or a code in the file name
    # (Silver Spring's "AgendaAmendedZHB 7.10.32.pdf" was 2023), so keep looking for another date
    if out > date.today() + timedelta(days=180) or out.year < 2000:
        return None
    return out


def parse_date(*texts):
    """First meeting date found: 'November 17, 2026', 'November_17_2026', '11/17/26', '11-23-26', '1.5.26',
    '02.19.2026', '2026-01-05', '01052026' (MMDDYYYY), '05jan26'."""
    for t in texts:
        if not t:
            continue
        t = unquote(t)
        s = re.sub(r"[_+]", " ", t)
        m = re.search(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s*-?\s*(\d{1,2})(?:st|nd|rd|th)?\s*,?\s*-?\s*(20\d\d)", s, re.I)
        if m and (d := _d(m.group(3), MONTHS[m.group(1)[:3].lower()], m.group(2))):
            return d
        m = re.search(r"(?<!\d)(20\d\d)-(\d{1,2})-(\d{1,2})(?!\d)", t)
        if m and (d := _d(m.group(1), m.group(2), m.group(3))):
            return d
        m = re.search(r"(?<!\d)(20\d\d)\.(\d{1,2})\.(\d{1,2})(?!\d)", t)   # 2025.1.6-Regular-Meeting-Agenda
        if m and (d := _d(m.group(1), m.group(2), m.group(3))):
            return d
        m = re.search(r"(?<![\d.])(\d{1,2})[/.\-](\d{1,2})[/.\-](20\d\d|\d\d)(?![\d])", t)
        if m and (d := _d(m.group(3), m.group(1), m.group(2))):
            return d
        m = re.search(r"(?<!\d)(0[1-9]|1[0-2])([0-3]\d)(20\d\d)(?!\d)", t)
        if m and (d := _d(m.group(3), m.group(1), m.group(2))):
            return d
        m = re.search(r"(?<!\d)(20\d\d)_(0[1-9]|1[0-2])_([0-3]\d)(?!\d)", t)   # 2025_09_16_council_minutes
        if m and (d := _d(m.group(1), m.group(2), m.group(3))):
            return d
        m = re.search(r"(?<!\d)(20\d\d)[_\s]?(0[1-9]|1[0-2])([0-3]\d)(?!\d)", t)   # 2026_1111_Planning-Agency
        if m and (d := _d(m.group(1), m.group(2), m.group(3))):
            return d
        m = re.search(r"(?<![\d.])(0[1-9]|1[0-2])([0-3]\d)(2[4-9])(?![\d])", t)   # Planning-Commission-111926
        if m and (d := _d("20" + m.group(3), m.group(1), m.group(2))):
            return d
        m = re.search(r"(?<!\d)(\d{1,2})(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*(\d{2}|20\d\d)(?!\d)", t, re.I)
        if m and (d := _d(m.group(3), MONTHS[m.group(2).lower()], m.group(1))):
            return d
        # '15 July 2026 Planning Commission Agenda', '07-December-2026', '8-December-26'
        m = re.search(r"(?<![\d/.\-])(\d{1,2})[\s\-]+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?[\s\-]+(20\d\d|2[4-9])(?!\d)", s, re.I)
        if m and (d := _d(m.group(3), MONTHS[m.group(2)[:3].lower()], m.group(1))):
            return d
    for t in texts:   # last resort: month and year only ('January 2026 Agenda', 'CDPSAgendaJanuary2026', '03_2026_PC') -> 1st of month
        if not t:
            continue
        s = re.sub(r"[_+]", " ", unquote(t))
        m = re.search(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?[\s\-]*(20\d\d)(?!\d)", s, re.I)
        if m and (d := _d(m.group(2), MONTHS[m.group(1)[:3].lower()], 1)):
            return d
        m = re.search(r"(?<!\d)(20\d\d)-(0[1-9]|1[0-2])(?!\d)", s)   # 2026-10-Borough-Council-Minutes
        if m and (d := _d(m.group(1), m.group(2), 1)):
            return d
        m = re.search(r"(?<![\d.\-/])(0[1-9]|1[0-2])[\s\-](20\d\d)(?!\d)", s)
        if m and (d := _d(m.group(2), m.group(1), 1)):
            return d
    return None


def docx_text(content):
    """Plain text of a Word .docx (paragraphs from word/document.xml) or a PowerPoint .pptx (each slide's text,
    in slide order; Schuylkill Twp posts concept-design presentations as .pptx)."""
    z = zipfile.ZipFile(io.BytesIO(content))
    names = z.namelist()
    if "word/document.xml" not in names:
        slides = sorted((n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.sub(r"\D", "", n)))
        if not slides:
            raise ValueError("not a PDF, Word or PowerPoint file (zip)")
        xml = "\n".join(re.sub(r"</a:p>", "\n", z.read(n).decode("utf8", "ignore")) for n in slides)
        return htmllib.unescape(re.sub(r"<[^>]+>", " ", xml))
    xml = z.read("word/document.xml").decode("utf8", "ignore")
    xml = re.sub(r"</w:p>|<w:br/>|<w:tab/>", "\n", xml)
    return htmllib.unescape(re.sub(r"<[^>]+>", "", xml))


def kind_of(text, fname):
    blob = f"{text} {fname}".lower()
    if re.search(r"minute|\bmins?\b", blob):
        return "minutes"
    if re.search(r"decision|order|opinion", blob):
        return "decision"
    if re.search(r"agenda", blob):
        return "agenda"
    return None


# link text that says nothing ("Click here to view the plans."): the file name is the better title
GENERIC_LINK = re.compile(r"(please\s+)?click\s+here\b.{0,40}|(view|download)\s+(the\s+)?(plans?|file|document)\.?"
                          r"|download\s+(pdf|file)\s*(\([^)]*\))?|copy\s+document\s+link", re.I)   # Pittsburgh: "Download pdf (455KB)"; Revize: "Copy document link"


ARCHIVE_SKIP = re.compile(r"recording|video|audio|advisory|re-?write|ordinance update|implementation|comprehensive plan|finance|personnel|public safety|public works|general government", re.I)


def archive_docs(html, page_url, only=None):
    """CivicPlus "Archive Center" (/Archive.aspx): one drop-down per board, one option per document. The heading above
    the drop-down names the board; the option's number is the file's address."""
    docs = []
    for sel in BeautifulSoup(html, "html.parser").find_all("select", id=re.compile(r"^amid", re.I)):
        head = sel.find_previous("label")
        head = head.get_text(" ", strip=True) if head else ""
        for o in sel.find_all("option"):
            m = re.fullmatch(r"\d+_\d+_0_(\d+)", (o.get("value") or "").strip())
            text = " ".join(o.get_text(" ", strip=True).split())
            label = f"{head} {text}"
            if not m or OFF_BOARD.search(label) or ARCHIVE_SKIP.search(label) or (only and not re.search(only, head, re.I)):
                continue
            # the township engineer's monthly report (Whitpain) lists every pending subdivision and land development
            # application, often weeks before it reaches a Planning Commission agenda
            engineer = re.search(r"engineer", head, re.I) is not None
            board = "Township Engineer" if engineer else (next((b for b, rx in BOARD_FROM_TEXT if rx.search(head)), None)
                                                         or next((b for b, rx in BOARD_FROM_TEXT if rx.search(text)), None))
            meeting = parse_date(text)
            if not board or not meeting:
                continue
            url = urljoin(page_url, f"/ArchiveCenter/ViewFile/Item/{m.group(1)}")
            kind = "report" if engineer else (kind_of(text, "") or kind_of(head, "") or "agenda")
            docs.append({"doc_id": kind + hashlib.sha1(url.encode()).hexdigest()[:12], "board": board, "kind": kind,
                         "title": f"{head} - {text}" if engineer and head else text, "meeting_date": meeting.isoformat(),
                         "url": url, "source_page": page_url})
    return docs


def munibit_docs(html, page_url, get, only=None, since=None):
    """Munibit sites (East Coventry, Jan 2027): the Agendas & Minutes page loads its file lists with a script from
    app.membershipware.com. Each script carries the town's whole file list as JSON (title, meeting date, folder tags);
    the folder path names the board ("Planning Commission / Meetings / Agendas"). The file itself is served from the
    town's own domain at /api/blob/viewBlob?i=... (the fileUrl link opens a viewer page instead)."""
    m = re.search(r'import mwjsResources from "([^"]+)"', html)
    if not m:
        return []
    js = get(htmllib.unescape(m.group(1))).text
    start = re.search(r"var mwjsMemberData\d+=", js)
    if not start:
        return []
    data = json.JSONDecoder().raw_decode(js, start.end())[0]
    cats = {c["catId"]: c for c in data.get("categories", [])}

    def path(cid):
        out, n = [], 0
        while cid in cats and n < 10:
            out.insert(0, cats[cid]["name"]); cid = cats[cid].get("parentId"); n += 1
        return out

    host = "https://" + urlparse(page_url).netloc
    docs = []
    for f in data.get("files", []):
        if f.get("hidden") or (f.get("fileType") or "").lower() not in ("pdf", "docx"):
            continue
        folders = [path(re.sub(r"-\d{4}$", "", t.get("eItemId") or "")) for t in f.get("tags") or []]
        folders = [p for p in folders if p]
        if not folders:
            continue
        head, title = " / ".join(folders[0]), " ".join((f.get("fileTitle") or "").split())
        if OFF_BOARD.search(folders[0][0]) or (only and not re.search(only, folders[0][0], re.I)):
            continue
        board = next((b for b, rx in BOARD_FROM_TEXT if rx.search(folders[0][0])), None)
        meeting = parse_date((f.get("dispDate") or "")[:10], title)
        i = re.search(r"[?&]i=([^&]+)", f.get("fileUrl") or "")
        if not board or not meeting or not i or meeting.isoformat() < (since or {}).get(board, ""):
            continue
        url = f"{host}/api/blob/viewBlob?i={i.group(1)}"
        kind = kind_of(head + " " + title, f.get("fileName") or "") or "agenda"
        docs.append({"doc_id": kind + hashlib.sha1(url.encode()).hexdigest()[:12], "board": board, "kind": kind,
                     "title": title, "meeting_date": meeting.isoformat(), "url": url, "source_page": page_url})
    return docs


PLAN_POST_DAYS = 730   # plan postings stay up while a project is active: keep those posted in the last 24 months


def posted_date(url):
    """When a file was put on the site, where its address says so: /uploads/2026/09/ (WordPress) or ?t=20260424... (Revize)."""
    m = re.search(r"[?&]t=(20\d\d)(\d\d)(\d\d)\d*", url)
    if m:
        return _d(*m.groups())
    m = re.search(r"/uploads/(20\d\d)/(\d\d)/", url)
    return _d(m.group(1), m.group(2), 1) if m else None


def find_docs(html, page_url, page_board, opts=None, fallback_date=None, skip_urls=()):
    """One record per dated development-board document linked from a page (duplicate links merged)."""
    opts = opts or {}
    if opts.get("archive"):
        return archive_docs(html, page_url, opts.get("archive_only"))
    doc_rx = re.compile(opts["doc"], re.I) if opts.get("doc") else DOC
    match_rx = re.compile(opts["match"], re.I) if opts.get("match") else None
    soup = BeautifulSoup(html, "html.parser")
    # some site builders (Revize) set <base href>: relative links resolve against it, not the page's own folder.
    # Use it only where it changes the path, so links on other sites keep the same URL (and the same doc_id).
    base_tag = soup.find("base", href=True)
    base = urljoin(page_url, base_tag["href"].strip()) if base_tag else None
    best, rows, heads = {}, {}, {}
    for a in soup.find_all("a", href=True):
        # browsers read "\" as "/" in web links (Turtle Creek: images\pdfs\2026\...) and forgive a doubled
        # scheme typo (East Franklin: "hhttps://"); do the same so those files download
        href = re.sub(r"^h(https?://)", r"\1", a["href"].strip().replace("\\", "/"), flags=re.I)
        url = urljoin(page_url, href).split("#")[0]
        if base:
            via_base = urljoin(base, href).split("#")[0]
            if urlparse(via_base).path != urlparse(url).path:
                url = via_base
        if not doc_rx.search(url):
            continue
        text = " ".join(a.get_text(" ", strip=True).replace("\xa0", " ").split())
        if opts.get("line_date") and not rows.get(url):   # "May 20 - Packet | Minutes" lines under a "2026 Packets and Minutes" heading
            bits = []
            for el in a.previous_elements:
                if getattr(el, "name", None) in ("br", "p", "li", "h2", "h3", "h4", "div"):
                    break
                if isinstance(el, str):
                    bits.append(el)
            line = " ".join("".join(reversed(bits)).split()).strip(" -|")
            hd = a.find_previous(["h2", "h3", "h4", "h5"])   # the nearest heading only: no year there, no date
            yr = re.search(r"20\d\d", hd.get_text(" ", strip=True)) if hd else None
            fy = re.search(r"(?<![\da-f])(20[0-3]\d)(?![\d])", unquote(urlparse(url).path.rsplit("/", 1)[-1]))
            if yr and fy and fy.group(1) != yr.group(0):   # the file name's year disagrees: trust neither
                yr = None
            line = re.sub(r"\s*\|.*$", "", line.split(" - ")[0] if " - " in line else line).strip()
            if yr and re.fullmatch(r"[A-Za-z]{3,9}\.? \d{1,2}", line):
                rows[url] = f"{line}, {yr.group(0)}"
        if url not in best or len(text) > len(best[url]):
            best[url] = text
            if opts.get("row"):   # plan tables: links just say "Plan"; the row names the project and its submission date
                tr = a.find_parent(["tr", "li", "p"])
                rows[url] = " ".join(tr.get_text(" ", strip=True).replace("\xa0", " ").split())[:opts.get("row_chars", 180)] if tr else ""
            if opts.get("heading"):   # accordion pages: the project's name is the panel heading above its files
                hd = a.find_previous("a", href=re.compile(opts["heading"]))
                if hd:
                    heads[url] = " ".join(hd.get_text(" ", strip=True).replace("\xa0", " ").split())[:120]
    docs = []
    for url, text in best.items():
        if url in skip_urls:
            continue
        fname = unquote(urlparse(url).path.rstrip("/").rsplit("/", 1)[-1])   # /document/council-agenda-dec-1st-2026/ serves the PDF itself
        label = f"{text} {fname}"
        if match_rx and not match_rx.search(f"{label} {url}"):
            continue
        # "keep": pages that hold only project plans, where "New Park Forest Middle School" is a project, not a parks board
        if not opts.get("keep") and (OFF_BOARD.search(label) or (NOT_MEETING.search(label) and not re.search(r"agenda|minute|hearing", label, re.I))):
            continue
        if re.search(r"cancel", label, re.I):
            continue
        board = page_board or next((b for b, rx in BOARD_FROM_TEXT if rx.search(label)), None) or (opts or {}).get("default")
        if not board:
            continue
        ym = re.search((opts or {}).get("ym") or r"(?!x)x", url)   # per-page year/month pattern in the URL, e.g. Agenda202611.pdf
        meeting = (_d(ym.group(1), ym.group(2), 1) if ym else None) or parse_date(text, fname, rows.get(url)) or \
            (posted_date(url) if opts.get("undated") else None) or fallback_date
        if not meeting:
            continue
        kind = kind_of(text, fname) or (opts or {}).get("kind") or "agenda"
        title = (fname if GENERIC_LINK.fullmatch(text) else text) or fname
        if rows.get(url) and rows[url] != text:
            title = f"{title} - {rows[url]}"
        if heads.get(url) and heads[url].lower() not in title.lower():
            title = f"{heads[url]} - {title}"
        doc = {"doc_id": kind + hashlib.sha1(url.encode()).hexdigest()[:12],
               "board": board, "kind": kind, "title": title,
               "meeting_date": meeting.isoformat(), "url": url, "source_page": page_url}
        # "link_only": plan links we can't read (a town's OneDrive folders): keep the project as the page describes it,
        # without fetching the folder
        if opts.get("link_only") and re.search(opts["link_only"], url, re.I):
            doc["link_only"] = True
        docs.append(doc)
    return docs


# A page that asks visitors to prove they are human ("One moment, please...") instead of the listing. We never answer
# or work around it: the town is reported as an error, its saved documents stay, and the next daily run looks again.
BOT_CHECK = re.compile(r"<title[^>]*>\s*(one moment, please|just a moment|checking your browser|attention required)", re.I)


def collect(site):
    key, name, county, pages = site
    out_dir = os.path.join(DATA_DIR, key); text_dir = os.path.join(out_dir, "text")
    os.makedirs(text_dir, exist_ok=True)
    index_path = os.path.join(out_dir, "documents.json")
    index = json.load(open(index_path)) if os.path.exists(index_path) else {}
    sessions = {}

    def session_for(url):
        host = urlparse(url).scheme + "://" + urlparse(url).netloc
        if host not in sessions:
            sessions[host] = PoliteSession(host)
        return sessions[host]

    cutoff = (date.today() - timedelta(days=LOOKBACK_DAYS)).isoformat()
    expanded = []
    for page in pages:   # a page with {y} and {m} is a monthly calendar: one entry per month back to the cutoff
        page_url, board, opts = (list(page) + [None])[:3]
        if "{y}" in page_url:
            d0 = date.today().replace(day=1)
            done = set()
            for i in range(LOOKBACK_DAYS // 30 + 2):
                m = (d0.month - 1 - i) % 12 + 1; y = d0.year + (d0.month - 1 - i) // 12
                u = page_url.format(y=y, m=m)
                if u not in done:   # a {y}-only page (one per year) is listed once
                    done.add(u); expanded.append((u, board, opts))
        else:
            expanded.append((page_url, board, opts))
    # Towns that make a new page each year ('board-of-supervisors-2025/'): when only last year's page is configured,
    # also try this year's. A guessed page that doesn't exist is skipped quietly.
    this_y, last_y = str(date.today().year), str(date.today().year - 1)
    have = {u for u, _, _ in expanded}
    for u, board, opts in list(expanded):
        if re.search(rf"(?<!\d){last_y}(?!\d)", u) and not re.search(r"wp-content|\.pdf|\.docx?$", u, re.I):
            guess = re.sub(rf"(?<!\d){last_y}(?!\d)", this_y, u)
            if guess not in have and not any(this_y in h and urlparse(h).netloc == urlparse(u).netloc and
                                             os.path.dirname(urlparse(h).path.rstrip("/")) == os.path.dirname(urlparse(u).path.rstrip("/"))
                                             for h in have):
                have.add(guess); expanded.append((guess, board, dict(opts or {}, guess=True)))

    def follow(resp, page_url, board, opts):
        """A calendar page that links to one page per meeting: read each recent meeting page. Files that sit on the
        calendar page itself (menus, sidebars) are left out, and a file with no date takes the meeting's date."""
        rx = re.compile(opts["follow"], re.I)
        if opts.get("sitemap"):   # sites that build their meeting lists with JavaScript still list every page in sitemap.xml
            links, site_files = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", resp.text), set()
        else:
            soup = BeautifulSoup(resp.text, "html.parser")
            site_files = {urljoin(page_url, a["href"].strip()).split("#")[0] for a in soup.find_all("a", href=True)}
            links = [urljoin(page_url, a["href"].strip()).split("#")[0] for a in soup.find_all("a", href=True)]
        # Meeting pages whose address carries no date (Provox: /meeting/details/909) take the date and board from the
        # link text or its table row ("12/07/2026 ... Planning Advisory Commission Meeting").
        texts = {}
        if not opts.get("sitemap"):
            for a in soup.find_all("a", href=True):
                row = a.find_parent(["tr", "li"])
                u = urljoin(page_url, a["href"].strip()).split("#")[0]
                texts[u] = texts.get(u, "") + " " + a.get_text(" ", strip=True) + " " + (row.get_text(" ", strip=True) if row else "")
        text_rx = re.compile(opts["follow_text"], re.I) if opts.get("follow_text") else None
        out, undated = [], 0
        for link in dict.fromkeys(links):
            if not rx.search(link) or link in seen_meetings:
                continue
            if text_rx and not text_rx.search(texts.get(link, "")):
                continue
            seen_meetings.add(link)
            when = parse_date(link) or parse_date(texts.get(link, ""))
            if not when and opts.get("undated_pages") and undated < opts["undated_pages"]:
                undated += 1   # posts titled only "Draft Agenda": the file inside carries the date
            elif not when or when.isoformat() < cutoff or when > date.today() + timedelta(days=21):
                continue
            inner = {k: v for k, v in opts.items() if k not in ("follow", "sitemap", "follow_text")}
            # one page per current project ("undated" plan pages): its files take the day we first see them
            fallback = when or (date.today() if opts.get("undated") else None)
            try:
                try:
                    html = session_for(link).get(link).text
                except Exception as e:   # Pittsburgh's sitemap lists some pages with a stray trailing period
                    if not (link.endswith(".") and re.search(r"\b404 Client Error", str(e))):
                        raise
                    html = session_for(link).get(link.rstrip(".")).text
            except Exception as e:   # one meeting page taken down (404) shouldn't hide the rest of the calendar
                if re.search(r"\b(404|410) Client Error", str(e)):
                    print(f"  ! {link}: {str(e)[:80]}")
                    continue
                raise
            docs = find_docs(html, link, board, inner, fallback_date=fallback, skip_urls=site_files)
            if opts.get("undated"):   # a project's own page: its name (the page title) leads each file's title
                t = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
                page = htmllib.unescape(" ".join(t.group(1).split("|")[0].split())) if t else ""
                for d in docs:
                    d["title"] = f"{page} - {d['title']}" if page and page.lower() not in d["title"].lower() else d["title"]
            out += docs
        return out

    seen_meetings, plan_posts = set(), set()
    plan_cutoff = min(cutoff, (date.today() - timedelta(days=PLAN_POST_DAYS)).isoformat())
    listing, errors = {}, []
    for page_url, board, opts in expanded:
        try:
            resp = session_for(page_url).get(page_url)
            if BOT_CHECK.search(resp.text[:5000]) or (resp.status_code == 202 and len(resp.text) < 1000):
                raise RuntimeError("the site answered with a bot check instead of the page")
            # "undated": plan postings (pending-plans pages) often carry no date; they take the day we first see them
            first_seen = date.today() if (opts or {}).get("undated") else None
            if (opts or {}).get("munibit"):   # its file server sends the PDF only to a visitor coming from the town's page
                session_for(page_url).s.headers["Referer"] = page_url
                found = munibit_docs(resp.text, page_url, lambda u: session_for(u).get(u), opts.get("boards"), opts.get("since"))
            else:
                found = follow(resp, page_url, board, opts) if (opts or {}).get("follow") else \
                    find_docs(resp.text, page_url, board, opts, fallback_date=first_seen)
            # the year's minutes moved to a year page ('2026boc-minutes') when next year's schedule went up: read it too
            if not (opts or {}).get("follow") and not (opts or {}).get("year_page") and not (opts or {}).get("munibit"):
                for extra in year_archive_pages(resp.text, page_url):
                    if extra not in have:
                        have.add(extra); expanded.append((extra, board, dict(opts or {}, guess=True, year_page=True)))
            for d in found:
                if (opts or {}).get("undated"):
                    plan_posts.add(d["doc_id"])
                listing.setdefault(d["doc_id"], d)
            if not found:   # say what came back, so an empty page can be told from a block or a redesign
                title = re.search(r"<title[^>]*>(.*?)</title>", resp.text, re.I | re.S)
                print(f"  ? {page_url}: no dated documents (HTTP {resp.status_code}, {len(resp.text)} bytes, "
                      f"title {(title.group(1).strip()[:60] if title else '-')!r}, {resp.text.lower().count('.pdf')} '.pdf' mentions)")
        except Exception as e:   # one page down shouldn't stop the others
            if (opts or {}).get("guess"):
                continue
            errors.append(f"{page_url}: {e}")
            print(f"  ! {page_url}: {str(e)[:150]}")
    if errors and not listing:
        raise RuntimeError("; ".join(errors)[:300])
    todo = [d for d in listing.values() if d["meeting_date"] >= (plan_cutoff if d["doc_id"] in plan_posts else cutoff) and d["doc_id"] not in index]
    FOUND[key] = len(listing)
    print(f"[{key}] {len(listing)} dated documents listed, {len(todo)} new within {LOOKBACK_DAYS} days")
    saved = dead = 0

    # a town added or fixed with months of files waiting (Pittsburgh, Dec 2026: ~140 large PDFs) would run past the
    # job's time limit: take the newest MAX_NEW per run, the rest follow on the next days
    if len(todo) > MAX_NEW:
        print(f"  ({len(todo) - MAX_NEW} older files left for the next run)")
        todo = sorted(todo, key=lambda x: x["meeting_date"])[-MAX_NEW:]
    for d in sorted(todo, key=lambda x: x["meeting_date"]):
        rec = dict(d, municipality=name, county=county, collected_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
        rec.pop("doc_id")
        if rec.pop("link_only", None):
            text = f"Plan posted on the town's current-projects page: {d['title']}"
            rec.update(pages=0, chars=len(text), needs_ocr=False, ocr=False, plan_post=True)
            open(os.path.join(text_dir, d["doc_id"] + ".txt"), "w").write(text)
            index[d["doc_id"]] = rec
            saved += 1
            print(f"  + {d['meeting_date']} {d['board']} {d['kind']} (page text only) {d['title'][:60]}")
            json.dump(index, open(index_path, "w"), indent=1, sort_keys=True)
            continue
        try:
            r = session_for(d["url"]).get(d["url"])
            # WordPress Download Manager links open a small page whose Download button carries the file's address
            m = None if r.content[:4] in (b"%PDF", b"PK\x03\x04") else \
                re.search(rb'data-downloadurl=["\']([^"\']+wpdmdl=[^"\']+)', r.content)
            if m:
                real = htmllib.unescape(m.group(1).decode())
                r = session_for(real).get(real)
            if r.content.startswith(b"PK"):          # Word (.docx) or PowerPoint (.pptx)
                text, pages_n, needs_ocr = docx_text(r.content), 1, False
            elif r.content.startswith(b"%PDF"):
                text, pages_n = pdf_text(r.content)
                needs_ocr = len(text.strip()) < 50 * pages_n
                if needs_ocr:   # plan sets: the cover sheets name the project; the drawings themselves are read by plan_sheets.py
                    text = ocr_text(r.content, 3, 4500) if d["doc_id"] in plan_posts else ocr_text(r.content)
            elif r.content[:3] == b"\xff\xd8\xff" or r.content[:8] == b"\x89PNG\r\n\x1a\n":
                # some towns post a project's site plan as a picture (PNG/JPEG); plan_sheets.py turns it into a sheet
                if d["doc_id"] not in plan_posts:
                    raise ValueError(f"not a PDF or Word file ({r.headers.get('content-type', '?')})")
                from PIL import Image
                import pytesseract
                img = Image.open(io.BytesIO(r.content))
                if max(img.size) < 2000:   # renderings and photos are smaller; scanned plan sheets run 2500+ px
                    raise ValueError(f"picture too small to be a plan sheet {img.size}")
                img.thumbnail((4500, 4500))
                text, pages_n, needs_ocr = pytesseract.image_to_string(img.convert("RGB")), 1, True
            else:
                raise ValueError(f"not a PDF or Word file ({r.headers.get('content-type', '?')})")
            if d["doc_id"] in plan_posts:   # the page's own words for the project come first; long note sheets add nothing
                text = f"Plan posted on the town's current-projects page: {d['title']}\n\n{text[:20000]}"
                rec["plan_post"] = True
            rec.update(pages=pages_n, chars=len(text.strip()), needs_ocr=needs_ocr, ocr=needs_ocr)
            # PDFs can carry broken characters (lone surrogates) that can't be written as UTF-8: replace them
            text = text.encode("utf-8", "replace").decode("utf-8")
            open(os.path.join(text_dir, d["doc_id"] + ".txt"), "w").write(text)
        except Exception as e:
            print(f"  ! {d['doc_id']} {d['url']}: {str(e)[:120]}")
            if re.search(r"\b(404|410) Client Error|robots\.txt disallows|picture too small", str(e)):
                dead += 1   # a missing file, or one the file host's robots.txt keeps us from fetching: nothing to fix on our side
            continue
        index[d["doc_id"]] = rec
        saved += 1
        print(f"  + {d['meeting_date']} {d['board']} {d['kind']} ({rec['pages']}p, {rec['chars']} chars) {d['title'][:60]}")
        json.dump(index, open(index_path, "w"), indent=1, sort_keys=True)
    json.dump(index, open(index_path, "w"), indent=1, sort_keys=True)
    if todo and not saved and dead < len(todo):   # every new file failed to download: say so in health instead of reporting them as new
        raise RuntimeError(f"{len(todo)} new documents listed but none could be saved")
    return saved


if __name__ == "__main__":
    from concurrent.futures import ThreadPoolExecutor
    from civicplus import shard_of
    only = sys.argv[1:]
    todo = shard_of([x for x in SITES if not only or x[0] in only], lambda x: x[0])
    def run(site):
        try:
            record_health(site[0], new=collect(site))
        except Exception as e:
            print(f"[{site[0]}] SKIPPED: {e}")
            record_health(site[0], error=e)
    with ThreadPoolExecutor(max_workers=4) as ex:
        list(ex.map(run, todo))
