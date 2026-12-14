"""
Eastern PA Commercial Real Estate News Scraper
Pulls from RSS feeds + Google News, filters by geography + CRE relevance,
scores articles, outputs JSON for the dashboard.
"""

import feedparser
import requests
import json
import os
import re
import time
from datetime import datetime, timezone
from dateutil import parser as dateparser
from urllib.parse import quote_plus, urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib

# ---------- CONFIG ----------

# Direct RSS feeds from Eastern PA outlets that publish them.
# Mix of statewide, regional, and city/business journals.
# Note: feeds confirmed broken in v3 were either removed or replaced with Google News queries below.
RSS_FEEDS = [
    # Lehigh Valley
    ("Lehigh Valley Business", "https://www.lvb.com/feed/"),
    ("WFMZ 69 News - Business", "https://www.wfmz.com/search/?f=rss&t=article&c=news/business&l=25&s=start_time&sd=desc"),
    ("WFMZ 69 News - Local", "https://www.wfmz.com/search/?f=rss&t=article&c=news/local&l=50&s=start_time&sd=desc"),

    # Philadelphia region
    ("Philadelphia Inquirer - Real Estate", "https://www.inquirer.com/arc/outboundfeeds/rss/category/real-estate/?outputType=xml"),
    ("Philadelphia Inquirer - Business", "https://www.inquirer.com/arc/outboundfeeds/rss/category/business/?outputType=xml"),
    ("Philadelphia Business Journal", "https://www.bizjournals.com/philadelphia/news/rss.xml"),
    ("Billy Penn", "https://billypenn.com/feed/"),
    ("Philadelphia YIMBY", "https://phillyyimby.com/feed/"),

    # Statewide / Harrisburg / Lancaster / Reading / Berks
    ("PennLive", "https://www.pennlive.com/arc/outboundfeeds/rss/?outputType=xml"),
    ("Central Penn Business Journal", "https://www.cpbj.com/feed/"),
    ("LancasterOnline - Business", "https://lancasteronline.com/search/?f=rss&t=article&c=business&l=25&s=start_time&sd=desc"),
    ("Reading Eagle", "https://www.readingeagle.com/feed/"),
    ("Spotlight PA", "https://www.spotlightpa.org/feeds/articles/"),

    # Additional Eastern PA local papers
    ("Times News (Carbon County)", "https://www.tnonline.com/feed/"),
    ("The Mercury (Pottstown)", "https://www.pottsmerc.com/feed/"),
    ("Daily Local News (Chester)", "https://www.dailylocal.com/feed/"),
    ("Times Herald (Norristown)", "https://www.timesherald.com/feed/"),
    ("The Sentinel (Carlisle)", "https://cumberlink.com/search/?f=rss&t=article&c=news&l=25&s=start_time&sd=desc"),
    ("Standard-Speaker (Hazleton)", "https://www.standardspeaker.com/search/?f=rss&t=article&c=news&l=25&s=start_time&sd=desc"),
    ("Daily Item (Sunbury)", "https://www.dailyitem.com/search/?f=rss&t=article&c=news&l=25&s=start_time&sd=desc"),

    # Northern Tier / North-Central PA papers
    ("Williamsport Sun-Gazette", "https://www.sungazette.com/feed/"),
    ("Lock Haven Express", "https://www.lockhaven.com/feed/"),
    ("Centre Daily Times", "https://www.centredaily.com/news/?widgetName=rssfeed&widgetContentId=712015&getXmlFeed=true"),
    ("Wyoming County Press Examiner", "https://www.wcexaminer.com/feed/"),

    # Trade press relevant to PA
    ("ROI-NJ (regional)", "https://www.roi-nj.com/feed/"),
    ("REBusinessOnline - Northeast", "https://rebusinessonline.com/category/northeast/feed/"),
]

