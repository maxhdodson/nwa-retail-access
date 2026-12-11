# Where should the next grocery store go in Northwest Arkansas?

Market potential, competition, buildable land, and the share each site would take from a chain's own stores. A site-selection screen for a new full grocery store in Benton and Washington counties, modeled on the first desk screen a retail real-estate team runs, on public data: the sites with the most **spending captured** (the part of area residents' food-at-home spending that a Huff store-choice model assigns to a new store, a year; an estimate of residents' spending, not money a store would take in), with competition, growth and commercially zoned land. Python and GeoPandas do the analysis, Leaflet shows the interactive map, and every layer exports to GeoPackage and shapefile for ArcGIS Pro.

> **In short:** put the next store at **site #1, Bentonville** (Benton County: Bentonville, Centerton and Cave Springs). A model that places new stores one at a time, each competing with today's 81 stores and with the sites picked before it, picks it first under every assumption; it captures the most spending if built next, an estimated $21–32 million a year; and 15 commercially zoned parcels of 2.5+ acres on a 20,000-vehicle road lie within a mile. The 10 sites, numbered in build order, fall in two opportunity areas: Benton County: Bentonville, Centerton and Cave Springs and Central Fayetteville. 7 of the 10 are picked under both distance-decay assumptions; the spending level changes the dollar figures, not the picks. If Walmart Inc. ran a site, 29–44% of what it captures would come from its own stores.
>
> [Interactive map, 2D and 3D](https://maxhdodson.github.io/nwa-retail-access/) · [Open in 3D](https://maxhdodson.github.io/nwa-retail-access/?view=3d) · [Method](#method) · [Limits](#limits)

**Interactive map:** [https://maxhdodson.github.io/nwa-retail-access/](https://maxhdodson.github.io/nwa-retail-access/), one page with a 2D | 3D switch on the map; [`?view=3d`](https://maxhdodson.github.io/nwa-retail-access/?view=3d) opens it in 3D, and the old `/3d/` address redirects there (source: [`docs/index.html`](docs/index.html), [`docs/3d/`](docs/3d/))

![Interactive map](docs/webmap-preview.jpg)

> Public data only: Census ACS, BLS Consumer Expenditure Survey, OpenStreetMap, Arkansas parcels and city zoning, ARDOT traffic counts. Nothing is simulated. Every number below comes out of [`outputs/summary.json`](outputs/summary.json), which the pipeline regenerates.

## The question

Northwest Arkansas is one of the fastest-growing regions in the country, and it is home to Walmart and to the suppliers that sell through it. A retail real-estate team asks: **where should the next full grocery store go?** Which sites capture the most of residents' grocery spending against today's competition, how much would a chain's new store take from its own stores, and is there land to build on?

## Key findings

**1. The next store: site #1, Bentonville.** It is the model's first pick in every run, it has the most spending captured if built next ($21–32 million a year, estimate), and the parcel screen finds 15 parcels that pass within a mile (on AR 102). The sites are numbered in the model's pick order, so the list reads as a build order.

| # | Site | Opportunity area | Tier | Spending captured if built next, a year (estimate) | Share from Walmart Inc.'s own stores, if it ran the site | Population growth reached | Land nearby |
|---:|---|---|---|---|---|---|---|
| 1 | Bentonville | Benton County: Bentonville, Centerton and Cave Springs | Tier A | $21–32 million | 38–39% | +1,500 to +1,900 | 15 parcels pass |
| 2 | Bentonville | Benton County: Bentonville, Centerton and Cave Springs | Tier A | $21–31 million | 35–37% | +1,900 to +2,700 | No parcel on a busy road · 13 lower-traffic options |
| 3 | Rogers | Benton County: Bentonville, Centerton and Cave Springs | Tier A | $20–28 million | 41–43% | +1,600 to +2,100 | No parcel on a busy road · 4 lower-traffic options |
| 4 | Fayetteville | Central Fayetteville | Tier A | $19–25 million | 29–34% | +960 to +1,100 | 1 parcel passes |
| 5 | Centerton | Benton County: Bentonville, Centerton and Cave Springs | Tier A | $20–30 million | 32–37% | +1,300 to +1,600 | No parcel on a busy road · 23 lower-traffic options |
| 6 | Bentonville | Benton County: Bentonville, Centerton and Cave Springs | Tier A | $21–30 million | 39% | +1,700 to +2,100 | 9 parcels pass |
| 7 | Fayetteville | Central Fayetteville | Tier A | $18–26 million | 39% | +1,300 to +1,600 | 14 parcels pass |
| 8 | Fayetteville | Central Fayetteville | Tier B | $18–23 million | 36–37% | +810 to +860 | land not searched (Tier B) |
| 9 | Fayetteville | Central Fayetteville | Tier B | $17–22 million | 36–38% | +78 to +320 | land not searched (Tier B) |
| 10 | Bentonville | Benton County: Bentonville, Centerton and Cave Springs | Tier B | $19–27 million | 41–44% | +1,800 to +2,300 | land not searched (Tier B) |

The model ([method](#method)) picks the sites one at a time from 7,341 points on a half-mile grid; each pick is the point that captures the most spending given today's stores and the sites already picked, as an independent new store, so two neighbouring sites can't both count the same spending. "If built next" is each site against today's stores alone ($17–32 million across the 10). With all 10 built together they capture an estimated $160–220 million a year (the spending figures add up; the dollar amounts drawn from other operators do not). **7 of the 10 are picked under both distance-decay assumptions (β 1.5 and 2.0)**, Tier A (#1, #2, #3, #4, #5, #6 and #7); the other 3, Tier B (#8, #9 and #10), only at β 1.5. Changing the spending level changes the dollar figures but not the picks. Two sites sit within half a mile of an existing store; the model doesn't forbid that, because real grocers do open near competitors. The two counties grew 14% from April 2020 to July 2025 (Census estimates: Benton +17%, Washington +10%). Full tables: [`outputs/candidate_sites.csv`](outputs/candidate_sites.csv), [`outputs/market_sites.csv`](outputs/market_sites.csv).

**2. Two opportunity areas, not ten stores.** Benton County: Bentonville, Centerton and Cave Springs (#1, #2, #3, #5, #6, #10; #3 sits in Rogers, near Cave Springs, south of the Bentonville cluster) and Central Fayetteville (#4, #7, #8, #9). Sites in the same area are alternative locations, not separate stores. Picks are kept at least 1 mile apart, a modelling choice that spreads the trade areas; with a 2-mile rule, 6 of the 10 stay (#1, #3, #4, #5, #7, #9) and the rest spread out to other points.

**3. A new store would draw from many stores, Walmart Inc.'s most of all.**
Walmart Inc. runs 33 of the region's 81 full grocery stores in OpenStreetMap, so whoever opens a site, Walmart Inc.'s stores lose the most trips. **Share from own stores:** if Walmart Inc. ran a site, 29–44% of its spending captured would come from its own stores; for Harps it would be 9–31%, for ALDI 4–7%. With all 10 built, 9–29% of each site's spending captured comes from the other sites, shown apart because who would run them is unknown. These are model estimates of residents' spending shifting between stores, not money a store would take in (see Share from own stores under [Method](#method)).

**4. Land.** For the 7 Tier A sites, a parcel screen asks what land a site team could look at within a mile: commercially zoned, at least 2.5 acres alone or with adjacent parcels, and within 500 ft of a road carrying 20,000+ vehicles a day. 4 have parcels that pass: #1 (15), #4 (1), #6 (9), #7 (14); the panel lists the top 10 for each. 3 have none: the busiest road within reach of #2 (about 12,000), #3 (about 9,300) and #5 (about 12,000) vehicles a day; for those the panel lists up to 5 lower-traffic options, kept apart from the passing list. Tier B sites were not searched. Land is described by the assessor's appraised land value, not a price; a shortlisted parcel is not necessarily for sale or suitable.

**5. Where grocers are already building.** Since 2024 I found 9 projects in city planning decisions and local news ([`grocery_pipeline.csv`](data/raw/pipeline/grocery_pipeline.csv), with a source link and date for each): 5 planned stores with a known location, 2 already open and in the store list, 1 land purchase and 1 permit with an unconfirmed outcome. **2 of 5** planned stores sit within 2 miles (straight line) of a proposed site, both approved. **With the 4 approved or rezoned projects counted as open stores**, the selection keeps 9 of the 10 sites; #10 is replaced by another point. Each site card gives its spending captured if built next with those projects open (#1: $20–30 million). A few projects are a small sample, so a project near a site is consistent with the method, not proof of it.

**6. Store load (sensitivity).** Some stores here carry much more modelled spending per square foot than others. If those stores lose some pull and the rest are unchanged, the selection keeps the same 10 sites at γ 0.5; at γ 1.0, 9 stay put and #9 moves 1.8 mi (see Method).

## Community reach (context)

Not a factor in the ranking. Half of residents live within 1.2 miles (straight line) of a full grocery store, but **154,627 residents (27.6%)** live beyond the USDA cutoff (1 mile in town, 10 in the country), and 45 of 111 tracts are low access by the USDA rule. Together the 10 sites would bring **22,733** of them within it. It can still matter to a site team: the federal [Healthy Food Financing Initiative](https://www.investinginfood.com/) offers grants and loans for grocery stores in underserved areas, and uses the USDA's low-income, low-access tracts to decide [eligibility](https://www.investinginfood.com/eligibility/). Detail, including the driving-distance check and an access-first comparison, is in the [appendix](#appendix-access-context).

## Maps

| | |
|---|---|
| [![Market potential](maps/01_market_potential.png)](maps/01_market_potential.png) | [![Sites](maps/02_candidate_sites.png)](maps/02_candidate_sites.png) |
| **1. Market potential:** residents' food-at-home spending per square mile, with today's stores by parent company | **2. The 10 proposed sites:** tiers and spending captured (estimates) |
| [![Competition](maps/03_competition.png)](maps/03_competition.png) | [![Community reach](maps/04_community_reach.png)](maps/04_community_reach.png) |
| **3. Competition:** whose shoppers each site would draw, and the share from a chain's own stores | **4. Community reach:** distance to the nearest store, with low-access and low-income tracts |

The print maps are 11 × 8.5 in at 300 dpi, in NAD83 / Arkansas North (EPSG:3433), the state plane system local governments here use. Each one has a legend, north arrow, scale bar, locator inset and a source note.

## Method

```
ACS households by income  x  BLS food-at-home spending by income ──> residents' spending, per block group
OpenStreetMap stores (clean, de-duplicate, parent company)  +  OSM drive network (shortest path)
                                                                                             v
          Huff store choice over drive distance (β 1.5 and 2.0; low and high spending)
                                                                                             v
          greedy maximum-capture selection on a half-mile grid ──> 10 sites, in build order
                                                                                             v
   competition (share from own stores) · growth · parcel screen · grocery pipeline · store load
                                                                                             v
          static PNG maps · Leaflet web map · 3D view · GeoPackage / shapefiles · CSV · summary.json
```

Huff store choice over OSM drive distance (shortest path). Ranges span low and high spending × β 1.5 and 2.0. Community reach (the appendix) uses straight-line distance, like the USDA.

1. **Spending.** Each block group's households by income bracket (ACS B19001) times BLS Consumer Expenditure Survey 2025 food-at-home means by income ([Table 1203](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/cu-income-before-taxes-2025.xlsx)) is the high end; scaling to the South-region mean ([Table 1800](https://www.bls.gov/cex/tables/calendar-year/mean-item-share-average-standard-error/cu-region-1-year-average-2025.xlsx), $5,280 vs $6,491) is the low end. A site's figure, **spending captured**, is the Huff-weighted sum over every block group in the two counties (no cutoff radius; distance decay makes it mostly nearby), given as a range over low and high spending × β 1.5 and 2.0, rounded to two significant figures; cards lead with the figure if built next, and the shares use all ten built.
2. **Stores.** From OpenStreetMap:
   - **Included:** every store tagged `shop=supermarket` (Walmart Inc., Harps, ALDI, Whole Foods and others), the Sam's Club warehouse clubs, and Target. Target is the project's own choice: it's a general-merchandise store with a grocery section.
   - **Left out:** specialty shops, other department stores and industrial wholesalers.
   - **Duplicates:** a store mapped twice (a point plus a building outline, a shopping center tagged as a supermarket, or two addresses on one storefront) is merged when the two records sit within 250 feet, or within 700 feet if they share a name. Three duplicates were removed. Their IDs are in `summary.json`.
   - **Search area:** a ~10-mile buffer around the counties, so a store just over the county line still counts as nearest.
3. **Huff store choice.** Each block group splits its trips across all stores in proportion to attractiveness × distance^−β ([Huff 1963](https://econpapers.repec.org/RePEc:uwp:landec:v:39:y:1963:i:1:p:81-90)). Attractiveness is set by store type because OSM has no floor area: a large Walmart Inc. store 2, warehouse club 1.5, supermarket and a new site 1, Target 0.5. β is 1.5 and 2.0, a common range in retail studies. Nothing is calibrated to store visit counts. Distance is drive miles over the OSM network: one shortest-path search per site and per existing store over the OSM drive network gives drive miles to every block group. Rings of 3 and 5 drive miles are the broker-sheet view (an assumption for a suburban grocery store).
4. **Site selection** (`market.business_select`).
   - **Candidates:** 7,341 points on a half-mile grid covering both counties.
   - **Score:** the spending captured at each candidate (item 3), with today's 81 stores as competitors, at β 1.5 and the midpoint of the low and high spending levels.
   - **Selection:** pick the candidate with the most spending captured, add it to the competitors, and repeat ten times. Sites are chosen as independent new stores, each competing with existing stores and with the sites picked before it, so overlap is never counted twice. Picks are at least 1 mile apart (a gap of exactly 1 mile is allowed); without that rule the model picks two adjacent grid points twice (Fayetteville, Centerton). This is a modelling choice that spreads the trade areas; with a 2-mile rule, 6 of the 10 stay and the rest spread out (`site_selection.robustness.spacing_2mi`). No cannibalization penalty: it would assume an operator.
   - **Order:** the sites are numbered in pick order, so #1 is the best next store given today's stores and the rest follow as a build order. Each card leads with its spending captured if built next (against today's stores alone); the all-built figure is used only for the total.
   - **Robustness:** rerun at β 2.0 and at the low and high spending levels, a site counts as picked again if a run's pick lies within half a mile. The spending level never changes the picks, only the dollar figures, so the test is really β 1.5 vs 2.0: Tier A is picked under both, Tier B only at β 1.5.

   This is a greedy heuristic for the *maximum capture* problem, the competitive-location form of the covering models ([ReVelle 1986](https://doi.org/10.1111/j.1435-5597.1986.tb00950.x); Huff-based versions in Drezner's work), a standard operations-research method for siting stores. Greedy picks are fast and easy to explain but are not guaranteed optimal.
5. **Market screen** (`src/market.py`).
    - **Growth:** ACS 2015–19 vs 2020–24, which don't overlap ([Census guidance](https://www.census.gov/programs-surveys/acs/guidance/comparing-acs-data.html)). 2010 tracts are moved onto 2020 tracts with the Census relationship file by land-area share; the total is preserved (498,048 people). County growth uses the Census Vintage 2025 estimates.
    - **Whose shoppers:** the Huff draw from each existing store, grouped by parent company from OSM brand tags. The operator is unknown, so the card shows it as scenarios: if a chain already here ran the site, its share would come from its own stores.
    - **Share from own stores:** for each site and each scenario operator (Walmart Inc., the largest parent with 33 stores in OSM; Harps; ALDI), the share of the site's spending captured that the Huff model moves from that operator's own stores, the share from other operators' stores, and the spending drawn from other operators' stores in dollars. The new store is assumed to be a supermarket-size format (Huff weight 1.0), not a supercenter. Walmart Inc.'s 3 membership warehouse clubs are counted in neither column, because a club losing trips to a supermarket is a different kind of transfer. Each figure is a range over β 1.5/2.0 × both spending levels. The model is closed: each block group's spending is fixed, so the transfers add up exactly to the spending captured, and there is no "new demand" share. With all ten sites built, the draw from the other nine sites is its own column, because who would run them is unknown. Results: 29–44% from Walmart Inc.'s own stores if it ran a site, 9–31% for Harps (19 stores, counting 7 tagged only by name), 4–7% for ALDI. Sensitivity: as a supercenter (weight 2), Walmart Inc.'s own-store share moves by at most 1.5 points. The dollar figure is residents' spending shifted, not money a store would take in, and it is never added across sites because trade areas overlap.
    - **Context:** retail site teams typically define a trade area, estimate the spending inside it, model how shoppers split between stores ([Esri's Huff tool notes](https://doc.esri.com/en/arcgis-pro/latest/tool-reference/business-analyst/understanding-huff-model.html) that its default exponents should be calibrated) and look for under-served "voids" ([Placer.ai](https://www.placer.ai/guides/void-analysis)). This screen is a public-data, uncalibrated version of that.
6. **Candidate parcels** (`src/parcels.py`). For each Tier A site:
    - **Parcels:** the Arkansas GIS Office statewide parcel layer (county assessor data), commercial and agricultural property classes only, within 1 mile. The download asks the server only for parcel ID, class, county, appraisal date and values, so **owner names and addresses are never downloaded**. Raw layers are cached in `data/raw/parcels/`, which is gitignored; only the derived shortlist (`outputs/candidate_parcels.csv`) is committed: every candidate that passes the screens (or, where none does, every lower-traffic option), with `listed` marking the ones the panel shows.
    - **Zoning:** the city zoning maps for Fayetteville (C-1, C-2, C-3, CPZD, CS, UT, MSC, DC, DG), Rogers (HC, T5.1, T5.2, T6.1) and Bentonville (C-1, C-2, C-3, D-C), chosen by each district's name. Springdale publishes no zoning map, so there and outside city limits property classes CI and CV stand in and are labelled "property class, not zoning". Class codes CI and CV are read as commercial-improved and commercial-vacant. No published code list was available, so this is inferred, but the data fits: 412 of the 414 CI parcels downloaded have improvement value and none of the 269 CV parcels do. Whether a district allows a grocery store by right is not checked.
    - **Traffic:** ARDOT HPMS 2025 annual average daily traffic on any road within 500 ft, excluding interstates, freeways and expressways (no driveways). 20,000 vehicles a day is a published small-format grocer threshold; for larger formats it is an estimate.
    - **Size and assemblages:** 2.5 acres alone, or as an assemblage: qualifying parcels under 2.5 acres whose edges come within about 33 ft of each other (10 m: it joins across slivers, mapping gaps and alleys, not streets) are joined into one candidate, at any number of parcels, with total acreage, summed appraised land value and the busiest road of any member. Adjacency only, never ownership; the member parcel IDs are in the CSV. Size fit by acreage (estimate): 2.5–5 small format, 5–20 neighborhood market, 20+ supercenter size.
    - **Status:** vacant land (no improvement value, or a vacant class), underused (improvement value under half the land value, a planning rule of thumb and an estimate) or improved.
    - **Lower-traffic options:** where no parcel passes, up to 5 that pass every screen except traffic, in the same order and in a separate list. Nothing is ranked against the parcels that pass.
    - **Order:** traffic band first (20–25,000, 25–30,000 and 30,000+ vehicles a day; the lower-traffic list uses the same 5,000-vehicle bands below 20,000), then how many parcels the deal needs (a single parcel, then 2–3 combined, then 4 or more, which the panel tags "harder to assemble": parcel count stands in for the number of separate deals, since owners are never looked at), then exact traffic, then vacant or underused first, then lower appraised land value per acre (two significant figures; farm use values don't count here), and finally parcel ID, so ties always sort the same way. A big cluster on a busier band still ranks above quiet single parcels; within a band, the easier deal ranks higher. Appraised land value is the county's mass appraisal, **not a price**: Arkansas assesses property at 20% of it, and the median assessed-to-appraised ratio in the downloaded parcels is 0.20.
7. **Store load (sensitivity)** (`src/store_load.py`). Some stores here carry much more modelled spending per square foot than others; this tests whether that would change the ranking.
    - **Floor area:** the OpenStreetMap building outline for 76 of 81 stores (mapped as the outline, or as a point inside one); for the other 5, an assumed size for the kind of store (the large Walmart Inc. store type at 178,000 sq ft, the company's reported average; 40,000 for its smaller stores; 16,000 for ALDI, unverified; 42,000 for other supermarkets, the FMI average).
    - **Load:** the food-at-home spending the Huff model assigns to a store, divided by its floor area. The median is $365 a year per sq ft; 20 stores are above 1.5× the median ("high modelled spending per square foot").
    - **Model:** a store whose load is above the median has its attractiveness multiplied by (load ÷ median load)^−γ; every other store is unchanged, so no store gains pull. The split is recomputed, moving halfway each step until no store changes by 0.1%. This is a penalty-only form of Wilson's attraction-constrained model (Wilson 1971); related work on congestion in store choice includes Dan & Marcotte (2019, *Operations Research*, [doi:10.1287/opre.2018.1781](https://doi.org/10.1287/opre.2018.1781)), where shoppers weigh travel and waiting time. γ 0 is the main model; 0.5 and 1.0 are the sensitivity runs, and 40 of the 81 stores lose some pull in each. Proposed sites keep attractiveness 1.0 (their floor area is unknown).
    - **Result:** at γ 0.5 the selection picks the same 10 sites, in a slightly different order. At γ 1.0, 9 stay exactly where they are and site #9 (Fayetteville, Tier B) moves 1.8 miles to another Fayetteville location. The data file (`summary.json`, `store_load.sites`) also gives the share of each site's spending captured that comes from high-load stores: 18–33%.

## Limits

- **OpenStreetMap is volunteer-mapped and may be incomplete.** It covers the big chains here well, but a missing store would make a nearby area look worse than it is. The store list was not checked in full against company store locators. An independent spot-check of 10 stores against public listings found none wrong, and two could not be confirmed. Before acting on a candidate site, check it against current store locators or a commercial point-of-interest dataset. The store data is a snapshot from the download date in `data/raw/MANIFEST.json`.
- **Distance, not travel time.** The site model uses OSM drive distance, not drive time: every street is treated as two-way, with no speeds or traffic. Community reach uses straight-line distance, like the USDA. Walking and transit are not modeled.
- **One point per block group.** Everyone in a block group is treated as living at its population-weighted centroid. USDA works from a half-kilometer grid, so its counts will differ somewhat.
- **ACS figures are 5-year survey estimates with margins of error.** The vehicle flag shows how much that matters. The centroids come from the 2020 Census, so they predate some newer subdivisions.
- **Poverty near campus.** College students count in ACS poverty figures, so low-income flags near the University of Arkansas may overstate need.
- **Own-store share is a model estimate, with biases both ways.** Within the spending it moves between stores, Huff splits a new store's draw in proportion to existing shopping, so it likely understates the part a chain's new store takes from its own stores (shoppers loyal to a brand switch within it). But the model is closed: it can't see new trips, or trips won from outside the area or from other channels, so against a real store's total the own-store share is likely too high. Neither is a bound. A real site team would calibrate with transaction, loyalty or foot-traffic data; actual store takings, rent, occupancy cost and payback are out of reach with public data.
- **The site selection is a screening tool, not a business case.** It ignores land cost, zoning and traffic counts (the parcel screen looks at those afterwards), and the Huff model is uncalibrated: with assumed store pull it can favour a site next to a big store. Three of the ten sites are picked only at β 1.5; the spending level never changes the picks.
- **Spending captured screens demand only.** It says nothing about costs or whether a store would be profitable. Its spending figures are residents' estimated food-at-home spending, not money a store would take in: they leave out non-grocery items, visitors and commuters, and some of that spending goes to non-grocery outlets anyway. BLS reports spending per *consumer unit*, not per household, and one household can hold more than one; treating them as equal is an estimate. ACS income is in 2024 dollars and the BLS figures are 2025, a small gap next to the range shown. Block-group income counts carry wide margins of error. Growth moves 2015–19 tract counts onto 2020 tracts by land area, which assumes even density, the weakest assumption exactly where new subdivisions are; 58 of 111 tracts changed boundaries. The draw split depends on assumed store pull (a large Walmart Inc. store counts double), and OSM leaves 16 of 81 stores without a brand tag or a name that exactly matches a known chain, so no chain is guessed for them.
- **Store load is relative and uncalibrated.** A large Walmart Inc. store's floor area is mostly general merchandise, and the model gives every supermarket the same pull, so the load ranking mostly tracks floor area: small stores show the highest loads. The test only takes pull away from high-load stores; it never adds pull to low-load ones, which would mostly reward general-merchandise floor space. There is no foot-traffic or checkout data, so nothing here is a claim about real crowding at any store or about money a store takes in, and γ is not fitted to any data. My own observation of some stores motivated the test; it is not evidence for it.
- **People don't shop at the nearest store.** In USDA's national FoodAPS survey, the nearest supermarket averaged about 2.1 miles away, but the store households actually used averaged 3.8 miles ([ERS EIB-138](https://www.ers.usda.gov/sites/default/files/_laserfiche/publications/43953/eib138_errata.pdf)). Distance to the nearest store measures opportunity, not behavior.
- **Access isn't diet.** Allcott et al. (*QJE* 2019) found that equalizing local supply would close only about a tenth of nutritional inequality, and new supermarkets barely changed what nearby households bought ([NBER w24094](https://nber.org/papers/w24094)). Areas dense with fast food and convenience stores ("food swamps") predicted county adult obesity rates better than distance to supermarkets did ([Cooksey-Stowers et al. 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5708005)). This project measures distance to full grocery stores only.
- **The unit changes the answer (MAUP).** The access appendix shows the same data gives 26 or 45 low-access tracts depending on whether people are counted at tract or block-group level.
- **USDA cross-check not run.** The USDA Food Access Research Atlas blocks scripted downloads. The comparison code is in `analysis.usda_check()` and runs automatically if the file is saved by hand to `data/raw/usda/food_access_research_atlas_2019.zip`. It uses 2010 tract boundaries, so the comparison is at county level.

- **Parcel lines are not legal boundaries.** The statewide layer's own description notes that, under Arkansas law (Ark. Code 15-21-504), digital cadastral data doesn't represent legal property boundaries and isn't suitable for determining them. Acreage here is computed from those mapped lines.
- **Candidate parcels are a desk screen.** Appraised land value is a mass-appraisal figure, not what land would sell or rent for. The screen doesn't check whether a parcel is for sale, its title, easements, access points, topography, utilities or flood zone, or whether a grocery store is a permitted use. In Springdale and outside city limits, property class stands in for zoning. The traffic threshold is one published figure applied to every format. Adjacent parcels are combined by geometry only; they may have different owners. Farmland (agricultural property classes) is appraised at its farm use value, far below what it would fetch for development. The panel shows no dollar figure for it ("farm use value, not comparable to market land value"), the data file marks it with `value_basis`, and it never wins the lower-land-value tie-break.
- **The grocery pipeline is compiled from public reporting, December 2026.** Retailers don't publish future sites, so projects surface through city planning filings and local news; a small filing without news coverage could be missing. Locations at a road intersection are approximate (up to about half a mile for Pea Ridge), and distances to the sites are straight-line.

## What I'd do next

1. **Calibrate the Huff model** with store visit counts (e.g. anonymized foot-traffic panels) instead of assumed attractiveness and distance decay.
2. **Drive-time trade areas** with speeds and turn costs instead of drive distance.
3. **Store formats:** model a large-format Walmart Inc. store at a site, and add a fair-share check of spending per square foot against today's stores.
4. **Solve the site problem exactly** as an integer program (maximum capture) and compare it with the greedy picks.
5. **Walking and transit** for households without a car, using Ozark Regional Transit and Razorback Transit GTFS feeds with a tool like r5py.

## Quality checks

The pipeline runs the tests in `tests/` on every build. The market tests come first: `test_market.py` checks that the Huff model is closed (each site's draw shares add to 1 and the transfers sum to the spending captured), that the sites are numbered in pick order, that every dollar figure is a range and that the BLS values match the cited table; `test_store_load.py` checks the store-load runs sum exactly, converge and never add pull. For the access context, `test_reconciliation.py` confirms that:

- **Population:** tract and block-group populations add up **exactly** to the ACS county totals (Benton 303,632; Washington 256,765), and so do households without a vehicle.
- **Tracts:** the number of tracts matches TIGER, and every tract has a valid geometry and a distance.
- **Stores:** the counts reconcile from raw OSM features to cleaned stores, by type and by county, and no two stores are closer than 250 feet.
- **USDA tests:** the low-access, low-income and vehicle flags are recomputed independently from the block-group layer and match. The state and metro medians come from the ACS file, not typed-in values.
- **Distances:** projected distances agree with an independent haversine calculation (within 0.3%).
- **Candidate sites:** they are numbered in pick order, each pick's gain is no larger than the one before, and all of them fall inside the study area.
- **Comparisons:** road distance is never shorter than the straight line, the straight-line vs. road low-access counts reconcile, and Huff shares are valid probabilities.

`test_published_numbers.py` fails the build if the README, the web map or the 3D export quote a number that no longer matches `outputs/summary.json`. `test_web_truth_fields.py` checks that every tract's hover text and details card on the web map still state its distance, its USDA status, how many people live beyond the cutoff, and the vehicle flag with its margin-of-error status. `test_web_shell.py` checks the sites list and site cards shared by the 2D and 3D views against the analysis output, and that the 3D view loads only when someone switches to it. `test_market.py` checks the market lens: household counts agree across two Census tables, each site's draw shares add to 1, every dollar figure on the page is a range, the BLS spending values match the cited table, the tract crosswalk keeps the 2015–19 total, and the words the lens must not use (it is not a forecast of store takings) appear nowhere on the page or in this README. `test_parcels.py` checks that the parcel download never asks for owner or address fields, that raw parcels are not tracked by git, that every shortlisted parcel passes each screen in the stated order, and that each site card carries the appraised-value label. `test_pipeline.py` checks that the grocery pipeline file names parent companies and generic formats only, that every project has a source and date, that each project's distance to the nearest site recomputes independently, and that the page says "near", never "validated".

## Outputs

| Path | What |
|---|---|
| `docs/index.html` | Interactive Leaflet map with a findings table (GitHub Pages ready) |
| `maps/*.png` | Four print-quality static maps (300 dpi): market, sites, competition, community reach |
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

The web map is published at https://maxhdodson.github.io/nwa-retail-access/, and the build writes that address into the absolute `og:url` and `og:image` link-preview tags. To build for another address set `SITE_URL` (for example `$env:SITE_URL="https://<user>.github.io/<repo>/"`); an empty `SITE_URL` leaves those two tags out. The preview card itself (`docs/og-image.jpg`, 1200 x 630) is drawn from map 2 on every build that has Segoe UI available.

To view the web map locally, run `.venv\Scripts\python -m http.server 8000 --directory docs` and open http://localhost:8000.

## Appendix: access context

Not a factor in the ranking. How far people live from a full grocery store today, by the USDA's definitions; the interactive map shows it as an optional layer.

**About 1 in 4 residents lives beyond the USDA distance cutoff.**
The pipeline found 81 full grocery stores in OpenStreetMap: 70 inside the two counties and 11 just across the line. Half of all residents live within 1.2 miles (straight line) of one. But **154,627 residents (27.6%)** live farther than the USDA cutoff: more than 1 mile from a store in urban tracts, more than 10 miles in rural ones. By the USDA test (at least 500 people, or a third of the tract, beyond the cutoff), **45 of 111 census tracts are low access**: 26 in Benton County and 19 in Washington County.

**Low access here mostly comes from growth.**
All 45 low-access tracts are urban. No one in the two counties lives more than 10 miles from a store (the farthest block group is 9.7 miles away), so no rural tract fails. The low-access tracts cluster where the region has grown fastest. Counting each tract by the city that contains its population-weighted centroid: Springdale 11, Fayetteville 8, Rogers 6, Bella Vista 6 and Bentonville 4. Most are not poor neighborhoods. Their poverty rate (10.1%) is just under the two-county rate (10.7%), and slightly fewer of their households lack a car (3.1% vs. 3.4%).

**Ten tracts are both low access and low income (46,414 residents).**
Five are in Springdale, three in Fayetteville, one in Rogers and one in Siloam Springs. They are hatched on [map 4](maps/04_community_reach.png). Low income uses the USDA test: a poverty rate of at least 20%, or median family income at or below 80% of the Arkansas or metro-area median. The three Fayetteville tracts all lie within 2 miles of the University of Arkansas campus, where student households probably raise the measured poverty rate.

**Most households without a car live more than half a mile from a store.**
**5,700 of the 7,074 households with no vehicle (81%)** live more than half a mile from a full grocery store. Sixteen tracts meet the USDA vehicle flag (100 or more such households beyond half a mile). ACS margins of error are wide for counts this small, though: in **14 of those 16 tracts the margin of error dips below 100**. Only two tracts, both in Bentonville, clear the bar with confidence. Map 2 draws the uncertain ones as hollow squares, so readers don't take a survey estimate as exact.

**What the ten sites do for access.** Each site card on the map carries one line: how many residents now beyond the cutoff it would bring within it. Together the ten would bring **22,733** of them within the cutoff (counted once where sites overlap), 345 households without a car among them. Five of the ten reach none: the spending is densest where stores already are. For comparison, a selection made for access instead (a need-weighted maximal covering model, Church & ReVelle 1974: a resident counts 1 point, a resident below poverty 1 more, a household with no vehicle 2 more) would pick ten different places, none within half a mile of these, led by west Bentonville, southwest Rogers and three Springdale sites, and would reach 76,477, with 750 households without a car against 345. Scoring that model on population alone picks the same 10 locations, because people beyond the cutoff here are no poorer than the region (8.6% below poverty vs. 10.7% overall). The two goals pull apart: spending is greatest where many households already live near stores, and need is greatest at the growing edges.

**Counting people instead of tract centers matters.**
A simpler shortcut, which flags a tract when its population-weighted center is past the cutoff, finds only 26 low-access tracts. Counting people in each tract's block groups, as the USDA does, finds 45. Many tracts have a well-served core and an underserved edge. This is the modifiable areal unit problem in practice: the answer depends on the unit you count with.

**On real roads, the gap is wider.**
Over the OpenStreetMap road network, the trip to the nearest store is a median 1.52 times the straight-line distance; lakes, creeks and cul-de-sac subdivisions add detours. Measured the same way as Boscoe et al. (2012), a regression slope over tract centroids, the ratio here is 1.52, against about 1.42 for trips to the nearest hospital nationwide. Applying the same USDA rules to driving distance makes 72 tracts low access instead of 45 and puts 300,578 people (53.6%) beyond the cutoff. All 45 straight-line tracts stay low access; 27 more join them. The USDA itself uses straight-line distance, so this project reports that as the headline and keeps driving distance as the reality check.

**How access is measured.**

1. **Where people live.** Distances start from *population-weighted* centroids, which the Census Bureau publishes from 2020 block populations. They are not the polygons' geographic centers, which in a large suburban tract can fall in an empty field.
2. **Urban or rural** (USDA, 2025 method): a tract is urban if its population-weighted centroid falls inside a 2020 Census urban area. Its block groups use the tract's cutoff: 1 mile if urban, 10 miles if rural.
3. **Distance.** Straight-line miles in the state plane projection. The USDA atlas also uses straight-line distance.
4. **Low access** (USDA): at least 500 people, or at least 33% of the tract, live beyond the cutoff. People are counted with the 302 block groups, the finest level that has ACS data.
5. **Low income** (USDA): a poverty rate of at least 20%, or median family income at or below 80% of the Arkansas median ($76,968) or of the Fayetteville-Springdale-Rogers metro median ($99,115).
6. **Vehicle flag** (USDA): at least 100 households without a vehicle live more than half a mile from a store. The margin of error for that count combines the block-group margins (root of the sum of squares). A flag counts as *uncertain* when its 90% interval dips below 100.

## Data sources

All sources were downloaded on 2026-12-11. Exact URLs are in [`data/raw/MANIFEST.json`](data/raw/MANIFEST.json).

- U.S. Census Bureau, **American Community Survey 2020-2024 5-year estimates**: tables B01003 (population), B19013 (median household income), B19113 (median family income), C17002 (income to poverty ratio) and B25044 (vehicles available), with their margins of error. From the keyless table-based summary files, filtered to the two counties plus the Arkansas and metro-area rows.
- U.S. Census Bureau, **TIGER/Line 2024**: census tracts, block groups, places, primary and secondary roads, and area water. Also **2020 urban areas**.
- U.S. Census Bureau, **2020 Centers of Population** by tract and block group.
- U.S. Census Bureau, **ACS 2020-2024 5-year** tables B19001 (households by income), B19025 (aggregate income) and B11001 (households) for spending captured; **ACS 2015-2019 5-year** B01003 tract population from the [summary file](https://www2.census.gov/programs-surveys/acs/summary_file/2019/data/5_year_seq_by_state/Arkansas/Tracts_Block_Groups_Only/), moved onto 2020 tracts with the [2020-2010 tract relationship file](https://www2.census.gov/geo/docs/maps-data/data/rel2020/tract/tab20_tract20_tract10_natl.txt); **Vintage 2025 county population estimates** ([co-est2025-pop-05](https://www2.census.gov/programs-surveys/popest/tables/2020-2025/counties/totals/co-est2025-pop-05.xlsx)) for county growth.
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
