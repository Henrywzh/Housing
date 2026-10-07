"""London developments from HomeViews (resident reviews) -> data/raw/homeviews/developments.json.

HomeViews lists residential developments by name with the developer, the borough and area, and what residents say about management, facilities and value.
It is the only open list of developments that includes the ones the developers' own sites have taken down. The site's sitemap (assets/sitemap.xml)
lists every development page; the ones whose slug ends in a London outcode are fetched, politely (one request every ~0.8 s, cached), and read.

Per development: name, outcode, developer, borough, area, number of homes where the description says, rating and the six sub-ratings, review count,
and the text of the first reviews (service charge and management complaints show up there).
"""
import argparse, gzip, html, json, pathlib, re, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
DIR = ROOT / "data" / "raw" / "homeviews"
OUT = DIR / "developments.json"
UA = "Mozilla/5.0 (Macintosh) housing-research (personal, low rate)"
LONDON_AREAS = {"e", "ec", "n", "nw", "se", "sw", "w", "wc", "br", "cr", "da", "en", "ha", "ig", "kt", "rm", "sm", "tw", "ub", "wd"}
SLUG = re.compile(r"-([a-z]{1,2})-?(\d{1,2}[a-z]?)$")


def get(url, tries=3):
    for a in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            if a == tries - 1:
                raise
            time.sleep(3 * (a + 1))


def london_slugs():
    sm = get("https://www.homeviews.com/sitemap/developments")
    out = []
    for u in re.findall(r"<loc>([^<]+)</loc>", sm):
        slug = u.rsplit("/", 1)[-1]
        m = SLUG.search(slug)
        if m and m.group(1) in LONDON_AREAS:
            out.append(slug)
    return out


def text_of(page):
    t = re.sub(r"<script.*?</script>", "", page, flags=re.S)
    t = re.sub(r"<style.*?</style>", "", t, flags=re.S)
    t = html.unescape(re.sub(r"\|+", "|", re.sub(r"<[^>]+>", "|", t)))
    return t


def parse(slug, page):
    t = text_of(page)
    m = SLUG.search(slug)
    out = {"slug": slug, "outcode": (m.group(1) + m.group(2)).upper()}
    h = re.search(r"\|HomeViews \| (.+?) Reviews\|", t)
    out["name"] = h.group(1).strip() if h else slug
    bc = re.search(r"\|Home\|1\|(.+?)\|\d\|" + re.escape(out["name"]) + r"\|\d\|Share", t)
    crumbs = [c for c in (bc.group(1).split("|") if bc else []) if not c.isdigit()]
    out["crumbs"] = crumbs
    dv = re.search(r"By \|([^|]+)\|", t)
    out["developer"] = dv.group(1).strip() if dv else None
    # the description is the sentence block after the "(N reviews)" or the rank line and before "Read more"
    d = re.search(r"(?:reviews\)\||in \|[^|]+\|View|\|Ranked[^|]*\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|)([^|]{60,2500}?)\|Read more", t)
    if not d:
        d = re.search(r"\|([^|]{80,2500}?)\|Read more", t)
    out["desc"] = d.group(1).strip() if d else None
    rt = re.search(r"This development is rated ([\d.]+) out of", t)
    out["rating"] = float(rt.group(1)) if rt else None
    rc = re.search(r"\|(\d+) total reviews", t)
    out["reviews"] = int(rc.group(1)) if rc else 0
    for k in ("Experience", "Value", "Location", "Facilities", "Management", "Design"):
        s = re.search(r"\|" + k + r"\|([\d.]+)\|", t)
        out[k.lower()] = float(s.group(1)) if s else None
    homes = None
    if out["desc"]:
        for pat in (r"(\d[\d,]*)\s+(?:[A-Za-z,\- ]{0,45}?)(?:homes|apartments|flats|units|properties|residences|dwellings)", r"collection of (\d[\d,]*)"):
            hm = re.search(pat, out["desc"], re.I)
            if hm:
                homes = int(hm.group(1).replace(",", ""))
                break
    out["homes"] = homes
    rv = re.findall(r"\|(Verified Resident|unverified|Unverified)[^|]*\|[^|]*\|[^|]*\|([A-Z][a-z]{2} \d{4})\|[^|]*\|[^|]*\|[^|]*\|[^|]*\|([^|]{30,1200})\|", t)
    out["review_text"] = [r[2] for r in rv[:5]]
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    DIR.mkdir(parents=True, exist_ok=True); (DIR / "pages").mkdir(exist_ok=True)
    slugs = london_slugs()
    if a.limit:
        slugs = slugs[:a.limit]
    print(len(slugs), "development pages with a London outcode", flush=True)
    from concurrent.futures import ThreadPoolExecutor
    # new pages, and pages older than 45 days (ratings move)
    stale = lambda f: not f.exists() or time.time() - f.stat().st_mtime > 45 * 86400
    todo = [x for x in slugs if a.refresh or stale(DIR / "pages" / (x + ".html.gz"))]
    print(len(todo), "to fetch (5 at a time)", flush=True)

    def one(x):
        try:
            page = get("https://www.homeviews.com/development/" + x)
            (DIR / "pages" / (x + ".html.gz")).write_bytes(gzip.compress(page.encode()))
        except Exception as e:
            print("  failed", x, e, flush=True)
        time.sleep(0.4)
    with ThreadPoolExecutor(5) as ex:
        for i, _ in enumerate(ex.map(one, todo)):
            if (i + 1) % 100 == 0:
                print(i + 1, "fetched", flush=True)
    res = []
    for x in slugs:
        f = DIR / "pages" / (x + ".html.gz")
        if f.exists():
            res.append(parse(x, gzip.decompress(f.read_bytes()).decode()))
    london = [r for r in res if any("London" in c for c in r["crumbs"])]
    OUT.write_text(json.dumps({"fetched": time.strftime("%Y-%m-%d"), "developments": london}, ensure_ascii=False))
    print(len(london), "London developments saved;", sum(1 for r in london if r["developer"]), "with developer;", sum(1 for r in london if r["homes"]), "with a home count;",
          sum(1 for r in london if r["rating"]), "rated")


if __name__ == "__main__":
    main()