# Google News RSS searches — these catch articles from outlets we don't directly subscribe to.
# Each query is constructed to bias toward Eastern PA + CRE topics.
GOOGLE_NEWS_QUERIES = [
    # Topical / CRE-focused
    '"Lehigh Valley" (retail OR "shopping center" OR lease OR developer)',
    '"Lehigh Valley" (zoning OR rezoning OR "land development")',
    '"Allentown" OR "Bethlehem" OR "Easton" (commercial real estate OR development)',
    '"Berks County" OR "Reading PA" (commercial OR development OR zoning)',
    '"Lancaster County" (commercial real estate OR industrial OR development)',
    '"Northampton County" PA (development OR commercial OR zoning)',
    '"Bucks County" PA (commercial real estate OR development)',
    '"Montgomery County" PA (commercial real estate OR retail)',
    '"Chester County" PA (commercial real estate OR development)',
    '"Eastern Pennsylvania" (warehouse OR industrial OR distribution OR logistics)',
    'PPL Center OR "NIZ Allentown" (development OR investment)',
    '"Lehigh Valley" (medical office OR healthcare real estate)',
    'Pennsylvania (groundbreaking OR "broke ground") (retail OR office OR industrial)',

    # Township and government activity (added in v2)
    '"Lehigh Valley Planning Commission" OR "LVPC"',
    '"Delaware Valley Regional Planning" OR "DVRPC"',
    '"Lower Macungie" OR "Upper Macungie" (planning OR zoning OR supervisors)',
    '"South Whitehall" OR "North Whitehall" OR "Whitehall Township" (zoning OR planning OR development)',
    '"Hanover Township" OR "Bethlehem Township" PA (planning OR zoning)',
    '"Salisbury Township" OR "Upper Saucon" OR "Lower Saucon" (zoning OR development)',
    '"Forks Township" OR "Palmer Township" OR "Williams Township" (development OR zoning)',
    '"Upper Macungie" OR "Lower Macungie" (warehouse OR industrial OR distribution)',
    '"Berks County" (planning commission OR "land development" OR rezoning)',
    '"Bucks County" (planning commission OR zoning hearing OR supervisors approve)',
    '"Montgomery County" PA (planning commission OR zoning hearing)',
    '"Chester County" (planning commission OR "land development plan")',
    'Pennsylvania "supervisors approve" (warehouse OR retail OR commercial)',
    'Pennsylvania "zoning hearing board" (variance OR commercial OR retail)',

    # Sector-specific
    '"Lehigh Valley" (data center OR "data centers")',
    'Pennsylvania (warehouse moratorium OR warehouse opposition)',
    '"Eastern PA" (last mile OR fulfillment center)',
    '"Lehigh Valley" (apartment OR multifamily OR "mixed-use")',

    # Northern Tier / North-Central PA (added v3)
    '"Lycoming County" (development OR commercial OR zoning OR warehouse)',
    '"Bradford County" PA (development OR commercial OR industrial)',
    '"Tioga County" PA (development OR commercial OR zoning)',
    '"Potter County" PA (development OR commercial)',
    '"Williamsport" PA (commercial real estate OR development OR retail)',
    '"Susquehanna Valley" (development OR commercial OR industrial)',
    '"Northumberland County" PA (development OR commercial OR zoning)',
    '"Columbia County" PA OR "Montour County" (development OR commercial)',
    '"Centre County" PA (commercial real estate OR development OR zoning)',
    '"State College" PA (commercial OR retail OR development)',
    '"Northern Tier" Pennsylvania (development OR industrial OR commercial)',
    'Pennsylvania (natural gas OR Marcellus) (industrial site OR development OR warehouse)',

    # Outlet-targeted searches — backfills for sources whose direct RSS is dead (v4)
    'site:lehighvalleynews.com (development OR commercial OR zoning OR retail)',
    'site:poconorecord.com (development OR commercial OR zoning OR retail)',
    'site:buckscountycouriertimes.com (development OR commercial OR zoning)',
    'site:citizensvoice.com (development OR commercial OR zoning)',
    'site:thetimes-tribune.com (development OR commercial OR zoning)',
    'site:thedailyreview.com (development OR commercial OR zoning)',
    'site:pressenterpriseonline.com (development OR commercial OR zoning)',
    'site:republicanherald.com (development OR commercial OR zoning)',
    'site:tiogapublishing.com (development OR commercial OR zoning)',
    'site:spotlightpa.org (development OR commercial OR zoning OR retail)',
    'site:mcall.com (opens OR "new location" OR lease OR developer OR zoning)',
    # Early signals: projects before approval (v7)
    'site:mcall.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:lehighvalleynews.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:lvb.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:readingeagle.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:lancasteronline.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:pennlive.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:cpbj.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:pottsmerc.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:dailylocal.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:timesherald.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:inquirer.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:bizjournals.com/philadelphia ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:ydr.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:cumberlink.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:tnonline.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:timesleader.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:citizensvoice.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    'site:standardspeaker.com ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("Lehigh Valley") ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("Berks County" OR "Reading PA") ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("Lancaster County" PA) ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("Montgomery County" PA) ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("Bucks County") ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("Chester County" PA) ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("Delaware County" PA) ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("York County" PA) ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("Cumberland County" PA) ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    '("Dauphin County" OR Harrisburg) ("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")',
    # WFMZ blocks our direct feed (HTTP 429), so reach its stories through Google News
    'site:wfmz.com ("could be coming" OR "planning commission" OR "zoning hearing" OR rezoning OR "land development")',
    'site:wfmz.com (opens OR "new location" OR "now open" OR store OR restaurant OR warehouse OR apartments)',
    'site:wfmz.com (Sheetz OR Wawa OR "Chick-fil-A" OR "7 Brew" OR Starbucks OR Aldi OR Lidl OR "Dollar General")',
    'site:wfmz.com (developer OR "proposed" OR "plans call for" OR "site plan") "Lehigh Valley"',

    # County-by-county tenant news searches (added v6 — aggressive expansion)
    # These catch openings/closings/expansions that don't use formal CRE language
    '"Lehigh County" (opens OR "new location" OR "now open" OR debuts)',
    '"Lehigh County" (closes OR closing OR "going out of business")',
    '"Northampton County" (opens OR "new location" OR "now open" OR debuts)',
    '"Northampton County" (closes OR closing OR "going out of business")',
    '"Berks County" (opens OR "new location" OR "now open" OR debuts)',
    '"Berks County" (closes OR closing OR "going out of business")',
    '"Bucks County" (opens OR "new location" OR "now open" OR debuts)',
    '"Bucks County" (closes OR closing OR "going out of business")',
    '"Montgomery County" PA (opens OR "new location" OR "now open" OR debuts)',
    '"Montgomery County" PA (closes OR closing OR "going out of business")',
    '"Chester County" PA (opens OR "new location" OR "now open" OR debuts)',
    '"Chester County" PA (closes OR closing OR "going out of business")',
    '"Lancaster County" (opens OR "new location" OR "now open" OR debuts)',
    '"Lancaster County" (closes OR closing OR "going out of business")',
    '"Delaware County" PA (opens OR "new location" OR "now open" OR debuts)',
    '"Schuylkill County" (opens OR "new location" OR debuts)',
    '"Monroe County" PA (opens OR "new location" OR debuts)',
    '"Carbon County" PA (opens OR "new location" OR debuts)',
    '"Lackawanna County" (opens OR "new location" OR "now open" OR debuts)',
    '"Luzerne County" (opens OR "new location" OR "now open" OR debuts)',
    '"Dauphin County" (opens OR "new location" OR debuts)',
    '"Lebanon County" (opens OR "new location" OR debuts)',
    '"Cumberland County" PA (opens OR "new location" OR debuts)',
    '"York County" PA (opens OR "new location" OR debuts)',

    # Tenant + region searches — catch chains expanding INTO Eastern PA
    'Pennsylvania "first location" (restaurant OR store OR coffee OR cafe)',
    'Pennsylvania "first Pennsylvania location"',
    'Pennsylvania "expanding to" (Lehigh Valley OR Lancaster OR Berks OR Bucks)',
    '"Eastern Pennsylvania" (opens OR "new store" OR "new restaurant")',
    'Lehigh Valley "now serving" OR "now open"',
    '"coming soon" Lehigh Valley OR Lancaster PA OR Bucks County',
    'Pennsylvania (franchise OR franchisee) (opens OR "new location")',

    # Lease and deal news — broader than the v3 set
    'Pennsylvania "signed a lease" (retail OR commercial OR shopping)',
    'Pennsylvania (sold for OR "trades for") (shopping center OR retail OR office)',
    '"Lehigh Valley" OR "Lancaster County" OR "Berks County" ("sold for" OR "purchased for")',

    # Hospitality, multifamily, healthcare expansion
    'Pennsylvania (hotel OR hospitality) (opens OR "breaks ground" OR planned)',
    '"Lehigh Valley" OR "Lancaster County" (apartment OR multifamily) (opens OR planned OR proposed)',
    'Pennsylvania (urgent care OR "medical office" OR clinic) (opens OR "new location")',
]

# Geography filter — article must mention at least one of these to be Eastern PA relevant.
EASTERN_PA_TERMS = [
    # Counties — Eastern/Southeastern PA
    "lehigh county", "northampton county", "berks county", "bucks county",
    "montgomery county", "chester county", "delaware county", "philadelphia county",
    "lancaster county", "schuylkill county", "carbon county", "monroe county",
    "pike county", "wayne county", "lackawanna county", "luzerne county",
    "dauphin county", "york county", "cumberland county", "lebanon county",
    # Counties — Northern Tier / North-Central / Northeast PA (added v3)
    "lycoming county", "bradford county", "potter county", "tioga county",
    "sullivan county", "wyoming county", "susquehanna county", "columbia county",
    "montour county", "northumberland county", "snyder county", "union county",
    "clinton county", "centre county",
    # Cities/boroughs in Eastern PA
    "allentown", "bethlehem", "easton", "reading", "lancaster", "harrisburg",
    "philadelphia", "scranton", "wilkes-barre", "pottstown", "norristown",
    "doylestown", "west chester", "media pa", "king of prussia", "exton",
    "quakertown", "emmaus", "macungie", "hellertown", "nazareth", "phillipsburg",
    "stroudsburg", "hazleton", "pottsville", "lebanon pa", "york pa",
    # Lehigh Valley townships and boroughs (added v5 — critical for tenant news)
    "whitehall", "whitehall township", "south whitehall", "north whitehall",
    "lower macungie", "upper macungie", "salisbury township",
    "upper saucon", "lower saucon", "hanover township", "bethlehem township",
    "forks township", "palmer township", "williams township",
    "lower nazareth", "upper nazareth", "moore township", "bushkill township",
    "lower mount bethel", "upper mount bethel", "plainfield township",
    "weisenberg", "lynn township", "heidelberg township", "lowhill township",
    "north catasauqua", "catasauqua", "coplay", "northampton borough",
    "fountain hill", "freemansburg", "wilson borough", "west easton",
    "tatamy", "stockertown", "bath pa", "wind gap", "pen argyl",
    "bangor pa", "walnutport", "slatington", "northampton county courthouse",
    "cedar crest", "tilghman street", "hamilton boulevard", "macarthur road",
    "route 222", "route 309", "route 33", "lehigh valley mall",
    "south side bethlehem", "south bethlehem", "lehigh valley international",
    "lvia", "abe airport",
    # Cities/boroughs in Northern Tier / North-Central PA (added v3)
    "williamsport", "muncy", "jersey shore pa", "lock haven", "bloomsburg",
    "danville pa", "lewisburg", "sunbury", "selinsgrove", "state college",
    "bellefonte", "towanda", "sayre pa", "athens pa", "mansfield pa",
    "wellsboro", "coudersport", "tunkhannock", "montrose pa", "berwick",
    # Regional terms
    "lehigh valley", "eastern pa", "eastern pennsylvania", "southeastern pa",
    "southeastern pennsylvania", "northeastern pa", "northeastern pennsylvania",
    "south central pa", "north central pa", "northern tier", "endless mountains",
    "philadelphia region", "delaware valley", "susquehanna valley",
    "poconos", "main line",
    # Anchor institutions / known projects
    "ppl center", "niz", "neighborhood improvement zone", "lehigh university",
    "lafayette college", "muhlenberg college",
]

