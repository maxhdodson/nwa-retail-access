# Grocery & Retail Access in Northwest Arkansas

A spatial analysis of how far people in Benton and Washington counties live from a full grocery store, which neighborhoods are "low access" under the USDA's food-access definitions, and where a new store would reach the most underserved residents. Python and GeoPandas do the analysis, Leaflet shows the interactive map, and every layer exports to GeoPackage and shapefile for ArcGIS Pro.

**Interactive map:** [`docs/index.html`](docs/index.html) (hosted on GitHub Pages once published)

![Interactive map](docs/webmap-preview.jpg)

> All data here is real and public: U.S. Census Bureau and OpenStreetMap. Nothing is simulated. Every number below comes out of [`outputs/summary.json`](outputs/summary.json), which the pipeline regenerates.

## The question

Northwest Arkansas is one of the fastest-growing regions in the country, and it is home to Walmart and to the suppliers that sell through it. Two questions matter to a city planner and to a retail real-estate team alike:

1. **Who is underserved?** Which neighborhoods are far from a full grocery store, and do the people there have a car?
2. **Where should the next store go?** If you could add one store, or ten, where would each one reach the most people who don't have good access today?

## Key findings

**1. About 1 in 4 residents lives beyond the USDA distance cutoff.**
The pipeline found 81 full grocery stores in OpenStreetMap: 70 inside the two counties and 11 just across the line. Half of all residents live within 1.2 miles (straight line) of one. But **154,627 residents (28%)** live farther than the USDA cutoff: more than 1 mile from a store in urban tracts, more than 10 miles in rural ones. By the USDA test (at least 500 people, or a third of the tract, beyond the cutoff), **45 of the 111 census tracts are low access**: 26 in Benton County and 19 in Washington County.

**2. Low access in Northwest Arkansas mostly comes from growth.**
All 45 low-access tracts are urban. No one in the two counties lives more than 10 miles from a store (the farthest block group is 9.7 miles away), so no rural tract fails. The low-access tracts cluster where the region has grown fastest: Springdale (11 tracts), Fayetteville (8), Rogers (7), Bella Vista (6) and Bentonville (4). Most are not poor neighborhoods. Their poverty rate (10.1%) is just under the two-county rate (10.7%), and slightly fewer of their households lack a car (3.1% vs. 3.4%).

**3. Ten tracts are both low access and low income (46,414 residents).**
These are the neighborhoods where distance hurts most. Five are in Springdale, three in Fayetteville, one in Rogers and one in Siloam Springs. They are hatched on [map 2](maps/02_low_access_no_vehicle.png). Low income uses the USDA test: a poverty rate of at least 20%, or median family income at or below 80% of the Arkansas or metro-area median. The three Fayetteville tracts all lie within 2 miles of the University of Arkansas campus, where student households probably raise the measured poverty rate.

**4. Most households without a car live more than half a mile from a store.**
**5,700 of the 7,074 households with no vehicle (81%)** live more than half a mile from a full grocery store. Sixteen tracts meet the USDA vehicle flag (100 or more such households beyond half a mile). ACS margins of error are wide for counts this small, though: in **14 of those 16 tracts the margin of error dips below 100**. Only two tracts, both in Bentonville, clear the bar with confidence. Map 2 draws the uncertain ones as hollow squares, so readers don't take a survey estimate as exact.

**5. Ten candidate sites would bring 76,477 underserved residents within reach of a store.**

| Rank | Area | New residents reached | Households with no car | Residents below poverty | Nearest existing store today |
|---:|---|---:|---:|---:|---:|
| 1 | Bentonville (west) | 12,718 | 137 | 434 | 1.8 mi |
| 2 | Rogers (southwest) | 11,976 | 26 | 232 | 1.2 mi |
| 3 | Springdale | 8,243 | 123 | 1,246 | 1.6 mi |
| 4 | Springdale | 7,566 | 107 | 1,694 | 1.7 mi |
| 5 | Springdale | 6,160 | 85 | 1,205 | 0.9 mi |
| 6 | Rogers | 6,720 | 60 | 681 | 1.1 mi |
| 7 | Rogers | 6,168 | 111 | 772 | 1.2 mi |
| 8 | Rogers (west) | 5,651 | 56 | 193 | 1.8 mi |
| 9 | Fayetteville (west) | 5,669 | 45 | 61 | 1.4 mi |
| 10 | Bella Vista | 5,606 | 0 | 172 | 2.0 mi |

Each site counts only the people that no higher-ranked site already reaches, so the ten add up without double counting. That's also why a lower rank can show slightly more residents than the rank above it: ranks follow the need score, which gives extra weight to households without a car.

