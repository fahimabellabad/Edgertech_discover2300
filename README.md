# Discover 2300 · Acquisition Trainer and Line Planner

A browser-based trainer and survey planner for a towed **EdgeTech 2300** side-scan / sub-bottom system.
Everything runs in one HTML page (`index.html`). There is no build step and no server code.

- **Learn**: 8 short topics: how side scan sees the seabed, frequencies and resolution, altitude and tow speed, gains and what is recorded, the 2300 and its cable, checks and deployment, recording and reading problems, glossary. Each has an explanation, a visual or calculator, where to find it in Discover, and quick checks.
- **Plan**: draw an area of interest and auto-plan survey blocks over your own bathymetry:
  - line spacing from range and overlap;
  - towfish depth optimised along each line, never climbing into a cliff;
  - winch schedule;
  - gap fill until the whole area is imaged;
  - fewest possible blocks;
  - ship arrival direction, and optional wind and current.
- **Run**: fly the plan in the simulator (Sonar, 3D and Nav views). The Sonar view includes the winch and fish-depth card with the look-ahead from the ship sounder.
  - **Nav (helmsman)**: ship and towfish against the line, cross-track error of both, course to steer, distance and time to SOL/EOL, autopilot or manual helm.
  - **Auto SOL/EOL**: recording starts and stops on the towfish position (layback corrected). Each line writes one survey-log row (UTC, file, ranges, altitude, cable, speed, sound speed, XTE), exportable as CSV.
  - **Target Logger**: click a target on the waterfall to log its position.
  - **Positioning and sensors**: GNSS (RTK / DGNSS / autonomous), heading (gyro / magnetic), towfish position from the cable layback, USBL or USBL + INS, with the live position error.
  - **Water column**: Red Sea sound-velocity profile, sound speed at the fish (AML-1), range error from a wrong sound-speed setting, ray bending.
  - **Layback check**: a calibration exercise in the style of a patch test. A layback error is hidden; run two reciprocal lines past a boulder, mark it on both lines and work out the correction. The trainer checks it.

Coordinates are WGS84 decimal degrees. Planning is done internally on a UTM grid.

## Quick start

| How | Steps |
|---|---|
| **GitHub Pages** | Settings → Pages → *Deploy from branch* → `main` / root. Open `https://<user>.github.io/<repo>/` in **Chrome or Edge**. |
| **Local** | `python -m http.server 8000` in this folder, then open http://localhost:8000. |
| **Offline (no server)** | `python tools/build_offline.py`, then double-click `dist/Discover2300_Trainer_offline.html`. |

Chrome or Edge is recommended. Reading a whole folder and saving straight into a folder both use the
File System Access API. Firefox and Safari can still open files one by one and download exports.

## Areas of interest

In **Plan**, use **◌ Area of interest** to click an outline, or **📂 Import area…** to load one. You can also drop files on the map.
Supported files:
- a GeoPackage (`.gpkg`, read directly in the browser);
- a shapefile: `.shp` with `.prj`, and `.dbf` for names, or a `.zip` of them; WGS84 lon/lat or UTM;
- GeoJSON;
- KML.

The area is saved as an outline only: its name, area and depth range. Inside it you can:
- **🧩 Auto-plan all of it**, as many times as you like, and compare the plans;
- **╱ draw one or two simple lines**, or a small block; these are grouped with the area;
- switch to **Outline only**, which hides everything inside it;
- **⤓ export the outline** as GeoJSON.

Each area also reports which other areas it overlaps, and by how much.

## 1 · Read bathymetry from a folder

**Plan → Terrain → 📁 Open bathymetry folder…** reads every grid in the folder, including subfolders, and adds
one terrain button per file. The folder is remembered: next time, click **⟳ Reopen** and allow access.

| Format | Notes |
|---|---|
| GeoTIFF `.tif/.tiff` | Float or integer. Uncompressed, LZW, Deflate or PackBits; strips or tiles; BigTIFF. UTM or geographic (EPSG:326xx/327xx/4326). No-data tag respected. |
| ESRI ASCII `.asc` | The projection is taken from a `.prj` with the same name, then from the file name (e.g. `_utm37N`). Otherwise the app asks. |
| XYZ / CSV `.xyz/.txt/.csv` | `x y z` points (UTM metres or lon/lat), gridded automatically. |
| Prepared folder | `meta.json` + `dem.png` + `map.jpg`, as written by `tools/prepare_bathy.py`. |