# Topic relevance — article must hit on CRE / development / zoning themes.
# Weights: 3 = strong signal, 2 = solid signal, 1 = supporting context
CRE_TERMS = {
    # ===== HIGH-VALUE TERMS (weight 3) =====
    # Specific transaction language
    "retail leasing": 3, "commercial real estate": 3, "shopping center": 3,
    "ground breaking": 3, "broke ground": 3, "lease signed": 3, "signs lease": 3,
    "signed a lease": 3, "inks deal": 3, "inked a deal": 3,
    "rezoning": 3, "zoning change": 3, "land development plan": 3,
    "investment sale": 3, "sold for": 3, "trade for": 3, "traded for": 3,
    "medical office building": 3, "industrial park": 3, "distribution center": 3,
    "mixed-use development": 3, "build-to-suit": 3, "tenant rep": 3,
    "site plan": 3, "subdivision plan": 3,
    # Tenant news — high-value phrases (added v4)
    "new location": 3, "second location": 3, "third location": 3,
    "first location": 3, "first store": 3, "new store": 3,
    "now open": 3, "coming soon": 3, "soft opening": 3, "grand opening": 3,
    "set to open": 3, "expected to open": 3, "plans to open": 3,
    "will open": 3, "to open in": 3, "coming to": 3, "set to launch": 3,
    "first east coast": 3, "first pennsylvania": 3, "first mid-atlantic": 3,
    "east coast store": 3, "east coast location": 3, "expanding to pa": 3,
    "going out of business": 3, "out of business": 3,
    "permanently closed": 3, "closing its doors": 3, "closes for good": 3,
    "former site of": 3, "former space": 3, "long-vacant": 3,
    # Early signals: a project before it's approved or built (added v7)
    "could be coming": 3, "may be coming": 3, "plans filed": 3, "filed plans": 3, "submitted plans": 3,
    "plans submitted": 3, "seeks approval": 3, "seeking approval": 3, "seek approval": 3, "eyes site": 3,
    "eyeing": 3, "eyes former": 3, "wants to build": 3, "looking to build": 3, "plans call for": 3,
    "sketch plan": 3, "preliminary plan": 3, "conditional use hearing": 3, "proposed development": 3,
    "proposed project": 3, "proposed store": 3, "proposed warehouse": 3, "proposed apartments": 3,
    "pitches plan": 3, "unveils plans": 3, "plans unveiled": 3, "plans for a": 3,
    "proposed": 2, "proposal": 2, "pitched": 2,
    "take over": 3, "took over": 3, "taking over": 3,

    # ===== MEDIUM-VALUE TERMS (weight 2) =====
    # Property classes
    "retail": 2, "warehouse": 2, "industrial": 2, "office space": 2,
    "hotel": 2, "boutique hotel": 2, "event venue": 2, "banquet hall": 2,
    "apartment complex": 2, "apartment building": 2, "apartments": 2, "multifamily": 2,
    # Dec 2026: anchors that were missing
    "data center": 3, "square-foot": 2, "square feet": 2, "-unit": 2, "housing": 2, "headquarters": 2,
    "campus": 1, "plant": 1, "manufacturer": 1, "chain": 1, "branch": 1, "grocer": 1, "motel": 1,
    "mall": 2, "mixed use": 2, "shops": 1, "chicken": 1, "bakery cafe": 1,
    "townhomes": 2, "condominiums": 2, "condos": 2,
    "assisted living": 2, "senior living": 2, "memory care": 2,
    "urgent care": 2, "medical office": 2, "outpatient": 2, "clinic": 2,
    "dental office": 2, "veterinary": 2, "physical therapy": 2,
    # CRE players
    "developer": 2, "development": 2, "construction": 2, "lease": 2,
    "tenant": 2, "landlord": 2, "broker": 2, "brokerage": 2, "real estate": 2,
    "investor": 2, "owner": 2, "property owner": 2,
    # Land use / government
    "zoning": 2, "planning commission": 2, "township": 2, "borough": 2,
    "supervisors": 2, "zoning hearing": 2, "variance": 2, "conditional use": 2,
    # Project status
    "redevelopment": 2, "renovation": 2, "renovating": 2, "renovated": 2,
    "anchor tenant": 2, "big box": 2, "strip mall": 2, "strip center": 2,
    "acquisition": 2, "acquired": 2, "acquires": 2, "purchased": 2, "purchases": 2,
    "groundbreaking": 2, "expansion": 2, "expanding": 2, "expanded": 2,
    "opening": 2, "opens": 2, "opened": 2, "open in": 2,
    "relocating": 2, "relocate": 2, "relocates": 2, "relocated": 2,
    "moves to": 2, "moved to": 2, "moving to": 2,
    "closing": 2, "closes": 2, "closed": 2, "shutting down": 2, "shuts down": 2,
    "debuts": 2, "debuted": 2, "launches": 2, "launched": 2,
    "files for": 2, "filed for": 2, "applies for": 2, "applied for": 2,
    "plans to": 2, "proposed": 2, "proposing": 2,
    "groundwork": 2, "broke down": 2, "demolished": 2, "demolition": 2,

    # ===== SUPPORTING CONTEXT (weight 1) =====
    # Generic property/business words
    "property": 1, "building": 1, "facility": 1, "store": 1, "site": 1,
    # Food & beverage tenants (added v4)
    "restaurant": 1, "eatery": 1, "diner": 1, "cafe": 1, "coffee shop": 1,
    "sandwich shop": 1, "pizza shop": 1, "pizzeria": 1, "bakery": 1,
    "brewery": 1, "taproom": 1, "wine bar": 1, "cocktail bar": 1,
    "ice cream": 1, "frozen yogurt": 1, "smoothie": 1, "juice bar": 1,
    "food truck": 1, "ghost kitchen": 1, "food hall": 1,
    "deli": 1, "bagel shop": 1, "donut shop": 1, "bbq": 1, "barbecue": 1,
    "steakhouse": 1, "sushi": 1, "ramen": 1, "taco": 1, "burrito": 1,
    "hot dog": 1, "burger": 1, "fast casual": 1, "fast food": 1,
    "fine dining": 1, "gastropub": 1,
    # Retail categories (added v4)
    "boutique": 1, "boutique store": 1, "consignment": 1, "thrift store": 1,
    "salon": 1, "spa": 1, "barbershop": 1, "nail salon": 1,
    "gym": 1, "fitness center": 1, "yoga studio": 1, "crossfit": 1,
    "dispensary": 1, "cannabis": 1,
    "bookstore": 1, "bicycle shop": 1, "pet store": 1, "florist": 1,
    "auto body": 1, "car wash": 1, "tire shop": 1,
    # Standard retail anchors
    "grocery": 1, "supermarket": 1, "drugstore": 1, "pharmacy": 1,
    "bank branch": 1, "credit union": 1,
    "dollar general": 1, "dollar tree": 1, "family dollar": 1,
    "walmart": 1, "target": 1, "costco": 1, "sam's club": 1,
    "wawa": 1, "sheetz": 1, "royal farms": 1,
    "aldi": 1, "lidl": 1, "weis": 1, "giant food": 1, "wegmans": 1,
    "whole foods": 1, "trader joe": 1, "acme markets": 1,
    "starbucks": 1, "dunkin": 1, "panera": 1,
    "chipotle": 1, "jersey mike": 1, "chick-fil-a": 1, "five guys": 1,
    "shake shack": 1, "panda express": 1, "raising cane": 1,
    "cava": 1, "sweetgreen": 1, "qdoba": 1, "taco bell": 1, "wendy": 1,
    "popeyes": 1, "kfc": 1, "mcdonald": 1, "burger king": 1,
    "tj maxx": 1, "marshalls": 1, "homegoods": 1, "ross stores": 1, "ross dress": 1,
    "lowe's": 1, "home depot": 1, "ace hardware": 1, "tractor supply": 1,
    "petco": 1, "petsmart": 1,
    "ulta": 1, "sephora": 1, "bath & body": 1,
    "best buy": 1, "verizon store": 1, "at&t store": 1,
    "planet fitness": 1, "la fitness": 1, "anytime fitness": 1,
    "amazon": 1, "fedex": 1, "ups ": 1,
    # Healthcare / wellness chains
    "lehigh valley health": 1, "st. luke": 1, "geisinger": 1, "penn medicine": 1,
    "tower health": 1, "wellspan": 1, "patient first": 1, "mvp health": 1,
    "concentra": 1,
    # Hospitality
    "marriott": 1, "hilton": 1, "hyatt": 1, "holiday inn": 1, "hampton inn":1,
    "courtyard": 1, "fairfield": 1, "residence inn": 1, "homewood suites": 1,
    "best western": 1, "comfort inn": 1, "wyndham": 1, "airbnb": 1,
}

