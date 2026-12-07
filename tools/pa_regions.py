"""Pennsylvania's 67 counties grouped into regions, plus the news outlets that cover each region.
Shared by the NewsTracker scraper and the news-to-project matching (tools/news_link.py)."""
REGIONS = {
    "Southeast": ["Philadelphia", "Bucks", "Montgomery", "Chester", "Delaware", "Berks"],
    "Lehigh Valley": ["Lehigh", "Northampton"],
    "Northeast": ["Carbon", "Monroe", "Pike", "Wayne", "Lackawanna", "Luzerne", "Wyoming", "Susquehanna", "Schuylkill"],
    "South Central": ["Lancaster", "York", "Adams", "Cumberland", "Dauphin", "Lebanon", "Perry", "Franklin", "Fulton", "Juniata", "Mifflin"],
    "North Central": ["Centre", "Clinton", "Lycoming", "Tioga", "Potter", "Bradford", "Sullivan", "Columbia", "Montour",
                      "Northumberland", "Snyder", "Union", "Cameron", "Clearfield"],
    "Southwest": ["Allegheny", "Westmoreland", "Washington", "Greene", "Fayette", "Beaver", "Butler", "Armstrong", "Indiana",
                  "Cambria", "Somerset", "Bedford", "Blair", "Huntingdon"],
    "Northwest": ["Erie", "Crawford", "Mercer", "Venango", "Warren", "Forest", "Clarion", "Jefferson", "Lawrence", "McKean", "Elk"],
}
COUNTY_REGION = {c: r for r, cs in REGIONS.items() for c in cs}

REGION_OUTLETS = {
    "Lehigh Valley": ["lehighvalleynews.com", "mcall.com", "lehighvalleylive.com", "wfmz.com", "lvb.com", "sauconsource.com"],
    "Southeast": ["inquirer.com", "bizjournals.com/philadelphia", "readingeagle.com", "pottsmerc.com", "dailylocal.com",
                  "timesherald.com", "buckscountycouriertimes.com"],
    "Northeast": ["timesleader.com", "citizensvoice.com", "thetimes-tribune.com", "poconorecord.com", "republicanherald.com",
                  "standardspeaker.com", "tnonline.com"],
    "South Central": ["pennlive.com", "lancasteronline.com", "ydr.com", "cumberlink.com", "cpbj.com", "publicopiniononline.com",
                      "eveningsun.com", "gettysburgtimes.com"],
    "North Central": ["centredaily.com", "statecollege.com", "sungazette.com", "lockhaven.com", "dailyitem.com"],
    "Southwest": ["post-gazette.com", "triblive.com", "bizjournals.com/pittsburgh", "nextpittsburgh.com", "wesa.fm",
                  "observer-reporter.com", "heraldstandard.com", "butlereagle.com", "altoonamirror.com", "tribdem.com"],
    "Northwest": ["goerie.com", "meadvilletribune.com", "sharonherald.com", "ncnewsonline.com", "timesonline.com"],
}