Depth sign is detected automatically: positive-down depths and negative elevations both work.
Grids are reprojected to UTM and downsampled to at most 1600 × 1600 cells for planning.
Holes are filled for display and flagged as *no data*.

For **BAG, NetCDF/GRD, very large rasters or unusual projections**, convert once with GDAL:

```bash
pip install rasterio pyproj numpy pillow   # scipy optional (faster hole filling)
python tools/prepare_bathy.py survey.bag data/my_site --name "My site" --cell 10 --register
```

`--register` adds the terrain to `data/terrains.json`, so it appears as a built-in button,
including in the offline build.

## 2 · Plans save automatically to your export folder

**Plan → File ▾ → 📁 Auto-save plans to a folder…** and pick a folder once. From then on, every change to
a plan is written there within about a second. The chip at the top of the map shows the last save time.

```
<export folder>/
  <Terrain>/plans.json                 all areas and plans (re-loadable)
  <Terrain>/<Area>/<Plan>/lines.csv     lat/lon start, end, run-in and run-out; heading, range, altitude, fish-depth band
  <Terrain>/<Area>/<Plan>/winch_schedule.csv
  <Terrain>/<Area>/<Plan>/lines.geojson  for QGIS
  <Terrain>/<Area>/<Plan>/route.rtz      for ECDIS / navigation
```

The browser remembers the folder. After a restart, click **⟳ Reconnect export folder** once,
because the browser asks again for permission.

## 3 · Export for navigation

Use **Plan → 5 Export and save**. First choose what to export:
- everything in the selected area of interest (its mission plans and the lines drawn by hand);
- the selected plan;
- the selected block or line;
- everything on the terrain.

Every file has WGS84 decimal degrees. You can add:
- degrees and decimal minutes (for the bridge);
- degrees, minutes, seconds;
- UTM, in any zone;
- Web Mercator (EPSG:3857).

| File | For |
|---|---|
| `*_lines.csv` | One row per line: settings, plus run-in start, SOL, EOL and run-out end in every coordinate system you chose (Excel, QGIS) |
| `*_waypoints.csv` | One row per waypoint in survey order, with course and distance to the next (bridge, manual entry) |
| `*.kml` | Google Earth: areas, lines coloured by block, SOL/EOL marks, towfish tracks (hidden by default) |
| `*.gpx` | OpenCPN, Garmin, chart plotters; Qinsy, NaviPac and EIVA import it |
| `*.rtz` | ECDIS route exchange (IEC 61174) |
| `*.lnw` | HYPACK planned lines, in grid coordinates |
| `*.geojson` | QGIS / GIS, with all attributes |
| `*_winch_schedule.csv` | Planned fish depth and cable length every 100 m |

**⬇ Navigation package** puts all of these in one zip, with a README. With an auto-save folder set, the same files
are written to `<Terrain>/<Area>/navigation/` every time a plan changes.

## Project files and line import

**Plan → File ▾ → 💾 Save project** writes one `.json` file with everything:
- areas of interest, plans and hand-drawn lines;
- ship, winch and environment settings, and export settings;
- the survey log and logged targets.

**📂 Open project** restores it.

**📥 Import lines…** reads line plans back from:
- GPX;
- RTZ;
- HYPACK `.lnw`;
- CSV with SOL/EOL (or start/end) lat/lon or E/N columns;
- the navigation zip this app exports.

## Repository layout

```
index.html                 the whole app
data/terrains.json         built-in terrains (empty by default, see data/README.md)
tools/prepare_bathy.py     any GDAL raster to the prepared terrain format
tools/build_offline.py     one self-contained offline HTML in dist/
docs/                      planning notes
```

## Notes

- The sonar, cable and winch models are simplified for training and planning. Verify the final settings
  and line plan against the system documentation and the ship's procedures.
- Not affiliated with or endorsed by EdgeTech. Some feature ideas (helmsman view, auto SOL/EOL, a patch-test-style calibration, project files, sensor error profiles) were inspired by the public release notes of SurveySim (a multibeam survey simulator); no code from it is used.