# Hard-exclude topics — these get rejected even if they pass geography/topic filters.
# Expanded in v6 to actively reject the most common false-positive patterns.
EXCLUDE_TERMS = [
    # Government budgets and taxes ("proposed" pulls these in; they aren't projects)
    "proposed budget", "budget proposal", "proposed 2026 budget", "proposed 2027 budget", "proposed 2028 budget",
    "budget for the fiscal year", "fiscal year 2027", "tax hike", "tax increase", "tax bills", "property tax",
    "millage", "spending plan", "budget increase", "balances budget", "balances proposed",
    # Sports
    "obituary", "obituaries", "high school sports", "college sports",
    "varsity", "football game", "basketball game", "baseball game",
    "championship game", "playoff game", "all-american",
    "touchdown", "rushing yards", "passing yards", "home run",
    "field goal", "free throw", "scoring leader",
    # Crime / police blotter — usually not CRE relevant
    "arrested", "charged with", "police blotter", "indicted",
    "sentenced to", "pleaded guilty", "criminal complaint",
    "homicide", "shooting victim", "armed robbery",
    # Lifestyle / entertainment
    "horoscope", "celebrity", "movie review", "film review", "concert review",
    "recipe", "food recipe", "cooking with",
    "weather forecast", "weather alert", "winter storm warning",
    # Restaurant reviews (different from opening news!)
    "restaurant review", "first bite", "we tried", "taste test",
    "menu review", "food critic",
    # Politics / elections (unless explicitly about real estate)
    "election results", "campaign finance", "primary election",
    "voter turnout", "ballot measure",
    # Obvious junk
    "fundraiser", "fundraising event", "benefit dinner",
    "graduation", "valedictorian", "homecoming",
    "wedding announcement", "engagement announcement",
    "scholarship recipient", "honor roll", "dean's list",
    # Generic non-CRE news that often mentions geography
    "school district", "school board", "superintendent",
    "vaccination clinic", "health screening",
    # Dec 2026: weather, traffic and police news
    "weather", "forecast", "how much rain", "how much snow", "inches of snow", "snowfall", "flood watch", "flood warning",
    "crash", "tractor-trailer", "traffic alert", "lanes closed", "lane closures", "state police", "police say",
    "killed in", "fatal", "missing person", "house fire",
]

# Terms that never make a story real-estate news on their own (see article_score).
CONTEXT_ONLY_TERMS = {
    # actions and events
    "coming to", "could be coming", "may be coming", "set to launch", "take over", "took over", "taking over", "eyeing",
    "plans for a", "plans to", "will open", "to open in", "set to open", "expected to open", "plans to open", "open in",
    "opening", "opens", "opened", "closing", "closes", "closed", "shutting down", "shuts down", "out of business",
    "going out of business", "closing its doors", "closes for good", "permanently closed", "debuts", "debuted",
    "launches", "launched", "moves to", "moved to", "moving to", "relocating", "relocate", "relocates", "relocated",
    "files for", "filed for", "applies for", "applied for", "broke down", "expansion", "expanding", "expanded",
    "acquisition", "acquired", "acquires", "purchased", "purchases",
    "inks deal", "inked a deal", "proposed", "proposal", "pitched", "proposing", "renovation", "renovating",
    "renovated", "demolished", "demolition", "groundwork", "now open", "coming soon", "seeks approval",
    "seeking approval", "seek approval", "former site of", "former space", "long-vacant",
    # government words, and brand names that are also ordinary words or town names
    "township", "borough", "supervisors", "owner", "investor", "target", "courtyard", "fairfield", "ups ", "spa",
}

# ===== STATE-EXCLUSION LOGIC (v7) =====
# Some city names (Reading, Lancaster, York, Bethlehem) exist in other states.
# To avoid false positives, we use these sets to disambiguate.

# These geography terms are AMBIGUOUS — they exist in PA AND in other states.
# When an article hits one of these but ALSO mentions another state, we reject.
AMBIGUOUS_CITIES = {
    "reading", "lancaster", "york", "bethlehem", "lebanon",
    "easton",  # also in Maryland and Massachusetts
    "harrisburg",  # also in Illinois, Oregon
    "scranton",  # also in Iowa, Kansas
}