The three Springdale sites (3 to 5) have the strongest community-need case: together they reach 4,145 residents below the poverty line and 315 households without a car. Sites 1 and 2 have the strongest volume case: fast-growing areas of west Bentonville and southwest Rogers where about 12,000 people each live more than a mile from a store. "Nearest existing store" is measured from the site itself. A site can sit close to a store and still reach people beyond that store's 1-mile range. Full table: [`outputs/candidate_sites.csv`](outputs/candidate_sites.csv).

**The ranking holds when the weights change.** Scoring on population alone, with no extra weight for poverty or car-free households, picks the same 10 locations.

**6. Counting people instead of tract centers matters.**
A simpler shortcut, which flags a tract when its population-weighted center is past the cutoff, finds only 26 low-access tracts. Counting people in each tract's block groups, as the USDA does, finds 45. Many tracts have a well-served core and an underserved edge.

## Maps

| | |
|---|---|
| [![Distance](maps/01_distance_to_grocery.png)](maps/01_distance_to_grocery.png) | [![Low access](maps/02_low_access_no_vehicle.png)](maps/02_low_access_no_vehicle.png) |
| **1. Distance to the nearest store** by tract, with low-access tracts outlined | **2. Low access, low income** and the vehicle flag |
| [![Sites](maps/03_candidate_sites.png)](maps/03_candidate_sites.png) | |
| **3. Top 10 candidate sites** with 1-mile reach | |

The print maps are 11 × 8.5 in at 300 dpi, in NAD83 / Arkansas North (EPSG:3433), the state plane system local governments here use. Each one has a legend, north arrow, scale bar, locator inset and a source note.

## Method

```
Census ACS 2020-2024 (population, income, poverty, vehicles + margins of error) ─┐
TIGER/Line 2024 tracts + block groups                                             ├─> areas with demographics
2020 Census centers of population (population-weighted centroids)                 ─┘        │
2020 Census urban areas ──> urban / rural (USDA rule) ───────────────────────────────────────┤
OpenStreetMap stores ──> clean to full grocery, de-duplicate ────────────────────────────────┤
                                                                                             v
                      straight-line distance, weighted centroid -> nearest store (miles)
                                                                                             v
     USDA tests: low access (500 people / 33% beyond cutoff), low income, vehicle flag (+ margin-of-error check)
                                                                                             v
                      site selection on a half-mile grid (greedy maximal covering)
                                                                                             v
          static PNG maps · Leaflet web map · GeoPackage / shapefiles · CSV · summary.json
```

1. **Where people live.** Distances start from *population-weighted* centroids, which the Census Bureau publishes from 2020 block populations. They are not the polygons' geographic centers, which in a large suburban tract can fall in an empty field.
2. **Urban or rural** (USDA, 2025 method): a tract is urban if its population-weighted centroid falls inside a 2020 Census urban area. Its block groups use the tract's cutoff: 1 mile if urban, 10 miles if rural.
3. **What counts as a full grocery store.** From OpenStreetMap:
   - **Included:** every store tagged `shop=supermarket` (Walmart Supercenters and Neighborhood Markets, Harps, ALDI, Whole Foods and others), the Sam's Club warehouse clubs, and Target. Target is the project's own choice: it's a general-merchandise store with a grocery section.
   - **Left out:** specialty shops, other department stores and industrial wholesalers.
   - **Duplicates:** a store mapped twice (a point plus a building outline, a shopping center tagged as a supermarket, or two addresses on one storefront) is merged when the two records sit within 250 feet, or within 700 feet if they share a name. Three duplicates were removed. Their IDs are in `summary.json`.
   - **Search area:** a ~10-mile buffer around the counties, so a store just over the county line still counts as nearest.
4. **Distance.** Straight-line miles in the state plane projection. The USDA atlas also uses straight-line distance.
5. **Low access** (USDA): at least 500 people, or at least 33% of the tract, live beyond the cutoff. People are counted with the 302 block groups, the finest level that has ACS data.
6. **Low income** (USDA): a poverty rate of at least 20%, or median family income at or below 80% of the Arkansas median ($76,968) or of the Fayetteville-Springdale-Rogers metro median ($99,115).
7. **Vehicle flag** (USDA): at least 100 households without a vehicle live more than half a mile from a store. The margin of error for that count combines the block-group margins (root of the sum of squares). A flag counts as *uncertain* when its 90% interval dips below 100.
8. **Site selection.**
   - **Candidates:** 7,341 points on a half-mile grid covering both counties.
   - **Score:** each candidate scores the block groups now beyond the cutoff that it would bring within reach. A resident counts 1 point, a resident below poverty 1 more, and a household with no vehicle 2 more.
   - **Selection:** pick the best site, remove the people it reaches, and repeat ten times.

   This is the greedy approach to the *maximal covering location problem*, a standard method for siting retail stores and public facilities.

