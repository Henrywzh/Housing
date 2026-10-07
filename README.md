# London housing — borough & submarket price / rent panel

Interactive choropleth of London house prices and private rents, plus a
flat-by-flat cut of new-build vs existing stock that the published indices
do not provide.

**Live map: [伦敦买房地图](https://claude.ai/artifact/GhEmFXcVDZMsKWysFjbvyq)** —
the Zone 1–4 station map (safety, price and amenities within an 800 m walk,
National Rail by operator, new-build schemes, shortlisted listings) and, under
the second tab, the borough price/rent history
([open on that tab](https://claude.ai/artifact/GhEmFXcVDZMsKWysFjbvyq#trend)).

## Data sources (all official, all full history)

| Source | Grain | From | Fetched by |
|---|---|---|---|
| HM Land Registry / ONS **UK House Price Index** | borough, monthly | 1995-01 | manual curl (see below) |
| ONS **Price Index of Private Rents** (PIPR) | borough, monthly | 2015-01 | manual curl |
| HM Land Registry **Price Paid Data** | every transaction, postcode | 1995-01 | `scripts/fetch_ppd.py` |
| ONS Open Geography borough & MSOA boundaries (BGC) | polygon | — | manual curl |
| **data.police.uk** street-level crime | any polygon | rolling 36 months | `scripts/fetch_crime.py` |
| **Census 2021 TS021** ethnic group (NOMIS) | MSOA | 2021 | manual curl |
| **ASHE** earnings, resident + workplace (NOMIS) | borough | 2010-2025 | manual curl |
| **ONS small-area income** | MSOA | FYE2023 | manual curl |

The UK HPI publishes a flat series and a new-build series but **never crosses
them**. Price Paid is the only source carrying property type, the new-build
flag and a full postcode on the same row, so the flat x new/existing cut and
the postcode-sector submarkets are both built from it.

## Two geographies, deliberately

Prices come from transactions, which carry a postcode, so the price submarkets
are built from **postcode sectors**. Crime, census and income are published on
**MSOAs**, so the social submarkets are built from those. The two definitions
cover nearly the same ground but are not identical, and the page says so rather
than pretending one is the other. Both live in `scripts/submarkets.py`.

MSOAs are named by the House of Commons Library naming project, which is why
`E02007083` can be called "Nine Elms" without anyone here inventing a boundary.

## Pipeline

```
scripts/fetch_ppd.py            # streams 5.5GB of PPD, keeps Greater London (~284MB)
scripts/build_ppd_aggregates.py # borough x quarter x seg x build; 10 submarkets
scripts/build_dataset.py        # merges HPI + PIPR + PPD -> data/processed/
scripts/fetch_crime.py          # crime by borough and submarket polygon
scripts/fetch_crime_lsoa.py     # crime at LSOA level inside the submarkets
scripts/build_social.py         # crime + ethnicity + earnings, borough & submarket
scripts/fetch_epc.py            # EPC certificates by postcode, three resumable stages
scripts/build_psf.py            # £/sqft by submarket, new vs existing
scripts/build_developments.py   # £/sqft by named development (street-defined)
scripts/build_site.py           # inlines the data into web/template.html
```

`build_site.py` fails the build if the UI declares a metric the payload does
not carry — the two drifted apart once and the map silently rendered blank.

## Monthly refresh

One command does it, and says what changed:

```bash
python3 scripts/update_monthly.py             # prices, rents, rates, radar, trend page
python3 scripts/update_monthly.py --devs      # + developers' listings and TfL times (slow)
python3 scripts/update_monthly.py --ppd       # + Price Paid and what is built on it
python3 scripts/update_monthly.py --if-new    # do nothing unless Land Registry has a new month
python3 scripts/update_monthly.py --dry-run   # list the steps
```

It downloads the newest Land Registry HPI and ONS rents file, refreshes the Bank of England, Nationwide
and HMRC series, rebuilds the borough panel, the price-trend page and the market radar, checks the outputs,
and copies the previous versions of the published files to `data/processed/prev/` so a bad month can be
rolled back. A failing step skips only what depends on it. Logs: `data/processed/logs/`.

To run it by itself, `scripts/com.housing.monthly.plist` starts `scripts/run_monthly.sh` every morning at
09:00; the script acts on the 4th (full refresh) and on the 17th-25th (only if a new HPI month is out), and
shows a notification. Install:

```bash
cp scripts/com.housing.monthly.plist ~/Library/LaunchAgents/
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.housing.monthly.plist
```

Remove with `launchctl bootout gui/$(id -u)/com.housing.monthly`. Republishing the Artifact is not automatic
(it needs a Claude session); the last lines of a run list the files that changed since the last publish, and
`update_monthly.py --mark-published` records that they went out.

## Caveats that matter

* PIPR rent is the **whole rented stock**, not new lettings, so it sits below
  Rightmove asking rents.
* Price Paid figures are **median achieved prices**, not mix-adjusted like the
  HPI. One tower of studios completing moves a borough's new-build median
  without anything repricing — always read the `n` column alongside.
* New-build registrations lag; the most recent two quarters are incomplete.
* £/sqft comes from joining EPC floor areas onto transactions
  (`scripts/fetch_epc.py` then `scripts/build_psf.py`). The match rate is 42.7%
  overall but **55.2% for new-build against 31.4% for existing**: a home that
  has never been sold or let since EPCs became compulsory in 2008 has no
  certificate. The resale side is therefore skewed toward recently traded
  stock, and that bias cannot be removed.
* Land Registry records a shared-ownership sale at the price paid for the
  **share**, not the value of the flat. In these regeneration areas that is
  enough to move a median into the wrong mode — Nine Elms one-beds split into
  17 sales at £226-326/sqft and 13 at £999-1,766/sqft. `build_psf.py` drops
  anything below half the local upper quartile (1,414 transactions) and prints
  what it removed per submarket.
* Crime locations are snapped to anonymised points: reliable over an area,
  meaningless for one street.
* Crime rates use resident population as the denominator. Areas with large
  daytime or visitor populations (City of London has 8,584 residents) score
  far higher than a resident's actual exposure. Burglary and vehicle crime are
  the categories whose victims really are residents.
* An LSOA recording zero crimes over twelve months is **unmapped, not safe**.
  data.police.uk snaps each crime to a pre-existing anonymised point tied to a
  named feature; a newly built block often has none inside it, so its crimes
  land on the nearest named thing outside. Verified: every zero-crime LSOA here
  has 1,000+ crimes within a mile. New-build crime reads low for this reason,
  and the older LSOA next door reads high. Published as unknown, never zero.
* There is **no official rent data below borough level**. PIPR measures the whole
  rented stock, including tenancies signed years ago, so it sits well below what
  a new tower asks today. A submarket yield built from borough rent over
  submarket price is not a real number; the page has a calculator for the rents
  you actually observe instead.
* Census 2021 is the newest sub-borough ethnicity data that exists; the next
  census is 2031. It also predates most of the new-build delivery in these
  submarkets, so the composition is stale exactly where it matters most.

## 买 vs 租 (rent versus buy)

`scripts/build_rentbuy.py` writes `web/data/rentbuy.json` (borough defaults, London flat price and rent history, the new-build resale discount measured from Price Paid repeat sales, current rates). `scripts/rentbuy_engine.js` is the monthly engine (also loaded by the page; test it with node), `scripts/rentbuy_page.py` writes `web/data/rentbuy.html`. `scripts/build_buildings.py` writes `web/data/buildings.json`: one row per newer building (a unit postcode with 15+ new-build flat sales since 2016) with its own resale record from Price Paid (liquidity, last-3-year resale prices, flats resold against what they first sold for, against the borough index, and the older flats of the same postcode sector); the buy-vs-rent page shows it as the 找楼盘 table, and `build_web_payload.py` merges it into `schemes.json` (field `bs`) so the map's 二手楼盘 layer can be coloured by recent resales, share resold at a loss, or return against the borough index, filtered by resales in 24 months, building age and budget, and the detail panel carries the building's own sales record. All run in the monthly update.

### Developments (map layer 二手楼盘)

A unit postcode with 15+ new-build flat sales since 2016 is a block, not a development. `scripts/build_projects.py` joins blocks within 180 m whose first new-build sales are within 3 years of each other into developments (Embassy Gardens is 35 blocks), and describes each from independent sources:

- **Storeys**: `scripts/fetch_osm_buildings.py` reads Geofabrik's Greater London OpenStreetMap extract (`data/raw/osm_buildings/`, downloaded when missing or 90 days old; needs `pip install osmium`) and keeps buildings with a levels/height tag, a name, or `building=apartments`; each block gets the tallest apartment or 4+ storey building within 70 m.
- **Developer and resident ratings**: `scripts/fetch_homeviews.py` lists every London development on HomeViews from its sitemap (pages cached, refetched after 45 days; 5 requests at a time with a pause) and reads developer, area, home count and the six sub-ratings; `scripts/geocode_homeviews.py` places them with Nominatim (1 request a second, cached in `data/raw/homeviews/geocode.json`); `build_projects.py` matches a HomeViews development to the nearest development (200 m, or 500 m when the names share a distinctive word). The matched name is shown in the panel so a wrong match is visible.
- **Developer kind**: housing associations (L&Q, Peabody, Notting Hill Genesis ...) and build-to-rent landlords are flagged so the map can leave them out.
- `scripts/build_buildings.py` then computes each development's resale record from Price Paid (12/24/36-month resales, resale prices, flats resold against what they first sold for, against the borough index) and writes `web/data/projects.json`; `build_web_payload.py` gives each block its project id and the biggest block of a project is the one dot the map draws.

The developers' own sites remain the source of *current* listings (`fetch_developers.py`). Most other builders' sitemaps are either unreachable or carry no London developments, so HomeViews is the list of finished developments.