# Unambiguous PA signals — if ANY of these are in the article, it's PA-relevant
# even if other states are also mentioned (e.g. "NY-based chain opens in PA").
# These override the other-state rejection.
PA_STRONG_SIGNALS = {
    "pennsylvania", " pa ", " pa.", "pa-", "lehigh valley",
    "eastern pa", "eastern pennsylvania", "southeastern pa",
    "southeastern pennsylvania", "northeastern pa", "northeastern pennsylvania",
    "philadelphia region", "delaware valley", "poconos", "main line",
    # PA county names are unambiguous when they include "county"
    "lehigh county", "northampton county", "berks county", "bucks county",
    "montgomery county", "chester county", "delaware county", "philadelphia county",
    "lancaster county", "schuylkill county", "carbon county", "monroe county",
    "pike county", "wayne county", "lackawanna county", "luzerne county",
    "dauphin county", "york county", "cumberland county", "lebanon county",
    "lycoming county", "bradford county", "potter county", "tioga county",
    "sullivan county", "wyoming county", "susquehanna county", "columbia county",
    "montour county", "northumberland county", "snyder county", "union county",
    "clinton county", "centre county",
    # Unambiguous PA cities
    "allentown", "scranton pa", "wilkes-barre", "pottstown", "norristown",
    "philadelphia",  # also exists elsewhere but rarely
    "doylestown", "king of prussia", "exton", "quakertown", "emmaus",
    "macungie", "hellertown", "nazareth", "stroudsburg", "hazleton",
    "pottsville", "phillipsburg",
    # Lehigh Valley anchor terms
    "ppl center", "niz", "neighborhood improvement zone",
    "lehigh university", "lafayette college", "muhlenberg college",
}

# Other-state markers that trigger rejection for ambiguous-only articles
OTHER_STATE_MARKERS = [
    # Full state names (include leading space to avoid matching "alabama" inside other words)
    " alabama", " alaska", " arizona", " arkansas", " california",
    " colorado", " connecticut", " delaware,", " florida", " georgia",
    " hawaii", " idaho", " illinois", " indiana", " iowa", " kansas",
    " kentucky", " louisiana", " maine", " maryland", " massachusetts",
    " michigan", " minnesota", " mississippi", " missouri", " montana",
    " nebraska", " nevada", " new hampshire", " new jersey",
    " new mexico", " new york state", " north carolina", " north dakota",
    " ohio", " oklahoma", " oregon", " rhode island",
    " south carolina", " south dakota", " tennessee", " texas", " utah",
    " vermont", " virginia", " washington state",
    " west virginia", " wisconsin", " wyoming,",
    # State abbreviations with comma (e.g. "North Reading, MA")
    ", ma", ", ma.", ", ma ", "(ma)",
    ", ca", ", ca.", ", ca ", "(ca)",
    ", tx", ", tx.", ", tx ", "(tx)",
    ", fl", ", fl.", ", fl ", "(fl)",
    ", ny ", ", ny.",  # "ny" alone is risky — could match "any" etc, but with space/period before is safer
    ", oh", ", oh.", ", oh ",
    ", il", ", il.", ", il ",
    ", mi", ", mi.", ", mi ",
    ", nc", ", nc.", ", nc ",
    ", sc", ", sc.", ", sc ",
    ", va", ", va.", ", va ",
    ", md", ", md.", ", md ",
    ", ct", ", ct.", ", ct ",
    ", nj", ", nj.", ", nj ",
    ", ga", ", ga.", ", ga ",
    # NYC metro area indicators (added v8 — REBusinessOnline often covers NY suburbs)
    "new york city", "westchester county", "long island ny", "manhattan",
    "brooklyn ny", "queens ny", "the bronx", "staten island",
    "n.y.", "n.j.", "n.y ", "n.j ",
    "nyc ", " nyc.",
    # NJ markers (in case NJ deals slip through)
    "north jersey", "south jersey", "jersey city nj", "newark nj",
    # New England that REBusinessOnline covers
    "boston ma", "providence ri", "hartford ct",
]


# Per-feed timeout
TIMEOUT = 15
# Realistic browser user-agent — bypasses many "no bots" blocks
USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"


# ---------- FUNCTIONS ----------

def normalize_text(s):
    return (s or "").lower()


def fetch_feed(name, url):
    """Fetch and parse a single RSS feed.

    - Uses a realistic browser user-agent to bypass basic bot detection.
    - Retries once on HTTP 429 (rate-limited) after a short delay.
    """
    import time as _time

    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/rss+xml, application/xml, text/xml, application/atom+xml, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Cache-Control": "no-cache",
    }

    for attempt in range(2):  # one retry on 429
        try:
            resp = requests.get(url, headers=headers, timeout=TIMEOUT, allow_redirects=True)
            if resp.status_code == 200:
                parsed = feedparser.parse(resp.content)
                return name, parsed.entries, None
            if resp.status_code == 429 and attempt == 0:
                # Rate-limited — wait and retry once
                _time.sleep(3)
                continue
            return name, [], f"HTTP {resp.status_code}"
        except Exception as e:
            if attempt == 0:
                _time.sleep(1)
                continue
            return name, [], str(e)[:80]

    return name, [], "Failed after retry"


def fetch_google_news(query):
    """Build a Google News RSS URL for a query and fetch it."""
    url = f"https://news.google.com/rss/search?q={quote_plus(query)}&hl=en-US&gl=US&ceid=US:en"
    return fetch_feed(f"Google News: {query[:50]}", url)


def _word_match(needle, text):
    """Match needle in text only at word boundaries.

    Prevents 'chester county' from matching inside 'westchester county',
    'york' from matching inside 'new york', etc.
    """
    # Build pattern: word boundary, escaped needle, word boundary
    pattern = r'(?<![a-zA-Z])' + re.escape(needle) + r'(?![a-zA-Z])'
    return re.search(pattern, text) is not None



# ===== STATEWIDE (v9, Dec 2026) =====
# All 67 counties, grouped into regions for the NewsTracker filters.
import sys as _sys
_sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from pa_regions import REGIONS, COUNTY_REGION  # noqa: E402

ALL_COUNTIES = sorted(COUNTY_REGION)
# County names that also exist in nearby states: they count only with a Pennsylvania signal nearby.
AMBIGUOUS_COUNTIES = {"Adams", "Armstrong", "Beaver", "Bedford", "Butler", "Cameron", "Crawford", "Elk", "Erie", "Fayette",
                      "Forest", "Franklin", "Fulton", "Greene", "Indiana", "Jefferson", "Lawrence", "Mercer", "Perry",
                      "Somerset", "Warren", "Washington"}
