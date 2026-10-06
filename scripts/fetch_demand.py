"""Supply-and-demand inputs for the rent model (experiments_rent_panel.py). Run monthly; each file is re-read.

  lad_pop_mye.csv        Nomis NM_2002_1: mid-year population by borough, 2010-latest
  ashe_resident_all.csv  Nomis NM_30_1: median gross annual pay by borough of residence, 2010-latest
  lt122.ods              MHCLG Live Table 122: net additional dwellings by local authority (annual, to March)
  demand/myeb_*.xlsx     ONS mid-year estimates and components of change (births, deaths, internal and
                         international migration) for every local authority; the newest 'mid2011tomidYYYY' file
  demand/visa_monthly.ods Home Office monthly entry clearance visa applications (work, study, family), from 2022
  demand/moj/            Ministry of Justice mortgage and landlord possession statistics, by local authority, quarterly

The Home Office and MoJ publish under a dated address, so the newest is found by trying the last few months or
quarters, newest first. A source that cannot be found keeps the file already on disk and says so.
"""
import datetime as dt, io, json, pathlib, re, sys, urllib.request, zipfile
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
(RAW / "demand").mkdir(parents=True, exist_ok=True)
UA = {"User-Agent": "housing-research"}
CODES = ",".join(f"E0900{n:04d}" for n in range(1, 34))
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]


def get(url, tries=3):
    last = None
    for _ in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180).read()
        except Exception as e:
            last = e
    raise last


def nomis(dataset, extra, out):
    yrs = ",".join(str(y) for y in range(2010, dt.date.today().year + 1))
    url = f"https://www.nomisweb.co.uk/api/v01/dataset/{dataset}.data.csv?geography={CODES}&date={yrs}&{extra}&select=date_name,geography_code,geography_name,obs_value"
    d = pd.read_csv(io.BytesIO(get(url))).drop_duplicates(["DATE_NAME", "GEOGRAPHY_CODE"])    # Nomis maps a year it does not have to 'latest'
    if len(d) < 400:
        raise RuntimeError(f"{dataset}: only {len(d)} rows")
    d.to_csv(RAW / out, index=False)
    print(f"{out}: {len(d)} rows, years {d.DATE_NAME.min()}..{d.DATE_NAME.max()}")


def attachments(path):
    d = json.loads(get("https://www.gov.uk/api/content" + path))
    return [(a.get("title", ""), a.get("url", "")) for a in d.get("details", {}).get("attachments", [])]


def lt122():
    for t, u in attachments("/government/statistical-data-sets/live-tables-on-net-supply-of-housing"):
        if t.startswith("Table 122"):
            (RAW / "lt122.ods").write_bytes(get(u)); print("lt122.ods:", u.split("/")[-1]); return
    raise RuntimeError("Table 122 not on the gov.uk page")


def myeb():
    page = get("https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/bulletins/annualmidyearpopulationestimates/mid2024/relateddata").decode("utf8", "ignore")
    cur = get("https://www.ons.gov.uk/peoplepopulationandcommunity/populationandmigration/populationestimates/datasets/populationestimatesforukenglandandwalesscotlandandnorthernireland").decode("utf8", "ignore")
    links = re.findall(r'href="(/file\?uri=[^"]*mid2011tomid(\d{4})/myebtablesuk[^"]*\.xlsx)"', page + cur)
    if not links:
        raise RuntimeError("no MYEB workbook link")
    best = max(links, key=lambda l: int(l[1]))
    f = RAW / "demand" / f"myeb_2011_{best[1]}.xlsx"
    if not f.exists():
        f.write_bytes(get("https://www.ons.gov.uk" + best[0]))
    (RAW / "demand" / "myeb_2011_2025.xlsx").write_bytes(f.read_bytes()) if f.name != "myeb_2011_2025.xlsx" else None
    print("myeb:", f.name)


def newest(slug_fmt, ods_pred, tries=8, quarterly=False):
    today = dt.date.today()
    for k in range(tries):
        if quarterly:
            q0 = (today.month - 1) // 3 * 3 + 1 - 3 * k
            y, m = today.year + (q0 - 1) // 12, (q0 - 1) % 12 + 1
            slug = slug_fmt(y, m)
        else:
            m0 = today.month - 1 - k
            slug = slug_fmt(today.year + m0 // 12, m0 % 12 + 1)
        try:
            at = attachments(f"/government/statistics/{slug}")
        except Exception:
            continue
        hit = [u for t, u in at if ods_pred(t, u)]
        if hit:
            return slug, hit
    return None, []


def visa():
    slug, hit = newest(lambda y, m: f"monthly-entry-clearance-visa-applications-{MONTHS[m - 1]}-{y}", lambda t, u: u.endswith(".ods") and "data-tables" in u)
    if not hit:
        print("visa: not found, keeping the file on disk"); return
    (RAW / "demand" / "visa_monthly.ods").write_bytes(get(hit[0])); print("visa:", slug)


def moj():
    qn = {1: ("january", "march"), 4: ("april", "june"), 7: ("july", "september"), 10: ("october", "december")}
    slug, hit = newest(lambda y, m: f"mortgage-and-landlord-possession-statistics-{qn[m][0]}-to-{qn[m][1]}-{y}", lambda t, u: u.endswith("Main_CSVs.zip") or "Main_CSV" in u, quarterly=True)
    if not hit:
        print("moj: not found, keeping the files on disk"); return
    z = zipfile.ZipFile(io.BytesIO(get(hit[0])))
    z.extractall(RAW / "demand" / "moj"); print("moj:", slug)


def main():
    for name, fn in (("population", lambda: nomis("NM_2002_1", "gender=0&c_age=200&measures=20100", "lad_pop_mye.csv")),
                     ("pay", lambda: nomis("NM_30_1", "sex=8&item=2&pay=7&measures=20100", "ashe_resident_all.csv")),
                     ("lt122", lt122), ("myeb", myeb), ("visa", visa), ("moj", moj)):
        try:
            fn()
        except Exception as e:
            print(f"! {name}: {e} (keeping what is on disk)")


if __name__ == "__main__":
    main()
