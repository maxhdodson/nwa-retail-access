# Where should the next grocery store go in Northwest Arkansas?

Market potential, competition, buildable land, and who each site would serve. A site-selection screen for a new full grocery store in Benton and Washington counties, the way a retailer's real-estate team would run it on public data: ten candidate sites ranked by **spending captured** (the part of area residents' food-at-home spending that a Huff store-choice model assigns to a new store, a year; an estimate of residents' spending, not money a store would take in), growth and competition, with commercially zoned land shortlisted near the leaders, plus how far people live from a store today and which neighborhoods are "low access" under the USDA's definitions. Python and GeoPandas do the analysis, Leaflet shows the interactive map, and every layer exports to GeoPackage and shapefile for ArcGIS Pro.

> **In short:** on market potential, 4 sites lead (#1 Bentonville, #9 Fayetteville, #3 Springdale, #5 Springdale), with estimated ranges of $15–21 million a year of spending captured (the ranges overlap, so sites in a tier can't be told apart). Near the leaders, a parcel screen finds commercially zoned land of 2.5+ acres on 20,000-vehicle roads at two of the four. On community reach, 154,627 people in Benton and Washington counties (27.6%) live farther from a full grocery store than the USDA cutoff, and 300,578 (53.6%) do when distance is measured along roads. The gap is not where people expect it: it sits in fast-growing suburban edges, not in poor or rural areas. Ten well-placed stores would bring 76,477 of those residents within a mile, and the need is sharpest in five Springdale tracts that are both low access and low income.
>
> [Interactive map, 2D and 3D](https://maxhdodson.github.io/nwa-retail-access/) · [Open in 3D](https://maxhdodson.github.io/nwa-retail-access/?view=3d) · [Method](#method) · [Limits](#limits)

**Interactive map:** [https://maxhdodson.github.io/nwa-retail-access/](https://maxhdodson.github.io/nwa-retail-access/), one page with a 2D | 3D switch on the map; [`?view=3d`](https://maxhdodson.github.io/nwa-retail-access/?view=3d) opens it in 3D, and the old `/3d/` address redirects there (source: [`docs/index.html`](docs/index.html), [`docs/3d/`](docs/3d/))

![Interactive map](docs/webmap-preview.jpg)

> All data here is real and public: U.S. Census Bureau and OpenStreetMap. Nothing is simulated. Every number below comes out of [`outputs/summary.json`](outputs/summary.json), which the pipeline regenerates.

## The question

Northwest Arkansas is one of the fastest-growing regions in the country, and it is home to Walmart and to the suppliers that sell through it. Two questions matter to a city planner and to a retail real-estate team alike:

1. **Who is underserved?** Which neighborhoods are far from a full grocery store, and do the people there have a car?
2. **Where should the next store go?** If you could add one store, or ten, where would each one reach the most people who don't have good access today?

## Key findings

**1. About 1 in 4 residents lives beyond the USDA distance cutoff.**
The pipeline found 81 full grocery stores in OpenStreetMap: 70 inside the two counties and 11 just across the line. Half of all residents live within 1.2 miles (straight line) of one. But **154,627 residents (27.6%)** live farther than the USDA cutoff: more than 1 mile from a store in urban tracts, more than 10 miles in rural ones. By the USDA test (at least 500 people, or a third of the tract, beyond the cutoff), **45 of 111 census tracts are low access**: 26 in Benton County and 19 in Washington County.

**2. Low access in Northwest Arkansas mostly comes from growth.**
All 45 low-access tracts are urban. No one in the two counties lives more than 10 miles from a store (the farthest block group is 9.7 miles away), so no rural tract fails. The low-access tracts cluster where the region has grown fastest. Counting each tract by the city that contains its population-weighted centroid: Springdale 11, Fayetteville 8, Rogers 6, Bella Vista 6 and Bentonville 4. Most are not poor neighborhoods. Their poverty rate (10.1%) is just under the two-county rate (10.7%), and slightly fewer of their households lack a car (3.1% vs. 3.4%).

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
A simpler shortcut, which flags a tract when its population-weighted center is past the cutoff, finds only 26 low-access tracts. Counting people in each tract's block groups, as the USDA does, finds 45. Many tracts have a well-served core and an underserved edge. This is the modifiable areal unit problem in practice: the answer depends on the unit you count with.

**7. On real roads, the gap is wider.**
Over the OpenStreetMap road network, the trip to the nearest store is a median 1.52 times the straight-line distance; lakes, creeks and cul-de-sac subdivisions add detours. Measured the same way as Boscoe et al. (2012), a regression slope over tract centroids, the ratio here is 1.52, against about 1.42 for trips to the nearest hospital nationwide. Applying the same USDA rules to driving distance makes 72 tracts low access instead of 45 and puts 300,578 people (53.6%) beyond the cutoff. All 45 straight-line tracts stay low access; 27 more join them. The USDA itself uses straight-line distance, so this project reports that as the headline and keeps driving distance as the reality check.

**8. Weighting for need changes the order, not the places.**
Scoring sites by population alone picks the same 10 locations as the need-weighted score (4 of the top 5 are the same, and 5 sites change rank). The reason is in the data: people beyond the cutoff here are no poorer than the region (8.6% below poverty vs. 10.7% overall), so need weights have little to push on. The equity case for a site rests on a few specific tracts (findings 3 and 4), not on the low-access population as a whole.

**9. A new store would draw from many stores, nearby Walmarts most of all.**
An uncalibrated Huff gravity model puts the top three sites at roughly 7,400 to 11,200 resident-equivalents of grocery trips each, about 1.3% to 2% of the region's. The largest single sources are nearby Walmart Supercenters and Neighborhood Markets in the same city, but the draw is spread across many stores (site 1's top three sources supply about a fifth of its trips). The model's higher attractiveness for Supercenters drives part of that. For Walmart, the overlap is cannibalization; for a competitor, it's the opening. These figures show direction, not a forecast of what any store would take in.


**10. On market potential, the same sites rank differently.**
A second lens scores the same 10 sites the way a retail site team would screen them: spending captured (estimate), growth, and whose shoppers a new store would draw. Every figure is a directional estimate. Sites #1 (Bentonville) and #9 (Fayetteville) reach the most residents' food-at-home spending, an estimated $15–21 million a year each, but the ranges overlap, so the order is best read as tiers: Tier A is #1, #9, #3 and #5; Tier B is #6, #8, #4 and #2; Tier C is #7; Tier D is #10. In market order, a site joins the current tier while the top of its spending range reaches the tier leader's midpoint; otherwise it starts a new one. Sites in the same tier can't be told apart. The two rankings agree only loosely (Spearman rank correlation 0.37, 10 sites): need is greatest where people are far from stores, and spending is greatest where many households live close together. Three sites are above the median on both: #1 (Bentonville), #3 (Springdale), #6 (Rogers). The two counties grew 14% from April 2020 to July 2025 (Census estimates: Benton +17%, Washington +10%). On the map, switch the panel from **Access** to **Market potential**.

**Candidate parcels.** For the five market leaders (Tier A plus #6, strong on both), a parcel screen asks what land a site team could look at within a mile: commercially zoned, at least 2.5 acres alone or with adjacent parcels, and within 500 ft of a road carrying 20,000+ vehicles a day. Only #3 (Springdale, on AR 265) and #5 (Springdale, on Elm Springs Rd) have parcels that pass, 15 and 21 of them; the panel lists the top 10 for each. #1, #6 and #9 have none: the busiest road within reach of each carries about 12,000, 13,000 and 18,000 vehicles a day. The sites that need a store most are, almost by construction, off the busy corridors where stores already are. For those three the panel lists up to 5 lower-traffic options instead, parcels that pass every other screen, kept apart from the passing list because a smaller-format grocer may accept less traffic but the store then leans harder on nearby households. Land is described by the assessor's appraised land value, not a price; a shortlisted parcel is not necessarily for sale or suitable.

**Where grocers are already building.** Since 2024, 5 new grocery store projects with a known location have been announced or approved in the two counties, found in city planning decisions and local news ([`grocery_pipeline.csv`](data/raw/pipeline/grocery_pipeline.csv), with a source link and date for each). **3 of 5** sit within 2 miles (straight line) of one of our candidate sites, and all 3 have planning approval: a reported ~50,000 sq ft grocery in Fayetteville 1.4 mi from #3 (rezoning approved by the planning commission in January 2026; the council vote is unconfirmed), a neighborhood grocery in Cave Springs 1.6 mi from #8 (approved September 2026) and one in Lowell 1.9 mi from #2 (approved March 2026). The other two are farther out: a supercenter in Centerton 2.7 mi from #1 (approved, construction start extended to 2028) and one in Pea Ridge 4.3 mi from #10 (announced, no approval found). Four of the five are Walmart Inc. projects and the fifth is reported as one, which fits finding 9. Five projects is a small sample, and our sites were chosen to reach people far from today's stores, so a project near one is consistent with the method, not proof of it. **Sensitivity run:** counting the 4 projects with planning approval (Centerton, Lowell, Cave Springs, Fayetteville) as open stores and rerunning the whole analysis changes none of the results. 154,627 residents stay beyond the USDA cutoff, 45 tracts stay low access, and the same 10 sites come out in the same order, still reaching 76,477 residents. No block group beyond the cutoff today lies within its cutoff of an approved project. The projects would bring a nearer store (by up to 1.8 miles) to 30,321 residents in 11 block groups: 16,487 already within the cutoff, and 13,834 in 4 block groups who come nearer but stay beyond it. So in this region the approved projects mostly shorten trips for people near today's stores and don't close any of the gaps the candidate sites target. The main results are unchanged; this run is reported separately (`summary.json`, `pipeline.sensitivity`). The map's **Grocery pipeline** layer shows each project by status, plus a 38.7-acre Walmart Inc. land purchase near Centerton with no announced plan (not counted). Two recently opened stores are already in the OpenStreetMap store list and the results: a natural and organic supermarket in Rogers (February 2026) and a discount grocer in Springdale (reported December 2023, date unconfirmed; shown for context). One more project, a specialty grocer and restaurant proposed in Bentonville (permit outcome unconfirmed), couldn't be placed on a map and is listed only in the data file.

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

   This is a need-weighted greedy heuristic for the *maximal covering location problem* (MCLP; Church & ReVelle 1974), a standard operations-research method for siting stores and public facilities. Greedy picks are fast and easy to explain but are not guaranteed optimal; an exact solver (e.g. PySAL `spopt`) is the natural cross-check.
9. **Huff gravity check (top 3 sites).** Distance alone says who a site *could* reach; Huff's (1963) model estimates who would actually shop there. Each block group splits its trips across all stores in proportion to attractiveness × distance^−β. Attractiveness is set by store type because OSM has no floor area: Walmart Supercenter 2, warehouse club 1.5, supermarket and the new site 1, Target 0.5. β is 1.5 and 2.0, a common range in retail studies. Nothing is calibrated to store visit counts.
10. **Market lens** (`src/market.py`, method brief by the project's research lane).
    - **Trade areas:** one shortest-path search per site and per existing store over the OSM drive network gives drive miles to every block group. Rings of 3 and 5 drive miles are the broker-sheet view (an assumption for a suburban grocery store).
    - **Spending:** each block group's households by income bracket (ACS B19001) times BLS Consumer Expenditure Survey 2025 food-at-home means by income ([Table 1203](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/cu-income-before-taxes-2025.xlsx)) is the high end; scaling to the South-region mean ([Table 1800](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/cu-region-1-year-average-2025.xlsx), $5,280 vs $6,491) is the low end. A site's figure, **spending captured**, is the Huff-weighted sum over every block group in the two counties (no cutoff radius; distance decay makes it mostly nearby), given as a range over both ends and β 1.5 and 2.0, rounded to two significant figures.
    - **Growth:** ACS 2015–19 vs 2020–24, which don't overlap ([Census guidance](https://www.census.gov/programs-surveys/acs/guidance/comparing-acs-data.html)). 2010 tracts are moved onto 2020 tracts with the Census relationship file by land-area share; the total is preserved (498,048 people). County growth uses the Census Vintage 2025 estimates.
    - **Whose shoppers:** the Huff draw from each existing store, grouped by parent company from OSM brand tags. The operator is unknown, so the card shows it as scenarios: if a chain already here ran the site, its share would come from its own stores.
    - **Cannibalization** (method reviewed by the research lane): for each site and each scenario operator (Walmart Inc., the largest parent with 33 stores in OSM; Harps; ALDI), the share of the site's spending captured that the Huff model moves from that operator's own stores, the share from other operators' stores, and the spending drawn from other operators' stores in dollars. The new store is assumed to be a supermarket-size format (Huff weight 1.0), not a supercenter. Walmart Inc.'s 3 membership warehouse clubs are counted in neither column, because a club losing trips to a supermarket is a different kind of transfer. Each figure is a range over β 1.5/2.0 × both spending levels. The model is closed: each block group's spending is fixed, so the transfers add up exactly to the spending captured, and there is no "new demand" share. Results: 42–51% from Walmart Inc.'s own stores if it ran a site, 13–27% for Harps (19 stores, counting 7 tagged only by name), 5–13% for ALDI. Sensitivity: as a supercenter (weight 2), Walmart Inc.'s own-store share moves by at most 0.4 points. The dollar figure is residents' spending shifted, not money a store would take in, and it is never added across sites because trade areas overlap. As context (not additive), 33–70% of each site's spending captured comes from residents beyond the USDA cutoff today.
    - **Ranking:** the midpoint of spending captured at β 1.5; ties go to growth, then to the smaller single-chain share. Retail site teams typically define a trade area, estimate the spending inside it, model how shoppers split between stores ([Huff 1963](https://econpapers.repec.org/RePEc:uwp:landec:v:39:y:1963:i:1:p:81-90); [Esri's Huff tool notes](https://doc.esri.com/en/arcgis-pro/latest/tool-reference/business-analyst/understanding-huff-model.html) that its default exponents should be calibrated) and look for under-served "voids" ([Placer.ai](https://www.placer.ai/guides/void-analysis)). This lens is a public-data, uncalibrated version of that screen.

11. **Candidate parcels** (`src/parcels.py`, method brief by the project's research lane). For each Tier A site and each site strong on both lenses:
    - **Parcels:** the Arkansas GIS Office statewide parcel layer (county assessor data), commercial and agricultural property classes only, within 1 mile. The download asks the server only for parcel ID, class, county, appraisal date and values, so **owner names and addresses are never downloaded**. Raw layers are cached in `data/raw/parcels/`, which is gitignored; only the derived shortlist (`outputs/candidate_parcels.csv`) is committed: every candidate that passes the screens (or, where none does, every lower-traffic option), with `listed` marking the ones the panel shows.
    - **Zoning:** the city zoning maps for Fayetteville (C-1, C-2, C-3, CPZD, CS, UT, MSC, DC, DG), Rogers (HC, T5.1, T5.2, T6.1) and Bentonville (C-1, C-2, C-3, D-C), chosen by each district's name. Springdale publishes no zoning map, so there and outside city limits property classes CI and CV stand in and are labelled "property class, not zoning". Class codes CI and CV are read as commercial-improved and commercial-vacant. No published code list was available, so this is inferred, but the data fits: 412 of the 414 CI parcels downloaded have improvement value and none of the 269 CV parcels do. Whether a district allows a grocery store by right is not checked.
    - **Traffic:** ARDOT HPMS 2025 annual average daily traffic on any road within 500 ft, excluding interstates, freeways and expressways (no driveways). 20,000 vehicles a day is a published small-format grocer threshold; for larger formats it is an estimate.
    - **Size and assemblages:** 2.5 acres alone, or as an assemblage: qualifying parcels under 2.5 acres whose edges come within about 33 ft of each other (10 m: it joins across slivers, mapping gaps and alleys, not streets) are joined into one candidate, at any number of parcels, with total acreage, summed appraised land value and the busiest road of any member. Adjacency only, never ownership; the member parcel IDs are in the CSV. Size fit by acreage (estimate): 2.5–5 small format, 5–20 neighborhood market, 20+ supercenter size.
    - **Status:** vacant land (no improvement value, or a vacant class), underused (improvement value under half the land value, a planning rule of thumb and an estimate) or improved.
    - **Lower-traffic options:** where no parcel passes, up to 5 that pass every screen except traffic, in the same order and in a separate list. Nothing is ranked against the parcels that pass.
    - **Order:** traffic band first (20–25,000, 25–30,000 and 30,000+ vehicles a day; the lower-traffic list uses the same 5,000-vehicle bands below 20,000), then how many parcels the deal needs (a single parcel, then 2–3 combined, then 4 or more, which the panel tags "harder to assemble": parcel count stands in for the number of separate deals, since owners are never looked at), then exact traffic, then vacant or underused first, then lower appraised land value per acre (two significant figures; farm use values don't count here), and finally parcel ID, so ties always sort the same way. A big cluster on a busier band still ranks above quiet single parcels; within a band, the easier deal ranks higher. Appraised land value is the county's mass appraisal, **not a price**: Arkansas assesses property at 20% of it, and the median assessed-to-appraised ratio in the downloaded parcels is 0.20.

## Limits

- **OpenStreetMap is volunteer-mapped and may be incomplete.** It covers the big chains here well, but a missing store would make a nearby area look worse than it is. The store list was not checked in full against company store locators. An independent QA pass spot-checked 10 stores against public listings: none were wrong, and two could not be confirmed. Before acting on a candidate site, check it against current store locators or a commercial point-of-interest dataset. The store data is a snapshot from the download date in `data/raw/MANIFEST.json`.
- **Distance, not travel time.** The headline uses straight-line distance, like the USDA. The driving comparison (finding 7) uses road length with every street treated as two-way and no speeds or traffic, so it is a distance check, not a drive-time model. Walking and transit are not modeled.
- **One point per block group.** Everyone in a block group is treated as living at its population-weighted centroid. USDA works from a half-kilometer grid, so its counts will differ somewhat.
- **ACS figures are 5-year survey estimates with margins of error.** The vehicle flag shows how much that matters. The centroids come from the 2020 Census, so they predate some newer subdivisions.
- **Poverty near campus.** College students count in ACS poverty figures, so low-income flags near the University of Arkansas may overstate need.
- **Own-store share is a model estimate, with biases both ways.** Within the spending it moves between stores, Huff splits a new store's draw in proportion to existing shopping, so it likely understates the part a chain's new store takes from its own stores (shoppers loyal to a brand switch within it). But the model is closed: it can't see new trips, or trips won from outside the area or from other channels, so against a real store's total the own-store share is likely too high. Neither is a bound. Published estimates (about 13–25% of a new store's business from sister stores) aren't comparable: real stores also win new trips, which this closed model can't. A real site team would calibrate with transaction, loyalty or foot-traffic data; actual store takings, rent, occupancy cost and payback are out of reach with public data.
- **The site score is a screening tool, not a business case.** It ignores land cost, zoning and traffic counts, and the Huff check is uncalibrated.
- **The market lens screens demand only.** It says nothing about costs or whether a store would be profitable. Its spending figures are residents' estimated food-at-home spending, not money a store would take in: they leave out non-grocery items, visitors and commuters, and some of that spending goes to non-grocery outlets anyway. BLS reports spending per *consumer unit*, not per household, and one household can hold more than one; treating them as equal is an estimate. ACS income is in 2024 dollars and the BLS figures are 2025, a small gap next to the range shown. Block-group income counts carry wide margins of error. Growth moves 2015–19 tract counts onto 2020 tracts by land area, which assumes even density, the weakest assumption exactly where new subdivisions are; 58 of 111 tracts changed boundaries. The draw split depends on assumed store pull (a Supercenter counts double), and OSM leaves 16 of 81 stores without a brand tag or a name that exactly matches a known chain, so no chain is guessed for them.
- **People don't shop at the nearest store.** In USDA's national FoodAPS survey, the nearest supermarket averaged about 2.1 miles away, but the store households actually used averaged 3.8 miles ([ERS EIB-138](https://www.ers.usda.gov/sites/default/files/_laserfiche/publications/43953/eib138_errata.pdf)). Distance to the nearest store measures opportunity, not behavior.
- **Access isn't diet.** Allcott et al. (*QJE* 2019) found that equalizing local supply would close only about a tenth of nutritional inequality, and new supermarkets barely changed what nearby households bought ([NBER w24094](https://nber.org/papers/w24094)). Areas dense with fast food and convenience stores ("food swamps") predicted county adult obesity rates better than distance to supermarkets did ([Cooksey-Stowers et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5708005)). This project measures distance to full grocery stores only.
- **The unit changes the answer (MAUP).** Finding 6 shows the same data gives 26 or 45 low-access tracts depending on whether people are counted at tract or block-group level.
- **USDA cross-check not run.** The USDA Food Access Research Atlas blocks scripted downloads. The comparison code is in `analysis.usda_check()` and runs automatically if the file is saved by hand to `data/raw/usda/food_access_research_atlas_2019.zip`. It uses 2010 tract boundaries, so the comparison is at county level.

- **Parcel lines are not legal boundaries.** The statewide layer's own description notes that, under Arkansas law (Ark. Code 15-21-504), digital cadastral data doesn't represent legal property boundaries and isn't suitable for determining them. Acreage here is computed from those mapped lines.
- **Candidate parcels are a desk screen.** Appraised land value is a mass-appraisal figure, not what land would sell or rent for. The screen doesn't check whether a parcel is for sale, its title, easements, access points, topography, utilities or flood zone, or whether a grocery store is a permitted use. In Springdale and outside city limits, property class stands in for zoning. The traffic threshold is one published figure applied to every format. Adjacent parcels are combined by geometry only; they may have different owners. Farmland (agricultural property classes) is appraised at its farm use value, far below what it would fetch for development. The panel shows no dollar figure for it ("farm use value, not comparable to market land value"), the data file marks it with `value_basis`, and it never wins the lower-land-value tie-break.
- **The grocery pipeline is compiled from public reporting, December 2026.** Retailers don't publish future sites, so projects surface through city planning filings and local news; a small filing without news coverage could be missing. Locations at a road intersection are approximate (up to about half a mile for Pea Ridge), and distances to the sites are straight-line.

## What I'd do next

- **Calibrate the Huff model** with store visit counts (e.g. anonymized foot-traffic panels) instead of assumed attractiveness and distance decay.
- **Solve the site problem exactly** with PySAL `spopt` (an integer-programming MCLP) and compare it with the greedy picks.
- **Model walking and transit** for households without a car, using Ozark Regional Transit and Razorback Transit GTFS feeds with a tool like r5py.
- **Cross-check with the USDA's own maps**: the 2025 SNAP Retailer Access Map and the SNAP retailer list, once they can be downloaded without a manual step.

## Quality checks

The pipeline runs the tests in `tests/` on every build. `test_reconciliation.py` confirms that:

- **Population:** tract and block-group populations add up **exactly** to the ACS county totals (Benton 303,632; Washington 256,765), and so do households without a vehicle.
- **Tracts:** the number of tracts matches TIGER, and every tract has a valid geometry and a distance.
- **Stores:** the counts reconcile from raw OSM features to cleaned stores, by type and by county, and no two stores are closer than 250 feet.
- **USDA tests:** the low-access, low-income and vehicle flags are recomputed independently from the block-group layer and match. The state and metro medians come from the ACS file, not typed-in values.
- **Distances:** projected distances agree with an independent haversine calculation (within 0.3%).
- **Candidate sites:** they are ranked, their scores never increase, they don't double count people, and all of them fall inside the study area.
- **Comparisons:** road distance is never shorter than the straight line, the straight-line vs. road low-access counts reconcile, and Huff shares are valid probabilities.

`test_published_numbers.py` fails the build if the README, the web map or the 3D export quote a number that no longer matches `outputs/summary.json`. `test_web_truth_fields.py` checks that every tract's hover text and details card on the web map still state its distance, its USDA status, how many people live beyond the cutoff, and the vehicle flag with its margin-of-error status. `test_web_shell.py` checks the sites list and site cards shared by the 2D and 3D views against the analysis output, and that the 3D view loads only when someone switches to it. `test_market.py` checks the market lens: household counts agree across two Census tables, each site's draw shares add to 1, every dollar figure on the page is a range, the BLS spending values match the cited table, the tract crosswalk keeps the 2015–19 total, and the words the lens must not use (it is not a forecast of store takings) appear nowhere on the page or in this README. `test_parcels.py` checks that the parcel download never asks for owner or address fields, that raw parcels are not tracked by git, that every shortlisted parcel passes each screen in the stated order, and that each site card carries the appraised-value label. `test_pipeline.py` checks that the grocery pipeline file names parent companies and generic formats only, that every project has a source and date, that each project's distance to the nearest site recomputes independently, and that the page says "near", never "validated".

## Outputs

| Path | What |
|---|---|
| `docs/index.html` | Interactive Leaflet map with a findings table (GitHub Pages ready) |
| `maps/*.png` | Three print-quality static maps (300 dpi) |
| `outputs/nwa_retail_access.gpkg` | All layers in one GeoPackage, for ArcGIS Pro or QGIS |
| `outputs/shapefiles/` | The same layers as shapefiles (field names cut to 10 characters) |
| `outputs/*.csv` | Tract results (including residents' food-at-home spending a year, `fah_lo`–`fah_hi`, and population growth 2015–19 to 2020–24, estimates), candidate sites, store list, market lens, candidate parcels (no owner names or addresses) |
| `data/raw/pipeline/grocery_pipeline.csv` | Grocery store projects since 2024: status, date, location precision and source links |
| `outputs/summary.json` | Every headline number in this README |
| [`ARCGIS_STEPS.md`](ARCGIS_STEPS.md) | How to rebuild this in ArcGIS Pro and publish to ArcGIS Online |

## Run it

Requires Python 3.12. No API keys or accounts.

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python build.py            # download (cached) -> analysis -> maps -> web map -> 3D export -> tests
.venv\Scripts\python build.py --refresh  # re-download everything, including fresh OSM stores and road network
```

The 3D view ships already built (`docs/3d`): a module that the web map loads into its map area on the first switch to 3D. To rebuild it from the current analysis too, install the optional extras and Node.js 18+ (it runs mapshaper and esbuild through `npx`), then add `--3d`:

```powershell
.venv\Scripts\pip install -r scripts\3d\requirements-3d.txt
.venv\Scripts\python build.py --3d
```

The first `--3d` run downloads elevation tiles (AWS Terrain Tiles, keyless) into `scripts/3d/.cache`.

The README hero image (`docs/webmap-preview.jpg`) is committed. After changing the web map, `build.py --preview` re-captures it with a locally installed Chrome or Edge in headless mode; a normal build never starts a browser.

The web map is published at https://maxhdodson.github.io/nwa-retail-access/, and the build writes that address into the absolute `og:url` and `og:image` link-preview tags. To build for another address set `SITE_URL` (for example `$env:SITE_URL="https://<user>.github.io/<repo>/"`); an empty `SITE_URL` leaves those two tags out. The preview card itself (`docs/og-image.jpg`, 1200 x 630) is drawn from map 3 on every build that has Segoe UI available.

To view the web map locally, run `.venv\Scripts\python -m http.server 8000 --directory docs` and open http://localhost:8000.

## Data sources

All sources were downloaded on 2026-12-11. Exact URLs are in [`data/raw/MANIFEST.json`](data/raw/MANIFEST.json).

- U.S. Census Bureau, **American Community Survey 2020-2024 5-year estimates**: tables B01003 (population), B19013 (median household income), B19113 (median family income), C17002 (income to poverty ratio) and B25044 (vehicles available), with their margins of error. From the keyless table-based summary files, filtered to the two counties plus the Arkansas and metro-area rows.
- U.S. Census Bureau, **TIGER/Line 2024**: census tracts, block groups, places, primary and secondary roads, and area water. Also **2020 urban areas**.
- U.S. Census Bureau, **2020 Centers of Population** by tract and block group.
- U.S. Census Bureau, **ACS 2020-2024 5-year** tables B19001 (households by income), B19025 (aggregate income) and B11001 (households) for the market lens; **ACS 2015-2019 5-year** B01003 tract population from the [summary file](https://www2.census.gov/programs-surveys/acs/summary_file/2019/data/5_year_seq_by_state/Arkansas/Tracts_Block_Groups_Only/), moved onto 2020 tracts with the [2020-2010 tract relationship file](https://www2.census.gov/geo/docs/maps-data/data/rel2020/tract/tab20_tract20_tract10_natl.txt); **Vintage 2025 county population estimates** ([co-est2025-pop-05](https://www2.census.gov/programs-surveys/popest/tables/2020-2025/counties/totals/co-est2025-pop-05.xlsx)) for county growth.
- U.S. Bureau of Labor Statistics, **Consumer Expenditure Survey 2025**, [Table 1203](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/cu-income-before-taxes-2025.xlsx) (by income) and [Table 1800](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/cu-region-1-year-average-2025.xlsx) (by region): food-at-home spending for the market lens.
- **OpenStreetMap** contributors, via the Overpass API: one store query, plus the drive network through OSMnx. © OpenStreetMap contributors, available under the [ODbL](https://www.openstreetmap.org/copyright).
- **Arkansas GIS Office** (GeoStor) [statewide parcel layer](https://gis.arkansas.gov/arcgis/rest/services/FEATURESERVICES/Planning_Cadastre/FeatureServer/6) (CAMP, county assessor data, appraisal year 2026), queried by area with owner and address fields left out; city zoning maps for [**Fayetteville**](https://maps.fayetteville-ar.gov/server/rest/services/Zoning/MapServer/9) (© City of Fayetteville, AR), [**Rogers**](https://gis.rogersar.gov/gis/rest/services/Public/PublicWebServices/MapServer/70) and [**Bentonville**](https://gis.bentonvillear.com/arcgis/rest/services/Planning/Community_Development23/MapServer/0); [**ARDOT** HPMS 2025](https://gis.ardot.gov/hosting/rest/services/Hosted/DBO_HPMS_2025/FeatureServer/0) annual average daily traffic. All from public map services with no key; raw downloads stay in the gitignored `data/raw/parcels/` with their queries in its `MANIFEST.json`.
- **Grocery pipeline**: [`data/raw/pipeline/grocery_pipeline.csv`](data/raw/pipeline/grocery_pipeline.csv), compiled from public documents in December 2026 (city planning decisions and local news; each row links its sources and dates). Locations from the [Census Geocoder](https://geocoding.geo.census.gov/) (street addresses) and [Census TIGERweb](https://tigerweb.geo.census.gov/) (road intersections). The file names each project's parent company and a generic format only.
- Definitions: USDA Economic Research Service, Food Access Research Atlas documentation (renamed the Large Retailer and SNAP Retailer Access Maps in 2026).

Web map basemap: © OpenStreetMap contributors, standard tiles, shown in grayscale.

## Licenses

- **Code:** MIT ([`LICENSE`](LICENSE)).
- **Data derived from OpenStreetMap** (the store list, the drive-network snapshot, and any layer built from them) is © OpenStreetMap contributors and available under the [Open Database License (ODbL)](https://opendatacommons.org/licenses/odbl/). Share-alike applies to those derived databases.
- **Census, TIGER/Line, BLS and USDA data** are U.S. government works in the public domain.
- **Arkansas GIS Office parcels, the city zoning maps and ARDOT traffic counts** are public records published as map services with no license stated. Only a derived shortlist (parcel IDs, acreage, class or zoning, traffic and appraised land value; no owner names or addresses) is redistributed here.
- **The grocery pipeline file** records facts (status, dates, approximate locations) from the linked public reports; it quotes none of them.
- **Fonts:** the print maps and the link-preview card use Segoe UI, which ships with Windows (the build machine); the web map uses the reader's system font. No font files are bundled for them. Any web font the 3D view bundles keeps its licence file next to it under `docs/3d/`.
- **Basemap and terrain tiles** used by the web and 3D views remain under their providers' terms, which are credited on each page.