# Cities and towns -> county, for tagging stories that never name the county.
CITY_COUNTY = {
    "pittsburgh": "Allegheny", "monroeville": "Allegheny", "mckeesport": "Allegheny", "bethel park": "Allegheny",
    "cranberry township": "Butler", "wexford": "Allegheny", "robinson township": "Allegheny", "north shore": "Allegheny",
    "greensburg": "Westmoreland", "latrobe": "Westmoreland", "murrysville": "Westmoreland", "irwin": "Westmoreland",
    "canonsburg": "Washington", "southpointe": "Washington", "uniontown": "Fayette", "waynesburg": "Greene",
    "altoona": "Blair", "johnstown": "Cambria", "erie": "Erie", "meadville": "Crawford", "new castle": "Lawrence",
    "hermitage": "Mercer", "sharon": "Mercer", "grove city": "Mercer", "oil city": "Venango", "franklin pa": "Venango",
    "bradford pa": "McKean", "st. marys": "Elk", "dubois": "Clearfield", "state college": "Centre", "bellefonte": "Centre",
    "williamsport": "Lycoming", "lock haven": "Clinton", "chambersburg": "Franklin", "gettysburg": "Adams",
    "hanover pa": "York", "york": "York", "carlisle": "Cumberland", "mechanicsburg": "Cumberland", "harrisburg": "Dauphin",
    "hershey": "Dauphin", "lebanon": "Lebanon", "lancaster": "Lancaster", "reading": "Berks", "wyomissing": "Berks",
    "lehigh valley": "Lehigh", "allentown": "Lehigh", "bethlehem": "Northampton", "easton": "Northampton", "scranton": "Lackawanna",
    "wilkes-barre": "Luzerne", "hazleton": "Luzerne", "stroudsburg": "Monroe", "pottsville": "Schuylkill",
    "philadelphia": "Philadelphia", "king of prussia": "Montgomery", "norristown": "Montgomery", "doylestown": "Bucks",
    "west chester": "Chester", "exton": "Chester", "media pa": "Delaware", "sunbury": "Northumberland",
    "bloomsburg": "Columbia", "lewisburg": "Union", "selinsgrove": "Snyder", "huntingdon": "Huntingdon",
    "butler pa": "Butler", "beaver falls": "Beaver", "indiana pa": "Indiana", "kittanning": "Armstrong",
    "somerset pa": "Somerset", "bedford pa": "Bedford", "warren pa": "Warren", "clarion": "Clarion",
}
UNAMBIGUOUS_WEST = ["pittsburgh", "monroeville", "mckeesport", "cranberry township", "latrobe", "murrysville", "canonsburg",
                    "southpointe", "altoona", "meadville", "state college", "bellefonte", "chambersburg", "gettysburg",
                    "western pennsylvania", "western pa", "southwestern pennsylvania", "northwestern pennsylvania",
                    "central pennsylvania", "central pa", "allegheny county", "westmoreland county", "cambria county",
                    "blair county", "huntingdon county", "juniata county", "mifflin county", "clearfield county",
                    "mckean county", "venango county", "clarion county"]
EASTERN_PA_TERMS += [f"{c.lower()} county" for c in ALL_COUNTIES if f"{c.lower()} county" not in EASTERN_PA_TERMS]
EASTERN_PA_TERMS += [t for t in UNAMBIGUOUS_WEST + ["erie", "johnstown", "greensburg", "uniontown", "new castle", "hermitage",
                                                     "grove city", "oil city", "dubois", "carlisle", "mechanicsburg", "hershey"]
                     if t not in EASTERN_PA_TERMS]
PA_STRONG_SIGNALS |= set(UNAMBIGUOUS_WEST)
AMBIGUOUS_CITIES |= {f"{c.lower()} county" for c in AMBIGUOUS_COUNTIES} | {
    "erie", "johnstown", "greensburg", "uniontown", "new castle", "hermitage", "grove city", "oil city", "dubois",
    "carlisle", "mechanicsburg", "hershey"}
PA_STRONG_SIGNALS -= {f"{c.lower()} county" for c in AMBIGUOUS_COUNTIES}


def _town_index():
    """Town name -> county from our municipality lists, for tagging only (a story must already be Pennsylvania news).
    Uses names that belong to exactly one county and aren't common words ('Washington', 'Franklin', 'Union' are skipped)."""
    import glob, collections
    seen = collections.defaultdict(set)
    for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "registry", "*.json")):
        try:
            rows = json.load(open(f))
        except Exception:
            continue
        for r in rows if isinstance(rows, list) else []:
            n = re.sub(r"^(city|borough|township|town) of ", "", (r.get("name") or "").lower())
            n = re.sub(r" (township|borough|city|town)$", "", n).strip()
            c = (r.get("county") or "").split("/")[0].strip().title()
            if c == "Mckean":
                c = "McKean"
            if len(n) >= 6 and c in COUNTY_REGION:
                seen[n].add(c)
    common = {c.lower() for c in ALL_COUNTIES} | {"washington", "franklin", "jackson", "jefferson", "lincoln", "madison",
              "monroe", "union", "center", "centre", "springfield", "fairview", "summit", "liberty", "freedom", "independence",
              "lawrence", "clinton", "hamilton", "harrison", "milford", "salem", "dover", "chester", "media", "berlin",
              "hanover", "lebanon", "reading", "lancaster", "york", "easton", "warren", "erie", "beaver", "indiana", "butler"}
    return {n: next(iter(cs)) for n, cs in seen.items() if len(cs) == 1 and n not in common}


TOWNS = {}


PLACES = {}


def _places():
    if not PLACES:
        try:
            PLACES.update(json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "registry", "pa_places.json"))))
        except Exception:
            PLACES.update({"counties": {}, "towns": {}})
    return PLACES


def tag_place(article):
    """Counties, region and a map point for a story (NewsTracker filters and map). 'Statewide' when no county is named.
    The point is the center of the town the story names, else of its county; never a street address."""
    text = normalize_text((article.get("title") or "") + " " + (article.get("summary") or ""))
    other_state = any(m in text for m in OTHER_STATE_MARKERS) or any(m in text for m in (" n.j.", " nj ", "new jersey", " ohio", "n.y.", " md."))
    found, towns = [], []
    for c in ALL_COUNTIES:
        if _word_match(f"{c.lower()} county", text) and c not in found:
            if c in AMBIGUOUS_COUNTIES and other_state:
                continue
            if c == "Warren" and any(k in text for k in ("lehighvalleylive", "phillipsburg", "lehigh valley")):
                continue   # Warren County, N.J., across the river from Easton
            found.append(c)
    for city, c in CITY_COUNTY.items():
        if _word_match(city, text):
            if city == "new castle" and "new castle county" in text:
                continue   # Delaware
            if c not in found:
                found.append(c)
            towns.append((re.sub(r" (pa|township)$", "", city), c))
    if not TOWNS:
        TOWNS.update(_town_index())
    for town, c in TOWNS.items():
        if town not in text:
            continue
        if (" " in town and _word_match(town, text)) or _word_match(town + " township", text) or _word_match(town + " borough", text) \
                or _word_match(town + " twp", text):
            if found and c not in found:
                continue          # a same-named town in another county than the one the story names
            if c not in found:
                found.append(c)
            towns.append((town, c))
            if len(towns) >= 3:
                break
    article["counties"] = found[:4]
    regions = []
    for c in found:
        if COUNTY_REGION[c] not in regions:
            regions.append(COUNTY_REGION[c])
    article["regions"] = regions or ["Statewide"]
    pl = _places()
    pt = None
    for t, c in towns:
        pt = pl["towns"].get(f"{t}|{c}")
        if pt:
            article["place"] = t.title(); break
    if not pt and found:
        pt = pl["counties"].get(found[0])
        if pt:
            article["place"] = f"{found[0]} County"
    if pt:
        article["pt"] = pt
    else:
        article.pop("pt", None); article.pop("place", None)
    return article