## Limits

- **OpenStreetMap is volunteer-mapped and may be incomplete.** It covers the big chains here well, but a missing store would make a nearby area look worse than it is. The store list was not checked in full against company store locators. An independent QA pass spot-checked 10 stores against public listings: none were wrong, and two could not be confirmed. Before acting on a candidate site, check it against current store locators or a commercial point-of-interest dataset. The store data is a snapshot from the download date in `data/raw/MANIFEST.json`.
- **Straight-line distance, not drive or walk time.** Beaver Lake, rivers and highways without crossings make some real trips longer. A road-network version (OSMnx or ArcGIS Network Analyst) is the natural next step.
- **One point per block group.** Everyone in a block group is treated as living at its population-weighted centroid. USDA works from a half-kilometer grid, so its counts will differ somewhat.
- **ACS figures are 5-year survey estimates with margins of error.** The vehicle flag shows how much that matters. The centroids come from the 2020 Census, so they predate some newer subdivisions.
- **Poverty near campus.** College students count in ACS poverty figures, so low-income flags near the University of Arkansas may overstate need.
- **The site score is a screening tool, not a business case.** It ignores land cost, zoning, competition, traffic counts and spending power.
- **USDA cross-check not run.** The USDA Food Access Research Atlas blocks scripted downloads. The comparison code is in `analysis.usda_check()` and runs automatically if the file is saved by hand to `data/raw/usda/food_access_research_atlas_2019.zip`. It uses 2010 tract boundaries, so the comparison is at county level.

## Quality checks

`tests/test_reconciliation.py` has 14 tests, and the pipeline runs them every time. They confirm that:

- **Population:** tract and block-group populations add up **exactly** to the ACS county totals (Benton 303,632; Washington 256,765), and so do households without a vehicle.
- **Tracts:** the number of tracts matches TIGER, and every tract has a valid geometry and a distance.
- **Stores:** the counts reconcile from raw OSM features to cleaned stores, by type and by county, and no two stores are closer than 250 feet.
- **USDA tests:** the low-access, low-income and vehicle flags are recomputed independently from the block-group layer and match. The state and metro medians come from the ACS file, not typed-in values.
- **Distances:** projected distances agree with an independent haversine calculation (within 0.3%).
- **Candidate sites:** they are ranked, their scores never increase, they don't double count people, and all of them fall inside the study area.

## Outputs

| Path | What |
|---|---|
| `docs/index.html` | Interactive Leaflet map with a findings table (GitHub Pages ready) |
| `maps/*.png` | Three print-quality static maps (300 dpi) |
| `outputs/nwa_retail_access.gpkg` | All layers in one GeoPackage, for ArcGIS Pro or QGIS |
| `outputs/shapefiles/` | The same layers as shapefiles (field names cut to 10 characters) |
| `outputs/*.csv` | Tract results, candidate sites, store list |
| `outputs/summary.json` | Every headline number in this README |
| [`ARCGIS_STEPS.md`](ARCGIS_STEPS.md) | How to rebuild this in ArcGIS Pro and publish to ArcGIS Online |

## Run it

Requires Python 3.12. No API keys or accounts.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python run_all.py            # download (cached) -> analysis -> maps -> web map -> tests
.venv\Scripts\python run_all.py --refresh  # re-download everything, including fresh OSM data
```

To view the web map locally, run `.venv\Scripts\python -m http.server 8000 --directory docs` and open http://localhost:8000.

## Data sources

All sources were downloaded on 2026-12-11. Exact URLs are in [`data/raw/MANIFEST.json`](data/raw/MANIFEST.json).

- U.S. Census Bureau, **American Community Survey 2020-2024 5-year estimates**: tables B01003 (population), B19013 (median household income), B19113 (median family income), C17002 (income to poverty ratio) and B25044 (vehicles available), with their margins of error. From the keyless table-based summary files, filtered to the two counties plus the Arkansas and metro-area rows.
- U.S. Census Bureau, **TIGER/Line 2024**: census tracts, block groups, places, primary and secondary roads, and area water. Also **2020 urban areas**.
- U.S. Census Bureau, **2020 Centers of Population** by tract and block group.
- **OpenStreetMap** contributors, via the Overpass API (one query). © OpenStreetMap contributors, available under the [ODbL](https://www.openstreetmap.org/copyright).
- Definitions: USDA Economic Research Service, Food Access Research Atlas documentation (renamed the Large Retailer and SNAP Retailer Access Maps in 2026).

Web map basemap: © OpenStreetMap contributors, standard tiles, shown in grayscale.
