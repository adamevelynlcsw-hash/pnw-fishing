# PNW fishing

A fishing map and catch log for rivers, lakes, saltwater and shellfish beaches within about 90 minutes of Granite Falls, Washington.

The app runs as a Claude page (with catch log, favorites, trips and rule checks). A read-only copy is on the web at https://adamevelynlcsw-hash.github.io/pnw-fishing/ with the map, waters, rules, bite times, tides and setups.

This repo keeps a copy of the app and a record of trips, day-out plans, catches and favorite spots, updated each time a plan is refreshed.

## What's here

| Folder | What it holds |
|---|---|
| `docs/` | The page (`index.html`) and its data: `waters.json` (122 waters and beaches), `setups.json` (18 rod, reel and rig setups), `tides.json` (high and low tides for 25 NOAA stations through 2027), `basemap.json` (map outline). |
| `plans/` | One folder per trip or day out: the plan as readable Markdown plus the raw JSON. |
| `log/` | Catches and favorite spots as CSV (opens in Google My Maps or a spreadsheet) and KML. |
| `tools/` | `export.py`, which turns the page's saved data into the files above. |

## How it updates

Nothing runs on a schedule. A push happens only when Adam asks Claude to refresh and push a trip, plan or day out:

1. Claude reads the page's saved trips, day-out list, water checks, catches and favorites.
2. `tools/export.py` writes them into `plans/` and `log/`.
3. Claude commits and pushes, with the trip name and date in the commit message.

Trips clear from the page once they're over; their snapshot here stays as the record. The home pin is never exported.

## Caveats

- Rules and seasons were checked on the date shown for each water. WDFW changes them often, so check the current eRegulations and emergency rules before fishing.
- Shellfish: check the Washington DOH shellfish safety map for the beach on the day you dig.
- Tides are predictions from NOAA harmonic constants. Not for navigation.
- Map outline is from Natural Earth (public domain).