# Statewide searches run in rotation (Google News limits how many searches we can make at once):
# each hourly run takes one slice; every county and outlet is covered every few hours.
EARLY = '("could be coming" OR "plans filed" OR "seeks approval" OR "eyes site" OR "proposed" OR "sketch plan" OR "wants to build" OR "plans call for")'
STATEWIDE_OUTLETS = ["post-gazette.com", "triblive.com", "bizjournals.com/pittsburgh", "nextpittsburgh.com", "wesa.fm",
                     "goerie.com", "altoonamirror.com", "tribdem.com", "butlereagle.com", "timesonline.com",
                     "observer-reporter.com", "heraldstandard.com", "indianagazette.com", "meadvilletribune.com",
                     "sharonherald.com", "ncnewsonline.com", "publicopiniononline.com", "gettysburgtimes.com",
                     "eveningsun.com", "centredaily.com", "statecollege.com", "pghcitypaper.com", "poconorecord.com",
                     "timesleader.com", "thetimes-tribune.com", "republicanherald.com",
                     # Dec 2026: Philadelphia, Pittsburgh and central PA depth (tested: each added new stories)
                     "phillyyimby.com", "bizjournals.com/philadelphia", "phillymag.com", "hiddencityphila.org", "6abc.com",
                     "nbcphiladelphia.com", "inquirer.com", "whyy.org", "pittsburghmagazine.com", "wpxi.com", "wtae.com",
                     "readingeagle.com", "pennlive.com", "lehighvalleylive.com", "lancasteronline.com", "erienewsnow.com",
                     "abc27.com", "wjactv.com", "wgal.com", "fox43.com", "wnep.com", "dailylocal.com", "timesherald.com",
                     "pottsmerc.com", "ydr.com", "delcotimes.com", "patch.com"]
# Most big-city stories never say "County": search the cities and business centers by name too.
CITY_SEARCH = ["Philadelphia", "Pittsburgh", "Harrisburg", "Scranton", "Wilkes-Barre", "Hazleton", "Reading", "Lancaster", "York",
               "Erie", "State College", "Altoona", "Johnstown", "Williamsport", "King of Prussia", "Exton", "West Chester",
               "Doylestown", "Norristown", "Stroudsburg", "Pottsville", "Chambersburg", "Gettysburg", "Cranberry Township",
               "Monroeville", "Greensburg", "Mechanicsburg", "Hershey", "Lebanon", "Butler", "Bensalem"]
CITY_DEV = '(developer OR "mixed-use" OR "plans filed" OR zoning OR "breaks ground" OR apartments OR warehouse OR "shopping center" OR "coming soon" OR "new location")'
ROTATING_QUERIES = (
    [f'("{c} County" PA) {EARLY}' for c in ALL_COUNTIES]
    + [f'"{c} County" PA (opens OR "new location" OR "now open" OR closes OR closing)' for c in ALL_COUNTIES]
    + [f'"{c} County" PA (zoning OR rezoning OR "land development" OR "planning commission" OR warehouse)' for c in ALL_COUNTIES]
    + [f'site:{o} (development OR developer OR zoning OR rezoning OR "planning commission" OR retail OR warehouse OR {EARLY[1:-1]})'
       for o in STATEWIDE_OUTLETS]
    + ['Pittsburgh (commercial real estate OR developer OR "mixed-use" OR warehouse OR "office building")',
       '"Western Pennsylvania" (development OR warehouse OR "data center" OR retail OR groundbreaking)',
       'Erie PA (development OR developer OR zoning OR retail OR warehouse)',
       '"Central Pennsylvania" (development OR warehouse OR retail OR groundbreaking)']
    + [f'"{c}" PA {CITY_DEV}' for c in CITY_SEARCH])
ROTATION_SLICES = 8


def rotating_queries(now=None):
    slot = int((now or time.time()) // 3600) % ROTATION_SLICES
    return ROTATING_QUERIES[slot::ROTATION_SLICES]

def article_score(title, summary):
    """Score article relevance. Returns (geo_hit, topic_score, matched_terms).

    Geography logic (v7):
    1. If any PA-strong-signal is in the article, it's PA-relevant. Keep.
    2. If only ambiguous cities (Reading, Lancaster, etc.) are mentioned AND
       another US state is also named, reject as out-of-state article.
    3. Otherwise apply normal Eastern PA geography matching.

    All geography matches use word boundaries (v8) to prevent false positives
    like 'chester county' matching inside 'westchester county'.
    """
    text = normalize_text(title + " " + summary)

    # Hard exclude
    if any(term in text for term in EXCLUDE_TERMS):
        return False, 0, []

    # State disambiguation — use word matching for accuracy
    has_pa_strong = any(_word_match(sig, text) for sig in PA_STRONG_SIGNALS)
    has_other_state = any(marker in text for marker in OTHER_STATE_MARKERS)

    # Check if only ambiguous geography terms matched (using word boundaries)
    matched_unambiguous = [t for t in EASTERN_PA_TERMS if t not in AMBIGUOUS_CITIES and _word_match(t, text)]
    matched_ambiguous = [t for t in EASTERN_PA_TERMS if t in AMBIGUOUS_CITIES and _word_match(t, text)]

    only_ambiguous_match = bool(matched_ambiguous) and not matched_unambiguous and not has_pa_strong

    # Reject if the article hits only ambiguous PA city names AND mentions another state
    if only_ambiguous_match and has_other_state:
        return False, 0, []

    # Also reject if the article has another state marker AND no strong PA signal at all
    # This catches NY/NJ/MA articles that happen to mention a non-ambiguous PA term incidentally
    if has_other_state and not has_pa_strong and not matched_unambiguous:
        return False, 0, []

    # Standard geography check
    geo_hit = bool(matched_unambiguous) or bool(matched_ambiguous) or has_pa_strong

    # Topic scoring (keywords still use substring match — they're not geography sensitive)
    topic_score = 0
    matched_terms = []
    for term, weight in CRE_TERMS.items():
        if term in text:
            topic_score += weight
            matched_terms.append(term)

    # Dec 2026: action phrases ("coming to", "shuts down", "opens") and everyday words ("building", "site",
    # "target") only count when the story also names something real-estate (a store, a warehouse, zoning,
    # a brand...). Without that anchor, "Rain coming to the Lehigh Valley" or "crash shuts down the Turnpike"
    # scored as real-estate news.
    if not any(t not in CONTEXT_ONLY_TERMS for t in matched_terms):
        topic_score = 0

    return geo_hit, topic_score, matched_terms[:8]


def clean_summary(html):
    """Strip HTML tags and clean whitespace from feed summary."""
    if not html:
        return ""
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:500]


def article_id(url, title):
    """Stable ID for deduplication."""
    base = (url or "") + "|" + (title or "")
    return hashlib.md5(base.encode("utf-8")).hexdigest()[:12]


def parse_entry(source_name, entry):
    """Normalize one feed entry."""
    title = entry.get("title", "").strip()
    link = entry.get("link", "").strip()
    summary = clean_summary(entry.get("summary", "") or entry.get("description", ""))

    # Try multiple date fields
    pub_raw = entry.get("published") or entry.get("updated") or entry.get("pubDate") or ""
    try:
        pub_dt = dateparser.parse(pub_raw) if pub_raw else None
        if pub_dt and pub_dt.tzinfo is None:
            pub_dt = pub_dt.replace(tzinfo=timezone.utc)
    except Exception:
        pub_dt = None

    src = entry.get("source") or {}
    outlet = urlparse(src.get("href", "")).netloc.replace("www.", "") if hasattr(src, "get") else ""

    # Domain for display
    domain = ""
    try:
        domain = urlparse(link).netloc.replace("www.", "")
    except Exception:
        pass

    return {
        "id": article_id(link, title),
        "title": title,
        "link": link,
        "summary": summary,
        "source": source_name,
        "domain": domain,
        "published": pub_dt.isoformat() if pub_dt else None,
        "published_ts": pub_dt.timestamp() if pub_dt else 0,
        "outlet": outlet,
    }


