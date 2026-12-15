"""Where things live, and the one coordinate system every distance is measured in."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
FIG = ROOT / "figures"
for p in (RAW, PROC, FIG):
    p.mkdir(parents=True, exist_ok=True)

# British National Grid: metres, so buffers and distances are honest. Reproject
# to WGS84 (EPSG:4326) only to draw web maps.
CRS = "EPSG:27700"

# Files the later notebooks read.
LSOA = PROC / "lsoa_2021_london.gpkg"          # LSOA polygons + MSOA and borough codes
MSOA = PROC / "msoa_2021_london.gpkg"
BOROUGH = PROC / "borough_london.gpkg"
CENSUS = PROC / "lsoa_census_2021.csv"          # population, tenure, ethnicity
SITES = PROC / "no2_sites_2022.gpkg"            # monitoring sites with 2022 annual mean NO2
LAEI_NO2 = PROC / "laei2022_no2_20m.tif"        # LAEI 2022 modelled annual mean NO2, 20 m grid
OA = PROC / "oa_2021_london.gpkg"                 # output areas (~125 households each) with household counts
ADDRESSES = PROC / "addresses_london.parquet"     # OS Open UPRN points in London, with OA/LSOA/MSOA and a household weight
EXPOSURE = PROC / "addresses_no2.parquet"        # NO2 at four scales for every address point
LSOA_NO2 = PROC / "lsoa_no2.csv"
MSOA_NO2 = PROC / "msoa_no2.csv"
