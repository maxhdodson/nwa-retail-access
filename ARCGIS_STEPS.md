# Rebuilding this project in ArcGIS Pro and ArcGIS Online

These steps take the layers the Python pipeline produces and turn them into an ArcGIS Pro layout and a shareable ArcGIS Online web map. Use your own U of A ArcGIS license. Written for ArcGIS Pro 3.x. Menu names can differ slightly between versions.

**Input:** `outputs/nwa_retail_access.gpkg` (preferred: full field names) or `outputs/shapefiles/` (same data).

| Layer | Type | Key fields |
|---|---|---|
| `counties` | polygon | `county` |
| `tracts_access` | polygon | `pop`, `dist_mi`, `near_store`, `urban`, `la_pop` (people beyond the cutoff), `la_share`, `low_access`, `low_income`, `lila`, `nocar_hh`, `nocar_far`, `veh_flag`, `veh_uncert`, `pov_rate`, `med_inc`, `med_fam` |
| `blockgroups_access` | polygon | `pop`, `dist_mi`, `beyond` (beyond its tract's cutoff), `nocar_hh`, `pov_pop`, `need_pts` |
| `grocery_stores` | point | `name`, `store_type`, `in_study` |
| `candidate_sites` | point | `rank`, `place`, `pop_served`, `nocar_hh`, `pov_pop`, `score` |
| `site_service_area_1mi` | polygon | 1-mile ring around each candidate |

Yes/no fields (`low_access`, `low_income`, `lila`, `veh_flag`, `veh_uncert`, `urban`, `beyond`, `in_study`) are 1 = yes, 0 = no. In the shapefiles, field names longer than 10 characters are cut short (for example `nocar_far_moe` becomes `nocar_far_`), so prefer the GeoPackage.

---

## Part 1: ArcGIS Pro project

1. **New project.** Start ArcGIS Pro, choose **Map** under New Project, name it `NWA_Retail_Access`, and save it outside the repo folder (for example `Documents\ArcGIS\Projects`).
2. **Set the coordinate system.** In the Contents pane, right-click **Map** > **Properties** > **Coordinate Systems**. Search `3433`, pick **NAD 1983 StatePlane Arkansas North FIPS 0301 (US Feet)**, then click OK.
3. **Add the data.** **Map** tab > **Add Data**. Browse to `outputs\nwa_retail_access.gpkg`, open it, select all six layers and click OK. (In the Catalog pane you can also right-click **Folders** > **Add Folder Connection** to the repo's `outputs` folder.)
4. **Basemap.** **Map** tab > **Basemap** > **Light Gray Canvas**.
5. **Layer order** (top to bottom): `candidate_sites`, `site_service_area_1mi`, `grocery_stores`, `counties`, `tracts_access`, `blockgroups_access`. Turn `blockgroups_access` off for now.

### Symbology

6. **Distance choropleth (tracts).** Right-click `tracts_access` > **Symbology**.
   - Primary symbology: **Graduated Colors**. Field: `dist_mi`. Method: **Manual Interval**, 5 classes.
   - Upper values: `0.5`, `1`, `2`, `5`, and the max. Labels: `Under 0.5`, `0.5 to 1`, `1 to 2`, `2 to 5`, `5 or more`. Legend heading: "Miles to nearest grocery store".
   - Color scheme: **Blues (5 classes)**, light to dark. The Python maps use `#E8F1FA`, `#A8CDEF`, `#4F9BDB`, `#0A63B8`, `#062A5C`, and you can type these hex values into each class's color. Give lakes a neutral grey (`#D9D9DE`, `#AEAEB2` outline), never blue, so water can't be read as the shortest-distance class.
   - Outline: white, 0.5 pt.
7. **Low-access + low-income outline.** Right-click `tracts_access` > **Copy**, right-click the map > **Paste**, and rename the copy `LILA tracts`. In its Symbology, choose **Single Symbol** with no fill and a 2 pt navy (`#041E42`) outline. In Layer Properties > **Definition Query**, add `lila = 1`.
8. **Stores.** `grocery_stores` > **Single Symbol** > Circle 1, black fill, white 0.75 pt outline, size 5. Optional: add the definition query `in_study = 1` to show only stores inside the two counties.
9. **Candidate sites.** `candidate_sites` > **Single Symbol** > Circle, yellow fill (`#FFC220`) with a 1 pt navy (`#041E42`) outline, size 16. Yellow alone is too faint on white, so the navy ring is required; add a white halo (a second, slightly larger white circle layer underneath) if the sites sit on dark classes. Then **Labeling** tab > turn labels on > Field `rank`, navy bold 9 pt, placement **Centered Point**.
10. **Service rings.** `site_service_area_1mi` > no fill, navy 1 pt dashed outline.
11. **Pop-ups.** Right-click `tracts_access` > **Configure Pop-ups**. Keep `NAMELSAD`, `county`, `pop`, `dist_mi`, `near_store`, `la_pop`, `nocar_hh`, `pov_rate`, `med_fam`, and give them plain-English aliases in **Fields view** (Data Design > Fields): for example `dist_mi` becomes "Miles to nearest store". Set `pov_rate` to display as a percentage (Number Format > Percentage, "Number represents a fraction").

### Layout (the static map for your portfolio)

12. **Insert** tab > **New Layout** > **ANSI Landscape Letter (11 x 8.5 in)**.
13. **Map Frame**: Insert > Map Frame > pick your map, then draw it on the left two-thirds of the page. Right-click the frame > **Activate**, zoom to the counties, then close activation. Set a round scale such as 1:400,000 in the frame's Display Options.
14. Insert, each from the **Insert** tab:
    - **Title** (Text): "How far is the nearest full grocery store?", plus a subtitle line: "Benton and Washington counties, Arkansas".
    - **Legend**: right-click the legend > Properties, uncheck `blockgroups_access` and `counties`, and rename the items in plain English.
    - **North Arrow**: any simple style, upper right of the map.
    - **Scale Bar**: **Scale Line 1 Metric/US**, or Alternating Scale Bar with units set to **Miles**.
    - **Dynamic Text > Coordinate System**, to state the projection.
    - **Source note** (Text, 7 pt gray): "Sources: U.S. Census Bureau ACS 2020-2024 5-year estimates; TIGER/Line 2024; 2020 Centers of Population; store locations © OpenStreetMap contributors (ODbL). Straight-line distance from each tract's population-weighted centroid. Map: Max Dodson."
15. **Export**: **Share** tab > **Export Layout** > PNG at 300 dpi, and PDF.
16. To make maps 2 and 3, duplicate the layout (right-click it in the Catalog > Copy, then Paste). Then:
    - Map 2: color `tracts_access` by **Unique Values** on `low_access`, hatch the `lila = 1` tracts, and show the vehicle flag with a copy of the layer filtered to `veh_flag = 1` (navy `#041E42` square markers via **Feature To Point**, hollow when `veh_uncert = 1`). Low access is `#A8CDEF`; hatch the LILA tracts in `#062A5C`.
    - Map 3: color `blockgroups_access` by `low_access`, and show the candidate sites. Add a **Table Frame** (Insert > Table Frame) for `candidate_sites` with the fields `rank`, `place`, `pop_served` (alias "New residents reached"), `nocar_hh`.

### Optional: redo the distance step natively in Pro (a good interview talking point)

17. To prove the Python result in Pro, run **Analysis > Tools > Near** with Input Features = a point layer of tract population-weighted centroids (make it with **XY Table To Point** from `pw_lon`/`pw_lat` in the tracts table, Geographic WGS84), Near Features = `grocery_stores`, Method = **Planar**, and the distance unit in miles (set it via the Distance Unit option, or compute `NEAR_DIST / 5280` since the map is in US feet). The values should match `dist_mi` to within a few hundredths of a mile.
18. With a Network Analyst license and a road network you could go further: **Analysis > Network Analysis > Closest Facility** for drive-time access. This is the natural next step listed under Limits in the README.

---

## Part 2: ArcGIS Online web map

19. **Sign in.** In Pro, check the upper-right corner: you should be signed in to your university ArcGIS Online organization.
20. **Share.** Make the map view active, then **Share** tab > **Web Map**.
    - Name: `Grocery Access in Northwest Arkansas`
    - Summary: "Distance to the nearest full grocery store and top candidate store sites, Benton and Washington counties, AR."
    - Tags: `grocery, food access, retail, site selection, Northwest Arkansas, GIS`
    - Configuration: **Copy all data** (this publishes hosted feature layers).
    - Sharing: start with **Owner only**. Make it public later, once you've checked it.
    - Click **Analyze**, fix any errors (warnings are usually fine), then click **Share**.
21. **Open in ArcGIS Online.** Go to arcgis.com > **Content** and open the new web map in **Map Viewer**.
    - Check the pop-ups (Pro's pop-up settings carry over; adjust them under **Pop-ups** in the right panel if needed).
    - Set the candidate sites' **Labels** to `rank`.
    - **Save**.
22. **Make it shareable.** Either:
    - **Instant Apps** > **Sidebar** or **Basic**: point it at the web map, add the title and a short "About" paragraph from the README, and publish. Or
    - **ArcGIS StoryMaps**: a short story with the three static maps, the web map embedded, and the key findings. Hiring managers tend to like this format.
23. **Public link.** When you're ready, set the web map, its layers and the app to **Everyone (public)** under each item's **Share** button. Then copy the app URL into your portfolio or resume.

---

## Talking points for an interview

- Why population-weighted centroids instead of geographic centroids, and how that changes the distance in large suburban tracts.
- Why straight-line distance (it matches the USDA method and is reproducible), and what a network analysis would change.
- The maximal covering location problem and why greedy selection avoids double counting people.
- Data-quality steps: reconciling to ACS county totals, de-duplicating OSM stores, and being honest about OSM completeness.