# Outlets on the BLOX publishing system: their site search returns each article's original publish date
BLOX_OUTLETS = {"wfmz.com", "lancasteronline.com", "cumberlink.com", "standardspeaker.com", "dailyitem.com"}
CHECK_DAYS = 45   # only recent Google items need checking (they're the ones that surface as new)


def _norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


DATE_CACHE = "data/news_dates.json"   # article id -> {"published", "link"} from the outlet's own search
CHECKS_PER_RUN = 8


def fix_google_dates(articles):
    """Google News sometimes dates an old story by its last update (a 2018 WFMZ article showed as Nov 12, 2026).
    For recent Google items from BLOX outlets, look the headline up in the outlet's own search feed once, remember
    the original date and real link, and apply it on every run. A few lookups per run: the outlets rate-limit search."""
    import os
    cache = json.load(open(DATE_CACHE)) if os.path.exists(DATE_CACHE) else {}
    now_ts = datetime.now(timezone.utc).timestamp()
    todo = [a for a in articles if a["source"].startswith("Google News") and a.get("outlet") in BLOX_OUTLETS
            and a["published_ts"] and now_ts - a["published_ts"] < CHECK_DAYS * 86400 and a["id"] not in cache]
    checked = 0
    if todo:
        time.sleep(60)   # let the outlets' rate limit reset after the feed fetches
    for a in todo[:CHECKS_PER_RUN]:
        headline = re.sub(r"\s+-\s+[^-]+$", "", a["title"])   # drop ' - WFMZ.com'
        url = f"https://www.{a['outlet']}/search/?f=rss&t=article&l=10&q={quote_plus(headline)}"
        time.sleep(6)
        try:
            r = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=TIMEOUT)
        except Exception:
            continue
        if r.status_code == 429:
            print("  outlet search rate-limited; the rest wait for the next run")
            break
        if r.status_code != 200:
            continue
        hit = {"published": None, "link": None}
        for e in feedparser.parse(r.content).entries:
            if _norm(e.get("title")) == _norm(headline):
                real = parse_entry(a["source"], e)
                hit = {"published": real["published"], "link": real["link"]}
                break
        cache[a["id"]] = hit
        checked += 1
    fixed = 0
    for a in articles:
        hit = cache.get(a["id"])
        if not hit:
            continue
        if hit.get("link"):
            a["link"] = hit["link"]
        if hit.get("published"):
            ts = dateparser.parse(hit["published"]).timestamp()
            if a["published_ts"] and abs(ts - a["published_ts"]) > 7 * 86400:
                a["published"], a["published_ts"] = hit["published"], ts
                fixed += 1
    os.makedirs(os.path.dirname(DATE_CACHE), exist_ok=True)
    json.dump(cache, open(DATE_CACHE, "w"), indent=0)
    print(f"Date check: {checked} looked up this run, {len(todo) - checked} waiting; {fixed} stories re-dated to their original date")


def run_scraper(max_workers=8):
    """Fetch all feeds in parallel, score, dedupe, return article list."""
    all_articles = {}
    feed_status = []

    # Build full task list: direct feeds + google news queries
    tasks = list(RSS_FEEDS)
    for q in GOOGLE_NEWS_QUERIES + rotating_queries():
        url = f"https://news.google.com/rss/search?q={quote_plus(q)}&hl=en-US&gl=US&ceid=US:en"
        tasks.append((f"Google News: {q[:60]}", url))

    print(f"Fetching {len(tasks)} feeds with {max_workers} workers...")

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(fetch_feed, name, url): name for name, url in tasks}
        for fut in as_completed(futures):
            name, entries, err = fut.result()
            feed_status.append({
                "source": name,
                "count": len(entries),
                "error": err,
            })
            if err:
                print(f"  ✗ {name}: {err}")
                continue
            print(f"  ✓ {name}: {len(entries)} entries")

            for entry in entries:
                art = parse_entry(name, entry)
                if not art["title"] or not art["link"]:
                    continue

                geo_hit, topic_score, matched = article_score(art["title"], art["summary"])

                # Keep only Eastern PA relevant AND topic-relevant articles
                if not geo_hit or topic_score < 3:
                    continue

                art["topic_score"] = topic_score
                art["matched_terms"] = matched

                # Dedupe by ID, keep highest score
                existing = all_articles.get(art["id"])
                if not existing or existing["topic_score"] < topic_score:
                    all_articles[art["id"]] = art

    # Sort by composite: recency + score
    articles = list(all_articles.values())
    fix_google_dates(articles)
    now_ts = datetime.now(timezone.utc).timestamp()

    def composite(a):
        age_days = max(0, (now_ts - a["published_ts"]) / 86400) if a["published_ts"] else 999
        recency = max(0, 30 - age_days) / 30  # 0..1, newer is better
        return a["topic_score"] * 2 + recency * 10

    for a in articles:
        a["rank_score"] = round(composite(a), 2)

    articles.sort(key=lambda a: a["rank_score"], reverse=True)

    return articles, feed_status


def keep_history(articles, path="articles.json"):
    """The tracker remembers: every article found on an earlier run stays, even after it drops out of the feeds
    and searches (Google only returns its current top results). New finds win over old copies of the same story."""
    try:
        old = json.load(open(path)).get("articles", [])
    except Exception:
        return articles
    norm = lambda a: re.sub(r"[^a-z0-9]+", " ", re.sub(r"\s+-\s+[^-]+$", "", (a.get("title") or "").lower())).strip()
    seen_ids = {a["id"] for a in articles}
    seen_titles = {norm(a) for a in articles}
    now_ts = datetime.now(timezone.utc).timestamp()
    kept = 0
    for a in old:
        if a.get("id") in seen_ids or norm(a) in seen_titles:
            continue
        geo, topic, _ = article_score(a.get("title") or "", a.get("summary") or "")
        if not geo or topic < 3:
            continue   # the same rule new stories get, so filters added later also clean what's already saved
        age_days = (now_ts - a["published_ts"]) / 86400 if a.get("published_ts") else 999
        a["rank_score"] = round(a.get("topic_score", 0) * 2 + max(0, 30 - age_days) / 30 * 10, 2)
        articles.append(a); seen_ids.add(a.get("id")); seen_titles.add(norm(a)); kept += 1
    articles.sort(key=lambda a: a.get("rank_score", 0), reverse=True)
    print(f"Kept {kept} articles from earlier runs that today's feeds no longer list")
    return articles


def main():
    start = time.time()
    articles, status = run_scraper()
    articles = keep_history(articles)
    articles = [tag_place(a) for a in articles]   # counties + region for the page filters (old stories too)
    elapsed = round(time.time() - start, 1)

    result = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed,
        "article_count": len(articles),
        "feed_status": status,
        "articles": articles,
    }

    with open("articles.json", "w") as f:
        json.dump(result, f, indent=2)

    print(f"\n✓ Saved {len(articles)} articles to articles.json ({elapsed}s)")
    print(f"  Top sources: {sorted(set(a['source'] for a in articles[:20]))[:5]}")


if __name__ == "__main__":
    main()
